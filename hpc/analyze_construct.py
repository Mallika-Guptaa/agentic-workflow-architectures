"""Aggregate the construction experiment and draw the paper figures.

Usage (any python with matplotlib):
    python hpc/analyze_construct.py --out paper/figures

Reads the final 2-repair result folders listed in MAIN (one per workflow) and, for RQ3, the
continuation folders in CONTINUATION (6-repair budget; runs that were not continued keep their
2-repair outcome). Writes PDF figures and a JSON summary of every number plotted.
"""
import argparse
import collections
import glob
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / 'results'
# Final 2-repair result folder per workflow (cohort construct-power-v5-grid).
MAIN = {'L1-A': 22195724, 'L1-B': 22195350, 'L1-C': 22195351, 'L2-A': 22195352, 'L2-B': 22195725,
        'L2-C': 22196187, 'L3-A': 22195355, 'L3-B': 22196680, 'L3-C': 22195357}
# 6-repair continuation folders (cohort construct-power-v5-r6c).
CONTINUATION = [22196990, 22196991, 22196992, 22196993, 22196994, 22197053]
ARCHS = ('B1', 'B2', 'B3', 'B4', 'B5', 'P')
LEVELS = ('L1', 'L2', 'L3')
# Reference categorical palette, slots 1-6 in fixed order (validated: CVD and normal-vision pass).
COLORS = dict(zip(ARCHS, ('#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17')))
MARKERS = dict(zip(ARCHS, ('o', 's', '^', 'D', 'v', 'P')))
TEXT, TEXT2, GRID = '#191919', '#666666', '#e6e6e6'


def load_main():
    runs = []
    for wf, job in MAIN.items():
        for f in sorted((RESULTS / ('construct-%d' % job) / 'runs').glob('*.json')):
            d = json.loads(f.read_text())
            runs.append(dict(run_id=d['run_id'], workflow=wf, level=wf[:2], variant=d['variant'],
                             arch=d['architecture'], executed=bool(d['execution_success']),
                             correct=bool(d['success']), repairs=d['metrics']['repairs']))
    return runs


def load_continuation():
    """run_id of an original run -> outcome after continuing it to six repairs (completed jobs only)."""
    out, complete = {}, []
    for job in CONTINUATION:
        folder = RESULTS / ('construct-%d' % job)
        if not (folder / 'manifest.json').is_file():
            continue
        m = json.loads((folder / 'manifest.json').read_text())
        if m.get('complete'):
            complete.append(job)
        for f in (folder / 'runs').glob('*.json'):
            d = json.loads(f.read_text())
            if d.get('resumed_from'):
                out[d['resumed_from']] = dict(executed=bool(d['execution_success']), correct=bool(d['success']),
                                              repairs=d['metrics']['repairs'])
        pending = {r['from_run'] for r in (m.get('continuation') or {}).get('resumed', [])} - set(out)
        for rid in pending:
            out[rid] = None          # eligible but not finished yet
    return out, complete


def summarize(runs, key):
    groups = collections.defaultdict(list)
    for r in runs:
        groups[key(r)].append(r)
    return {k: dict(n=len(v), execution=100 * sum(r['executed'] for r in v) / len(v),
                    correctness=100 * sum(r['correct'] for r in v) / len(v),
                    repairs=sum(r['repairs'] for r in v) / len(v),
                    correct_n=sum(r['correct'] for r in v)) for k, v in groups.items()}


def style(ax):
    for side in ('top', 'right'):
        ax.spines[side].set_visible(False)
    for side in ('left', 'bottom'):
        ax.spines[side].set_color(TEXT2)
        ax.spines[side].set_linewidth(0.6)
    ax.tick_params(colors=TEXT2, labelcolor=TEXT, width=0.6, length=3)
    ax.grid(axis='y', color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def line_panels(by_level, path, plt):
    """Execution, correctness, repairs against complexity: small multiples, one line per architecture."""
    fig, axes = plt.subplots(1, 3, figsize=(7.16, 2.35))
    panels = (('execution', 'Execution success (%)', (0, 108)), ('correctness', 'Correctness (%)', (0, 108)),
              ('repairs', 'Mean repair attempts', (0, 2.1)))
    offsets = dict(zip(ARCHS, (-0.125, -0.075, -0.025, 0.025, 0.075, 0.125)))   # dodge overlapping points
    for ax, (metric, label, ylim) in zip(axes, panels):
        style(ax)
        for a in ARCHS:
            xs = [i + offsets[a] for i in range(len(LEVELS))]
            ys = [by_level[(lv, a)][metric] for lv in LEVELS]
            ax.plot(xs, ys, color=COLORS[a], linewidth=1.5, linestyle='--' if a in ('B1', 'B2', 'B3') else '-',
                    marker=MARKERS[a], markersize=5, markeredgecolor='white', markeredgewidth=0.8, label=a,
                    zorder=3)
        ax.set_xticks(range(len(LEVELS)))
        ax.set_xticklabels(['L1\nlinear', 'L2\nDAG', 'L3\ncyclic'])
        ax.set_xlim(-0.35, len(LEVELS) - 0.65)
        ax.set_ylim(*ylim)
        if ylim[1] > 100:
            ax.set_yticks(range(0, 101, 20))
        ax.set_title(label, fontsize=8.5, color=TEXT, pad=4)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='upper center', ncol=6, frameon=False, bbox_to_anchor=(0.5, 1.02),
               handlelength=2.6, columnspacing=1.6)
    fig.tight_layout(rect=(0, 0, 1, 0.90), w_pad=1.5)
    fig.savefig(path)
    plt.close(fig)


