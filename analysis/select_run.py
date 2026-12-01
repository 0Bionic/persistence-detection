#!/usr/bin/env python3
"""Copy raw results into a new directory, keeping only records at or after a cutoff.

results/*.jsonl and resources.csv are append-only across runs, so earlier
--quick passes (made before bug fixes) sit alongside the full run. This keeps
the raw files untouched and writes a filtered copy for the report's analysis.

Usage: python3 analysis/select_run.py --since 2026-11-30T00:00:00Z --out results/final_run
"""
import argparse, csv, datetime, json
from pathlib import Path

TIME_KEYS = ("plant_time_epoch_ns", "observation_time_epoch_ns", "event_time_epoch_ns", "sample_time_epoch_ns")


def ts(rec):
    for k in TIME_KEYS:
        if rec.get(k) is not None:
            return int(rec[k])
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="results")
    ap.add_argument("--out", required=True)
    ap.add_argument("--since", required=True, help="ISO UTC time, e.g. 2026-11-30T00:00:00Z")
    ap.add_argument("--timing-rerun", help="evasion_results.jsonl from a timing-only Experiment D rerun; "
                    "it replaces the timing records of the main file (those predate the per-detector fix)")
    a = ap.parse_args()
    cutoff = int(datetime.datetime.fromisoformat(a.since.replace("Z", "+00:00")).timestamp() * 1e9)
    src, out = Path(a.src), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    kept_alerts = set()
    for name in ("plants.jsonl", "alerts.jsonl", "evasion_results.jsonl"):
        n = k = 0
        with open(src / name) as f, open(out / name, "w") as o:
            for line in f:
                rec = json.loads(line); n += 1
                t = ts(rec)
                if name == "evasion_results.jsonl" and a.timing_rerun and rec.get("evasion_label") == "timing":
                    continue  # replaced below
                if t is not None and t >= cutoff:
                    o.write(line); k += 1
                    if name == "alerts.jsonl":
                        kept_alerts.add(rec["alert_id"])
        print(f"{name}: kept {k}/{n}")
    if a.timing_rerun:
        with open(a.timing_rerun) as f, open(out / "evasion_results.jsonl", "a") as o:
            rerun = [l for l in f if json.loads(l)["evasion_label"] == "timing"]
            o.writelines(rerun)
        print(f"evasion_results.jsonl: + {len(rerun)} timing records from {a.timing_rerun}")
    n = k = 0
    with open(src / "classifications.jsonl") as f, open(out / "classifications.jsonl", "w") as o:
        for line in f:
            n += 1
            if json.loads(line).get("alert_id") in kept_alerts:
                o.write(line); k += 1
    print(f"classifications.jsonl: kept {k}/{n}")
    with open(src / "resources.csv") as f:
        rd = csv.DictReader(f); rows = list(rd)
    keep = [r for r in rows if int(r["sample_time_epoch_ns"]) >= cutoff]
    with open(out / "resources.csv", "w", newline="") as o:
        w = csv.DictWriter(o, fieldnames=rd.fieldnames); w.writeheader(); w.writerows(keep)
    print(f"resources.csv: kept {len(keep)}/{len(rows)}")


if __name__ == "__main__":
    main()
