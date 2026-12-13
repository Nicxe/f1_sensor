"""Run the extra probes inside the candidate checkout, never the caller's HA."""

import argparse
import json
from pathlib import Path

from scripts.season_audit.archive import sessions

from . import restart, timing
from .assessment import run_deep


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("streams", type=Path)
    parser.add_argument("audit", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("repeats", type=int)
    parser.add_argument("races", nargs="*")
    args = parser.parse_args()
    from custom_components import f1_sensor

    expected = Path(__file__).resolve().parents[2] / "custom_components/f1_sensor"
    if Path(f1_sensor.__file__).resolve().parent != expected:
        raise ValueError("Quality probes imported the wrong integration")

    audit = json.loads(args.audit.read_text(encoding="utf-8"))
    print("Checking restored state and repeated Race Control messages", flush=True)
    restored = restart.run(args.streams)
    print("Repeating continuous replay in isolated HA processes", flush=True)
    repeated = timing.run(
        args.streams, audit["checks"]["replay"], args.races, args.repeats
    )
    labels = [p.relative_to(args.streams).as_posix() for p in sessions(args.streams)]
    deep = run_deep(args.streams, labels)
    args.output.write_text(
        json.dumps({"restart": restored, "timing": repeated, **deep}, allow_nan=False),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