def unit_trap_bars(by_variant, path, plt):
    """Correctness on clean vs unit-trap variants (workflows that have both), per architecture."""
    fig, ax = plt.subplots(figsize=(3.5, 2.2))
    style(ax)
    width = 0.38
    for j, (variant, name, color, hatch) in enumerate((('clean', 'Clean', '#257de0', None),
                                                       ('unit_kw', 'Unit-trap', '#f47230', '////'))):
        xs = [i + (j - 0.5) * width for i in range(len(ARCHS))]
        ys = [by_variant[(variant, a)]['correctness'] for a in ARCHS]
        bars = ax.bar(xs, ys, width=width, color=color, edgecolor='white', linewidth=1.0, hatch=hatch, label=name,
                      zorder=3)
        for b, y in zip(bars, ys):
            ax.text(b.get_x() + b.get_width() / 2, y + 1.5, '%.0f' % y, ha='center', va='bottom', fontsize=6.5,
                    color=TEXT)
    ax.set_xticks(range(len(ARCHS)))
    ax.set_xticklabels(ARCHS)
    ax.set_ylim(0, 112)
    ax.set_yticks(range(0, 101, 20))
    ax.set_ylabel('Correctness (%)', color=TEXT)
    ax.legend(frameon=False, loc='upper left', ncol=2, bbox_to_anchor=(0, 1.13))
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def repair_budget_bars(rows, path, plt):
    """RQ3: correctness with two vs six repairs, per architecture and level (paired runs)."""
    archs = ('B3', 'B4', 'B5', 'P')
    fig, axes = plt.subplots(1, 3, figsize=(7.16, 2.1), sharey=True)
    width = 0.38
    for ax, lv in zip(axes, LEVELS):
        style(ax)
        for j, (budget, name, color, hatch) in enumerate(((2, 'Two repairs', '#257de0', None),
                                                          (6, 'Six repairs', '#f47230', '////'))):
            xs = [i + (j - 0.5) * width for i in range(len(archs))]
            ys = [rows[(lv, a, budget)] for a in archs]
            bars = ax.bar(xs, ys, width=width, color=color, edgecolor='white', linewidth=1.0, hatch=hatch,
                          label=name, zorder=3)
            for b, y in zip(bars, ys):
                ax.text(b.get_x() + b.get_width() / 2, y + 1.5, '%.0f' % y, ha='center', va='bottom',
                        fontsize=6.5, color=TEXT)
        ax.set_xticks(range(len(archs)))
        ax.set_xticklabels(archs)
        ax.set_title({'L1': 'L1 linear', 'L2': 'L2 DAG', 'L3': 'L3 cyclic'}[lv], fontsize=8.5, color=TEXT, pad=4)
        ax.set_ylim(0, 114)
        ax.set_yticks(range(0, 101, 20))
    axes[0].set_ylabel('Correctness (%)', color=TEXT)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='upper center', ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.03))
    fig.tight_layout(rect=(0, 0, 1, 0.88), w_pad=1.0)
    fig.savefig(path)
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, default=ROOT / 'paper' / 'figures')
    a = p.parse_args()
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['DejaVu Sans'], 'font.size': 8,
                         'axes.labelsize': 8, 'xtick.labelsize': 7.5, 'ytick.labelsize': 7.5,
                         'legend.fontsize': 7.5, 'pdf.fonttype': 42, 'text.color': TEXT})
    a.out.mkdir(parents=True, exist_ok=True)
    runs = load_main()
    by_level = summarize(runs, lambda r: (r['level'], r['arch']))
    paired = [r for r in runs if r['workflow'] != 'L2-C']          # workflows that have both variants
    by_variant = summarize(paired, lambda r: (r['variant'], r['arch']))
    line_panels(by_level, a.out / 'metrics_by_level.pdf', plt)
    unit_trap_bars(by_variant, a.out / 'unit_trap.pdf', plt)
    summary = dict(runs=len(runs),
                   by_level={'%s %s' % k: v for k, v in sorted(by_level.items())},
                   by_variant={'%s %s' % k: v for k, v in sorted(by_variant.items())},
                   by_workflow={'%s %s %s' % k: v for k, v in sorted(summarize(
                       runs, lambda r: (r['workflow'], r['variant'], r['arch'])).items())})
    cont, complete = load_continuation()
    if cont:
        rows = {}
        for lv in LEVELS:
            for arch in ('B3', 'B4', 'B5', 'P'):
                sel = [r for r in runs if r['level'] == lv and r['arch'] == arch]
                rows[(lv, arch, 2)] = 100 * sum(r['correct'] for r in sel) / len(sel)
                six = []
                for r in sel:
                    c = cont.get(r['run_id'], 'not continued')
                    six.append(r['correct'] if c in (None, 'not continued') else c['correct'])
                rows[(lv, arch, 6)] = 100 * sum(six) / len(sel)
        status = collections.Counter('pending' if c is None else 'continued' for c in cont.values())
        repair_budget_bars(rows, a.out / 'repair_budget.pdf', plt)
        summary['repair_budget'] = dict(correctness={'%s %s %d' % k: v for k, v in sorted(rows.items())},
                                        continued_runs=dict(status), completed_jobs=complete,
                                        note='pending continued runs are counted with their 2-repair outcome')
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps({k: summary[k] for k in ('runs', 'by_level', 'by_variant')}, indent=1))
    if 'repair_budget' in summary:
        print(json.dumps(summary['repair_budget'], indent=1))


if __name__ == '__main__':
    main()
