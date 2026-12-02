"""Qwen construction agents. Tool agent (B4/B5/P) and no-tools agent (B2/B3) share one prompt."""
import hashlib
import json
import re
from pathlib import Path

SYSTEM = (
    'You are a scientific software integration agent. Write the Python GLUE CODE that composes the '
    'existing, individually tested repository functions into the workflow specified in workflow.json. '
    'Call the selected functions; never re-implement, copy, monkey-patch or modify them. '
    'Follow the specification exactly: required functions, their connections and order, the structure '
    '(linear / DAG / cyclic) and any stopping conditions. Respect declared units, dimensions, identity and ordering: '
    'convert or reorder data in the glue code when the supplied inputs do not match a function interface.\n\n'
    'CANDIDATE CONTRACT\n'
    '- A Python module defining `workflow(inputs)` that returns a dict whose keys are the workflow outputs '
    '(the names after "output." in workflow.json).\n'
    '- `inputs` is the input manifest shown below, as a dict. File entries carry an absolute "path".\n'
    '- Obtain functions with `from functions import get_function` and `get_function("<catalog id>")`; methods '
    'are returned unbound, so pass the object first, e.g. `get_function("pypsa.lpf")(network)`. Calling the '
    'equivalent method directly is also acceptable.\n'
    '- Load a PyPSA NetCDF network with `pypsa.Network(path)`.\n'
    '- Allowed imports: functions, pypsa, pypower, numpy, pandas, json, math, copy. No file writing, '
    'shell, network access, exec/eval or dunder attributes. Loops must be bounded for-loops.\n'
    '- Private tests and reference answers exist but are never available to you; do not ask for them.\n'
)

TOOL_NOTE = (
    'TOOLS: inspect(path) reads a public repository file (workflow.json, catalog.json, function_code.txt, '
    'schemas/..., upstream/... sources, or workflow.py = your current staged candidate). '
    'search(query) is a literal, case-insensitive substring search over those files. '
    'edit(source) stages the COMPLETE module. Stage your candidate with edit, then reply with the single word DONE. '
    'You have a fixed budget of {rounds} model rounds for this request. The specification, inputs, interfaces '
    'and function code above are already complete; inspect only what you still need and stage an edit early.'
)

NO_TOOL_NOTE = 'No tools are available. Reply with the COMPLETE module in ONE ```python fenced code block and nothing else.'

TOOL_SCHEMAS = [
    dict(type='function', function=dict(name='inspect', description='Read one public repository file',
         parameters=dict(type='object', properties=dict(path=dict(type='string')), required=['path']))),
    dict(type='function', function=dict(name='search', description='Literal substring search of public files',
         parameters=dict(type='object', properties=dict(query=dict(type='string')), required=['query']))),
    dict(type='function', function=dict(name='edit', description='Stage the complete workflow module source',
         parameters=dict(type='object', properties=dict(source=dict(type='string')), required=['source']))),
]
EXPECTED = {'inspect': {'path'}, 'search': {'query'}, 'edit': {'source'}}
MAX_RESULT = 6000


class AgentFailure(RuntimeError):
    pass


def clean_output(text):
    text = re.sub(r'<think>.*?</think>', '', text, flags=re.S)
    return text.replace('<|im_end|>', '').replace('<|endoftext|>', '').strip()


def fenced_code(text):
    blocks = re.findall(r'```(?:python|py)?[ \t]*\n(.*?)```', text, re.S)
    return blocks[-1] if blocks else None


def parse_calls(text):
    calls = []
    pattern = r'<tool_call>\s*<function=(\w+)>(.*?)</function>\s*</tool_call>'
    residual = re.sub(pattern, '', text, flags=re.S)
    if any(tag in residual for tag in ('<tool_call', '</tool_call', '<function=', '<parameter=')):
        raise AgentFailure('malformed tool call')
    for name, body in re.findall(pattern, text, re.S):
        if name not in EXPECTED:
            raise AgentFailure('tool is not allowed')
        args = dict(re.findall(r'<parameter=(\w+)>\n?(.*?)\n?</parameter>', body, re.S))
        if set(args) != EXPECTED[name]:
            raise AgentFailure('tool parameter fields')
        calls.append(dict(name=name, arguments=args))
    if len(calls) > 8:
        raise AgentFailure('per-response tool budget exhausted')
    return calls


def render_context(context):
    parts = ['## Workflow specification (workflow.json)', json.dumps(context['workflow'], indent=1),
             '## Input manifest passed as `inputs`', json.dumps(context['inputs'], indent=1),
             'Notes: ' + ' '.join(context['input_notes']),
             '## Selected function interfaces (CWL + scientific contracts)', context['interfaces']]
    if context.get('static_report') is not None:
        r = context['static_report']
        parts += ['## Schema-first static analysis report (computed before you act)',
                  'status: ' + ('compatible' if r['ok'] else 'ISSUES FOUND'),
                  *('ISSUE: ' + i for i in r['issues']),
                  *('REQUIRED CONVERSION: ' + c for c in r.get('conversions', [])),
                  *('note: ' + n for n in r['notes'])]
    if context.get('memory'):
        parts += ['## Previously validated workflows for this exact context (revalidated, still subject to tests)',
                  *('```python\n%s```' % m for m in context['memory'])]
    parts += ['## Selected function code (verbatim original excerpts)', context['function_code']]
    if context.get('candidate') is not None:
        parts += ['## Current candidate workflow.py', '```python\n%s```' % context['candidate'],
                  '## Failure feedback (attempt %d)' % context.get('attempt', 1),
                  *('- ' + f for f in context.get('feedback', []) if f),
                  'Return a corrected complete module.']
    else:
        parts += ['Write the complete module now.']
    return '\n\n'.join(parts)


