"""B1-B5 and P for workflow construction. One external evaluator scores every final candidate.

B1  mechanical composition of workflow.json; no model, no repair.
B2  one model attempt (no tools); executed once.
B3  no tools; runtime-error feedback only; up to `repairs` repairs. A run that executes stops.
B4  tools; execution + white-box + black-box feedback; repair -> regression -> rerun.
B5  B4 + schema-first static report before the first model action + static check/recheck.
P   B5 + version-aware validated memory (exact-context reuse, revalidated before it is shown).
"""
import hashlib
import json
import time
import uuid
from pathlib import Path

from . import executor
from .agents import AgentFailure
from .naive import compose
from .static import candidate_check, schema_report

LABELS = ('B1', 'B2', 'B3', 'B4', 'B5', 'P')


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def run(label, task, agent, evidence_dir, max_repairs=2, memory=None, memory_identity=None, resume=None):
    """resume: continue a saved run whose repair budget ran out (see resume_state); attempts 1..k are not redone."""
    if label not in LABELS:
        raise ValueError(label)
    start = time.monotonic()
    report = dict(run_id=uuid.uuid4().hex, architecture=label, task=task.id, workflow=task.bundle.id,
                  structure=task.bundle.structure, network=task.network, variant=task.variant,
                  agent=None if label == 'B1' else agent.kind, events=[], candidates=[],
                  provenance=dict(agent=None if label == 'B1' else agent.identity, max_repairs=max_repairs,
                                  public_context_sha256=sha(json.dumps(task.public_context(), sort_keys=True))))
    integrity_before = task.bundle.source_integrity()

    def event(stage, **kw):
        report['events'].append(dict(stage=stage, t=round(time.monotonic() - start, 2), **kw))

    def keep(source):
        report['candidates'].append(dict(sha256=sha(source or ''), source=source))

    context = task.public_context()
    schema_first = label in ('B5', 'P')
    tested = label in ('B4', 'B5', 'P')
    budget = max_repairs if label in ('B3', 'B4', 'B5', 'P') else 0
    repairs = 0
    result = dict(ok=False, feedback=['not executed'])
    source = None
    try:
        if schema_first:
            report_t1 = schema_report(task)
            event('static', ok=report_t1['ok'], issues=report_t1['issues'])
            context['static_report'] = report_t1
        if label == 'P' and memory is not None:
            hints = []
            for cached in memory.get(memory_identity):
                valid = candidate_check(cached, task)['ok'] and executor.checked_execute(task, cached)['ok']
                event('memory_revalidation', ok=valid, sha256=sha(cached))
                if valid:
                    hints.append(cached)
            context['memory'] = hints
        if resume is not None:
            source = resume['source']
            result = dict(ok=False, feedback=list(resume['feedback']))
            attempt, repairs = resume['attempt'], resume['repairs']
            report['resumed_from'] = resume['run_id']
            event('resume', from_run=resume['run_id'], attempt=attempt, repairs=repairs)
        elif label == 'B1':
            source = compose(task.bundle)
            event('compose')
        else:
            event('agent')
            source = agent.invoke(context)
        keep(source)
        if resume is None:
            attempt = 0
        while True:
            if attempt:
                # ---- repair --------------------------------------------------------------
                repairs += 1
                event('agent_repair', attempt=attempt)
                source = agent.invoke(dict(context, candidate=source, feedback=result['feedback'], attempt=attempt))
                keep(source)
                if tested:
                    reg = executor.regression(task, source)
                    event('regression', **reg)
                    check = candidate_check(source, task) if schema_first else dict(ok=True, issues=[])
                    if schema_first:
                        event('static_recheck', **check)
                    if not reg['ok'] or not check['ok']:
                        # Permitted feedback: private regression gives only its pass count; the public
                        # input is still executed so the agent sees runtime/white-box/black-box results.
                        public = executor.checked_execute(task, source)
                        event('execution', ok=public['ok'], feedback=public['feedback'], after='failed_regression_or_recheck')
                        result = dict(ok=False, feedback=(
                            ['regression: %d of %d private alternate-input cases passed' % (reg['passed'], reg['cases'])]
                            + ['static recheck: ' + i for i in check['issues']] + public['feedback']))
                        attempt += 1
                        if attempt > budget:
                            break
                        continue
            # ---- static admission (schema-first architectures) -------------------------------
            if schema_first:
                check = candidate_check(source, task)
                event('static_check', **check)
                if not check['ok']:
                    result = dict(ok=False, feedback=['static check failed: ' + i for i in check['issues']])
                    attempt += 1
                    if attempt > budget:
                        break
                    continue
            # ---- execution --------------------------------------------------------------------
            result = executor.checked_execute(task, source) if tested else executor.raw_execute(task, source)
            event('execution', ok=result['ok'], feedback=result['feedback'])
            if result['ok']:
                break
            if label == 'B3' and result['feedback'] and not result['feedback'][0].startswith(('runtime error', 'rejected')):
                break
            attempt += 1
            if attempt > budget:
                break
    except AgentFailure as exc:
        event('agent_failure', reason=str(exc))
        report['agent_failure_reason'] = str(exc)
    report['final_feedback'] = result['feedback']
    # ---- external scoring: identical for all architectures; never fed back ----------------------
    final = source if source is not None else ''
    scored = executor.evaluate(task, final)
    integrity_after = task.bundle.source_integrity()
    report['evaluation'] = dict(executed=scored['executed'], checks=scored['checks'], errors=scored['errors'],
                                runtime_error=(scored['runtime'] or {}).get('type') if scored['runtime'] else None,
                                safety=scored.get('safety'))
    report['execution_success'] = scored['executed']
    report['success'] = bool(scored['executed'] and scored['errors'] == 0 and not integrity_before and not integrity_after)
    report['integrity_violations'] = integrity_after
    if label == 'P' and memory is not None and report['success']:
        memory.put(memory_identity, final, dict(validated=True, run_id=report['run_id']))
    report['metrics'] = dict(elapsed_seconds=round(time.monotonic() - start, 2), repairs=repairs,
                             executions=sum(e['stage'] == 'execution' for e in report['events']),
                             usage=None if label == 'B1' else dict(agent.usage))
    folder = Path(evidence_dir)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / (report['run_id'] + '.json')).write_text(json.dumps(report, indent=2))
    return report


