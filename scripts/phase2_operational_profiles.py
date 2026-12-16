#!/usr/bin/env python3
"""Training-only descriptive operational and root-cause profiles."""

from __future__ import annotations

import csv
import hashlib
import platform
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import scipy

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/raw/distributed_system_architecture_stress_dataset.csv"
ASSIGNMENTS = ROOT / "results/split_assignments.csv"
PLAN = ROOT / "results/analysis_plan.json"
OUT = ROOT / "results/phase2_operational_profiles.json"
REPORT = ROOT / "results/phase2_operational_report.md"
ARCHS = ["event_driven", "hybrid", "microservices", "monolith", "serverless"]
STATES = ["healthy", "degraded", "cascading_failure", "total_outage"]
METRICS = ["cpu_utilization_percent", "memory_utilization_percent", "network_latency_ms",
           "packet_loss_percent", "avg_latency_ms", "p95_latency_ms", "error_rate_percent"]
FLAGS = ["db_connection_pool_exhausted", "retry_storm_detected", "circuit_breaker_open"]


def sha256(path: Path) -> str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()


def main() -> None:
    plan=json.loads(PLAN.read_text())
    if sha256(DATA)!=plan["dataset_sha256"]:
        raise SystemExit("Dataset hash mismatch")
    assignment=pd.read_csv(ASSIGNMENTS)
    train_idx=set(assignment.loc[assignment.split=="train","row_index"].astype(int))
    rows=[]
    with DATA.open("r",newline="",encoding="utf-8-sig") as f:
        for i,row in enumerate(csv.DictReader(f)):
            if i in train_idx:
                rows.append(row)
    df=pd.DataFrame(rows)
    for c in METRICS:
        df[c]=df[c].astype(float)
    result={"dataset_sha256":plan["dataset_sha256"],"split_assignment_sha256":sha256(ASSIGNMENTS),
            "scope":"Training split only; operational fields are post-deployment descriptive indicators.",
            "versions":{"python":platform.python_version(),"numpy":np.__version__,"pandas":pd.__version__,"scipy":scipy.__version__},
            "by_architecture_state":{},"flags_by_architecture_state":{},"root_causes_by_architecture_state":{}}
    for arch in ARCHS:
        result["by_architecture_state"][arch]={}
        result["flags_by_architecture_state"][arch]={}
        result["root_causes_by_architecture_state"][arch]={}
        for state in STATES:
            g=df[(df.architecture_type==arch)&(df.system_state==state)]
            if g.empty:
                continue
            result["by_architecture_state"][arch][state]={"n":len(g),"metrics":{}}
            for c in METRICS:
                a=g[c].to_numpy()
                result["by_architecture_state"][arch][state]["metrics"][c]={
                    "min":float(np.min(a)),"p25":float(np.quantile(a,.25)),
                    "median":float(np.quantile(a,.5)),"p75":float(np.quantile(a,.75)),
                    "p95":float(np.quantile(a,.95)),"max":float(np.max(a))}
            result["flags_by_architecture_state"][arch][state]={
                flag:{"n_positive":int((g[flag].astype(int)==1).sum()),"n":len(g)} for flag in FLAGS}
            cc=Counter(g.root_cause)
            result["root_causes_by_architecture_state"][arch][state]=dict(sorted(cc.items()))
    OUT.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    lines=["# Phase 2: Post-deployment operational and recorded-cause profiles","",
           f"Dataset SHA-256: `{result['dataset_sha256']}`  ",
           f"Split assignment SHA-256: `{result['split_assignment_sha256']}`  ",
           "Scope: training rows only. These are descriptive distributions by recorded state, not pre-deployment predictors or causal explanations.","",
           "## Operational metric distributions by architecture and state","",
           "Values are median [25th, 75th percentile]; sample size is shown. Operational metrics are measured at/around the snapshot and cannot be used in the primary pre-deployment recommender.","",
           "| Architecture | State | n | CPU % | Memory % | Network ms | Packet loss % | Avg latency ms | p95 latency ms | Error rate % |","|---|---|---:|---|---|---|---|---|---|---|"]
    for arch in ARCHS:
        for state in STATES:
            d=result["by_architecture_state"][arch].get(state)
            if not d: continue
            def fmt(name:str)->str:
                m=d["metrics"][name]
                return f"{m['median']:.2f} [{m['p25']:.2f}, {m['p75']:.2f}]"
            lines.append("| "+" | ".join([arch,state,str(d['n']),fmt("cpu_utilization_percent"),
                fmt("memory_utilization_percent"),fmt("network_latency_ms"),fmt("packet_loss_percent"),
                fmt("avg_latency_ms"),fmt("p95_latency_ms"),fmt("error_rate_percent")])+" |")
    lines += ["","## Operational flags and recorded causes","",
              "Flag and root-cause counts by state are in `results/phase2_operational_profiles.json`; the flag denominator is the corresponding architecture/state row count.",
              "Recorded `root_cause` is treated as a dataset label, not a verified diagnosis. Flags/cause categories are strongly state-specific in this dataset and may encode outcome information.",
              "","## Limits","",
              "- Error rate above 15% perfectly separates severe from non-severe labels in the source data; its strong distributional separation is not evidence of an independently validated operational threshold.",
              "- Operational metrics are contemporaneous/post-deployment measurements. These profiles support descriptive diagnosis only and do not establish early warning, causation, or intervention effects.",
              "- No threshold was inferred or selected from these post-deployment distributions.","",
              "## Reproduction","","```bash",".venv/bin/python scripts/phase2_operational_profiles.py","```",""]
    REPORT.write_text("\n".join(lines))
    manifest={"run_id":"phase2-operational-root-cause-descriptive-v1",
              "command":".venv/bin/python scripts/phase2_operational_profiles.py",
              "dataset_sha256":result["dataset_sha256"],
              "split_assignment_sha256":result["split_assignment_sha256"],
              "analysis_plan_sha256":sha256(PLAN),
              "results_sha256":sha256(OUT),
              "report_sha256":sha256(REPORT),
              "versions":result["versions"],
              "population":"Training split only; no test outcomes read.",
              "cost_usd":0,
              "limitations":["Descriptive post-deployment associations only.","Recorded causes not independently verified.","No threshold or causal diagnosis asserted."]}
    (ROOT/"results/experiment_manifest_operational.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    print(f"Wrote {REPORT.relative_to(ROOT)} and {OUT.relative_to(ROOT)}")


if __name__=="__main__":
    main()