class ConstructAgent:
    kind = 'qwen-local'
    tools = True

    def __init__(self, generator, files, max_rounds=8, tool_limit=100):
        self.generator, self.files = generator, files
        self.max_rounds, self.tool_limit = max_rounds, tool_limit
        self.usage = dict(requests=0, input_tokens=0, output_tokens=0, tool_calls=0)
        self.identity = dict(generator.identity, max_rounds=max_rounds, tool_access=self.tools,
                             completion_protocol='edit-or-fenced-v1')
        self.trace_path = None
        self.invocations = 0
        self.failures = []

    def _record(self, stage, **detail):
        if self.trace_path is None:
            return
        path = Path(self.trace_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('a') as f:
            f.write(json.dumps(dict(stage=stage, invocation=self.invocations, **detail)) + '\n')

    def request(self, messages, tools=None):
        out = self.generator(messages, tools)
        self.usage['requests'] += 1
        self.usage['input_tokens'] += out['input_tokens']
        self.usage['output_tokens'] += out['output_tokens']
        return clean_output(out['text'])

    def invoke(self, context):
        """One agent invocation (initial construction or one repair). Returns module source."""
        self.invocations += 1
        self._record('invocation_start', repair=context.get('candidate') is not None)
        try:
            source = self._invoke(context)
            self._record('invocation_complete', source_sha256=hashlib.sha256(source.encode()).hexdigest(),
                         source=source)
            return source
        except AgentFailure as exc:
            self.failures.append(str(exc))
            self._record('agent_failure', reason=str(exc))
            raise
        except RuntimeError as exc:
            reason = ('input token budget exhausted' if 'input token' in str(exc) else
                      'output token budget exhausted' if 'output token' in str(exc) else None)
            if reason is None:
                raise
            self.failures.append(reason)
            self._record('agent_failure', reason=reason)
            raise AgentFailure(reason) from None

    def _invoke(self, context):
        staged = context.get('candidate')
        messages = [dict(role='system', content=SYSTEM + TOOL_NOTE.format(rounds=self.max_rounds)),
                    dict(role='user', content=render_context(context))]
        edited = False
        for round_number in range(1, self.max_rounds + 1):
            text = self.request(messages, TOOL_SCHEMAS)
            calls = parse_calls(text)
            self._record('model_response', round=round_number, characters=len(text),
                         tools=[c['name'] for c in calls], text=text[:4000] if not calls else None)
            if not calls:
                code = fenced_code(text)
                if code and code.strip():
                    self._record('candidate_submitted', completion='fenced_code')
                    return code
                if edited:
                    self._record('candidate_submitted', completion='DONE' if text.strip() == 'DONE' else 'final_text')
                    return staged
                raise AgentFailure('agent must stage an edit and complete with DONE')
            messages.append(dict(role='assistant', content='',
                                 tool_calls=[dict(type='function', function=c) for c in calls]))
            for call in calls:
                self.usage['tool_calls'] += 1
                if self.usage['tool_calls'] > self.tool_limit:
                    raise AgentFailure('agent tool budget exhausted')
                name, args = call['name'], call['arguments']
                if name == 'inspect':
                    path = args['path'].strip()
                    if path == 'workflow.py':
                        result = staged or 'no candidate staged yet'
                    else:
                        result = self.files.get(path, 'denied: not a public repository file. Available: ' +
                                                ', '.join(sorted(self.files)))
                    if len(result) > MAX_RESULT:
                        result = result[:MAX_RESULT] + '\n[truncated; use search for specific text]'
                elif name == 'search':
                    q = args['query'][:200].lower()
                    hits = [dict(file=p, line=i, text=l.strip()[:200]) for p, s in self.files.items()
                            for i, l in enumerate(s.splitlines(), 1) if q and q in l.lower()][:30]
                    result = json.dumps(hits) if hits else 'no matches'
                else:
                    staged, edited = args['source'], True
                    result = 'candidate staged (%d characters); reply DONE when finished' % len(staged)
                self._record('tool', round=round_number, tool=name,
                             argument=args.get('path') or args.get('query') or ('<%d chars>' % len(args.get('source', ''))))
                messages.append(dict(role='tool', content=result))
            left = self.max_rounds - round_number
            note = '\n[round %d of %d used]' % (round_number, self.max_rounds)
            if left == 1:
                note += ' ONE round left: stage the complete module with edit now (or reply DONE if already staged).'
            messages[-1]['content'] += note
        if edited:
            # The staged candidate proceeds to validation; the bound only stops further editing.
            self._record('candidate_submitted', completion='round_bound')
            return staged
        raise AgentFailure('agent round budget exhausted')


class NoToolsConstructAgent(ConstructAgent):
    tools = False

    def _invoke(self, context):
        messages = [dict(role='system', content=SYSTEM + NO_TOOL_NOTE),
                    dict(role='user', content=render_context(context))]
        text = self.request(messages)
        self._record('model_response', round=1, characters=len(text), text=text[:4000])
        code = fenced_code(text)
        if code is None:
            # Accept a bare module only if it parses as Python and defines workflow().
            if 'def workflow' in text:
                code = text
            else:
                raise AgentFailure('no python code block in model response')
        return code
