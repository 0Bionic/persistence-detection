"""Numbers used by the report and slides, computed from results/final_run/.

results/final_run/ is produced by analysis/select_run.py (full run only).
"""
import csv, json, re, statistics as st
from collections import defaultdict
from pathlib import Path

RUN = Path(__file__).resolve().parent.parent / "results" / "final_run"
DETECTORS = ["inotify", "auditd", "baseline_diff"]
TECHS = ["cron", "systemd_user", "shell_rc", "ssh_authorized_keys", "xdg_autostart", "ld_preload"]


def jl(name):
    return [json.loads(l) for l in open(RUN / name)]


def latency():
    plants = {p["run_id"]: p for p in jl("plants.jsonl")}
    first = {}
    for a in jl("alerts.jsonl"):
        p = plants.get(a["run_id"])
        if not p:
            continue
        t = a["observation_time_epoch_ns"] - p["plant_time_epoch_ns"]
        if t >= 0 and ((a["run_id"], a["detector"]) not in first or t < first[(a["run_id"], a["detector"])]):
            first[(a["run_id"], a["detector"])] = t
    by = defaultdict(list)
    for (rid, d), t in first.items():
        iv = int(re.search(r"-i(\d+)-", rid).group(1)) if d == "baseline_diff" else None
        by[(d, iv)].append(t / 1e6)
    out = {}
    for k, v in by.items():
        v = sorted(v)
        out[k] = dict(n=len(v), mean=st.mean(v), median=st.median(v), p95=v[int(.95 * (len(v) - 1))], max=v[-1], min=v[0])
    return out


def latency_by_technique():
    """(detector, technique) -> median/max first-alert latency in ms, event-driven detectors only."""
    plants = {p["run_id"]: p for p in jl("plants.jsonl")}
    first = {}
    for a in jl("alerts.jsonl"):
        p = plants.get(a["run_id"])
        if not p or a["detector"] == "baseline_diff":
            continue
        t = a["observation_time_epoch_ns"] - p["plant_time_epoch_ns"]
        k = (a["run_id"], a["detector"])
        if t >= 0 and (k not in first or t < first[k]):
            first[k] = t
    by = defaultdict(list)
    for (rid, d), t in first.items():
        by[(d, plants[rid]["technique"])].append(t / 1e6)
    return {k: dict(n=len(v), median=st.median(v), max=max(v)) for k, v in by.items()}


def detection():
    plants = {p["run_id"]: p for p in jl("plants.jsonl")}
    hit = set((a["run_id"], a["detector"]) for a in jl("alerts.jsonl") if a["run_id"] in plants)
    res = {}
    for d in DETECTORS:
        for t in TECHS:
            ids = [r for r, p in plants.items() if p["technique"] == t]
            res[(d, t)] = (sum((r, d) in hit for r in ids), len(ids))
    return res


def alert_volume():
    c = defaultdict(int)
    for a in jl("alerts.jsonl"):
        if a["experiment_id"] == "A":
            c[a["detector"]] += 1
    return dict(c)


def false_positives():
    cls = {c["alert_id"] for c in jl("classifications.jsonl") if c["classification"] == "false_positive"}
    c = defaultdict(int)
    for a in jl("alerts.jsonl"):
        if a["experiment_id"] == "B" and a["alert_id"] in cls:
            c[(a["detector"], a["technique"])] += 1
    return dict(c)


def resources():
    rows = defaultdict(list)
    for r in csv.DictReader(open(RUN / "resources.csv")):
        rows[(r["detector"], r["phase"])].append(r)
    out = {}
    for k, rs in rows.items():
        cpu = [float(r["cpu_percent"]) for r in rs if r["cpu_percent"] != ""]
        mem = [float(r["resident_memory_kb"]) for r in rs if r["resident_memory_kb"] != ""]
        wr = [float(r["write_bytes_delta"]) for r in rs if r["write_bytes_delta"] != ""]
        out[k] = dict(cpu_mean=st.mean(cpu), cpu_max=max(cpu), mem_mean_kb=st.mean(mem), mem_max_kb=max(mem), write_total=sum(wr),
                      procs=len({r["pid"] for r in rs}))
    return out


def evasion():
    """(detector, label) -> (detected, total); path only is valid, see report."""
    c = defaultdict(lambda: [0, 0])
    for r in jl("evasion_results.jsonl"):
        k = (r["detector"], r["evasion_label"])
        c[k][1] += 1
        c[k][0] += bool(r["detected"])
    return {k: tuple(v) for k, v in c.items()}


if __name__ == "__main__":
    for f in (latency, latency_by_technique, detection, alert_volume, false_positives, resources, evasion):
        print(f.__name__)
        for k, v in sorted(f().items(), key=str):
            print("  ", k, v)
