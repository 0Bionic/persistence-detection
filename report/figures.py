"""Render report/slide figures (PNG) from results/final_run/. Needs matplotlib."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import stats

OUT = Path(__file__).resolve().parent / "figures"
OUT.mkdir(exist_ok=True)
C = {"inotify": "#0072B2", "auditd": "#E69F00", "baseline_diff": "#009E73"}
NAME = {"inotify": "inotify", "auditd": "auditd", "baseline_diff": "baseline diff"}
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "font.family": "DejaVu Sans"})


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / f"{name}.png", dpi=200)
    plt.close(fig)


def latency():
    L = stats.latency()
    labels = ["inotify", "auditd", "diff 5 s", "diff 30 s", "diff 60 s"]
    keys = [("inotify", None), ("auditd", None), ("baseline_diff", 5), ("baseline_diff", 30), ("baseline_diff", 60)]
    cols = [C["inotify"], C["auditd"], C["baseline_diff"], C["baseline_diff"], C["baseline_diff"]]
    med = [L[k]["median"] / 1000 for k in keys]
    p95 = [L[k]["p95"] / 1000 for k in keys]
    fig, ax = plt.subplots(figsize=(4.2, 2.7))
    bars = ax.bar(labels, med, color=cols)
    ax.errorbar(range(5), med, yerr=[[0] * 5, [p - m for p, m in zip(p95, med)]], fmt="none", ecolor="#333", capsize=3, lw=1)
    ax.set_yscale("log")
    ax.set_ylabel("Detection latency (s, log)")
    for b, m, p in zip(bars, med, p95):
        ax.text(b.get_x() + b.get_width() / 2, max(m, p) * 1.25, f"{m:.3g}", ha="center", fontsize=8)
    ax.set_ylim(0.005, 200)
    save(fig, "latency")


def false_positives():
    F = stats.false_positives()
    fig, ax = plt.subplots(figsize=(3.4, 2.4))
    w = 0.26
    for i, d in enumerate(stats.DETECTORS):
        vals = [F.get((d, "cron"), 0), F.get((d, "shell_rc"), 0)]
        ax.bar([x + (i - 1) * w for x in range(2)], vals, w, color=C[d], label=NAME[d])
    ax.set_xticks(range(2))
    ax.set_xticklabels(["real cron job\n(add + remove)", "~/.bashrc alias\n(add + remove)"])
    ax.set_ylabel("False positives (10 iterations)")
    ax.set_ylim(0, 26)
    ax.legend(frameon=False, fontsize=8, loc="upper right", ncol=1)
    save(fig, "false_positives")


def resources():
    R = stats.resources()
    fig, (a, b) = plt.subplots(1, 2, figsize=(4.4, 2.5))
    for i, d in enumerate(stats.DETECTORS):
        a.bar(i - 0.2, R[(d, "idle")]["mem_mean_kb"] / 1024, 0.4, color=C[d], alpha=0.55)
        a.bar(i + 0.2, R[(d, "active")]["mem_mean_kb"] / 1024, 0.4, color=C[d])
        b.bar(i - 0.2, R[(d, "idle")]["cpu_mean"], 0.4, color=C[d], alpha=0.55)
        b.bar(i + 0.2, R[(d, "active")]["cpu_mean"], 0.4, color=C[d])
        for dx, ph in ((-0.2, "idle"), (0.2, "active")):
            b.text(i + dx, R[(d, ph)]["cpu_mean"] + 0.004, f"{R[(d, ph)]['cpu_mean']:.2f}", ha="center", fontsize=6.5)
    for ax, t in ((a, "Mean RSS per process (MiB)"), (b, "Mean CPU (%)")):
        ax.set_xticks(range(3))
        ax.set_xticklabels(["inotify", "auditd", "diff"], fontsize=8)
        ax.set_title(t, fontsize=8.5)
    a.set_ylim(0, 24)
    a.text(0.02, 0.98, "light = idle, dark = active", transform=a.transAxes, fontsize=7, va="top")
    save(fig, "resources")


def evasion():
    D = stats.detection()
    E = stats.evasion()
    fig, ax = plt.subplots(figsize=(4.2, 2.6))
    w = 0.26
    for i, d in enumerate(stats.DETECTORS):
        base = sum(D[(d, t)][0] for t in stats.TECHS) / sum(D[(d, t)][1] for t in stats.TECHS) * 100
        path = E[(d, "path")][0] / E[(d, "path")][1] * 100
        timing = E[(d, "timing")][0] / E[(d, "timing")][1] * 100
        for dx, v, kw in ((-w, base, {}), (0, path, dict(alpha=0.35, hatch="//", edgecolor="white")),
                          (w, timing, dict(alpha=0.6, hatch="..", edgecolor="white"))):
            ax.bar(i + dx, v, w, color=C[d], **kw)
            ax.text(i + dx, v + 2, f"{v:.0f}%", ha="center", fontsize=7.5)
    ax.set_xticks(range(3))
    ax.set_xticklabels(["inotify", "auditd", "baseline diff"])
    ax.set_ylabel("Detection rate (%)")
    ax.set_ylim(0, 128)
    ax.text(0.02, 0.99, "left: normal plant   middle: evasive path   right: plant-and-remove", transform=ax.transAxes, fontsize=6.5, va="top")
    save(fig, "evasion")


if __name__ == "__main__":
    for f in (latency, false_positives, resources, evasion):
        f()
    print("figures written to", OUT)