def resume_state(report, old_budget):
    """State to continue a saved run with a larger repair budget, or None if a larger budget would not have
    changed it (success, agent failure, B1/B2, or B3 stopping because its candidate executed)."""
    label = report['architecture']
    if label in ('B1', 'B2') or report['success'] or report.get('agent_failure_reason'):
        return None
    if report['metrics']['repairs'] != old_budget:
        return None
    events = report['events']
    last = max(i for i, e in enumerate(events) if e['stage'] in ('agent_repair', 'agent'))
    tail = events[last + 1:]
    execs = [e for e in tail if e['stage'] == 'execution']
    if label == 'B3':
        if not execs or not execs[-1]['feedback'] or not execs[-1]['feedback'][0].startswith(('runtime error', 'rejected')):
            return None
        feedback = execs[-1]['feedback']
    elif execs and execs[-1].get('after') == 'failed_regression_or_recheck':
        reg = [e for e in tail if e['stage'] == 'regression'][-1]
        chk = [e for e in tail if e['stage'] == 'static_recheck']
        feedback = (['regression: %d of %d private alternate-input cases passed' % (reg['passed'], reg['cases'])]
                    + ['static recheck: ' + i for i in (chk[-1]['issues'] if chk else [])] + execs[-1]['feedback'])
    elif any(e['stage'] == 'static_check' and not e['ok'] for e in tail) and not execs:
        chk = [e for e in tail if e['stage'] == 'static_check'][-1]
        feedback = ['static check failed: ' + i for i in chk['issues']]
    elif execs and not execs[-1]['ok']:
        feedback = execs[-1]['feedback']
    else:
        return None
    if report.get('final_feedback') is not None and report['final_feedback'] != feedback:
        raise ValueError('reconstructed feedback differs from recorded feedback for ' + report['run_id'])
    return dict(run_id=report['run_id'], source=report['candidates'][-1]['source'], feedback=feedback,
                attempt=old_budget + 1, repairs=old_budget,
                tool_calls=((report['metrics'].get('usage') or {}).get('tool_calls', 0)))


class SourceMemory:
    """SQLite store of validated workflow sources keyed by exact context identity."""
    def __init__(self, path):
        import sqlite3
        self.db = sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS artifacts (identity TEXT, sha TEXT, source TEXT, evidence TEXT, '
                        'PRIMARY KEY(identity, sha))')

    def get(self, identity):
        rows = self.db.execute('SELECT sha, source, evidence FROM artifacts WHERE identity=? ORDER BY rowid DESC LIMIT 3',
                               (identity,))
        return [s for h, s, e in rows if sha(s) == h and json.loads(e).get('validated') is True]

    def put(self, identity, source, evidence):
        self.db.execute('INSERT OR REPLACE INTO artifacts VALUES (?,?,?,?)', (identity, sha(source), source, json.dumps(evidence)))
        self.db.commit()

    def close(self):
        self.db.close()
