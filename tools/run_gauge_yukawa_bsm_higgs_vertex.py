"""Replay the W20 singlet portal correction using the archived W17/W19 pair."""

import argparse
import json
from pathlib import Path

from physics_lab.search.gauge_yukawa_bsm_higgs_vertex import run_higgs_vertex_campaign


def main() -> int:
    directory = Path(__file__).resolve().parents[1] / "docs" / "validation"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--w17-report", type=Path, default=directory / "gauge_yukawa_bsm_threshold_matching_2026-11-16.json")
    parser.add_argument("--w19-report", type=Path, default=directory / "gauge_yukawa_bsm_on_shell_2026-11-23.json")
    parser.add_argument("--output", type=Path, default=directory / "gauge_yukawa_bsm_higgs_vertex_2026-12-01.json")
    args = parser.parse_args()
    report = run_higgs_vertex_campaign(
        json.loads(args.w17_report.read_text(encoding="utf-8")),
        json.loads(args.w19_report.read_text(encoding="utf-8")),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(report["status_counts"], sort_keys=True))
    return int(bool(report["status_counts"].get("RESIDUE_CROSSCHECK_FAILED")))


if __name__ == "__main__":
    raise SystemExit(main())
