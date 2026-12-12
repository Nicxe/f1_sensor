"""Audit the local archive against the component in the current Git checkout."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from time import monotonic

from .archive import inventory, sessions

REPO = Path(__file__).resolve().parents[2]
COMPONENT = REPO / "custom_components/f1_sensor"


def _git(*args):
    return subprocess.check_output(["git", *args], cwd=REPO, text=True).strip()


def _replay(folder):
    with tempfile.TemporaryDirectory() as output:
        subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "scripts/season_audit/replay.py"],
            cwd=REPO,
            env={**os.environ, "F1_AUDIT_RACE": str(folder), "F1_AUDIT_OUTPUT": output},
            check=True,
        )
        return {
            key: json.loads((Path(output) / f"{key}.json").read_text())
            for key in ("connected", "late")
        }


def compare_replay(data):
    """Report unequal availability separately from a missing projection."""
    issues = Counter()
    compared = Counter()
    for seconds, before in data["connected"].items():
        after = data["late"][seconds]
        for key, row in before.items():
            late = after[key]
            usable = []
            for mode, value in (("connected", row), ("late", late)):
                if value["sensor"] in {None, "unknown", "unavailable"}:
                    continue
                usable.append(mode)
                compared[mode] += 1
                if value["status"] != "ready" or value["card"] != value["sensor"]:
                    issues[f"{mode}_vs_sensor.{key}"] += 1
                elif key == "track_weather":
                    for field in ("air_temperature", "track_temperature"):
                        sensor, card = value[field]
                        if sensor != card:
                            issues[f"{mode}_vs_sensor.{field}"] += 1
            if len(usable) == 1:
                issues[f"availability_changed.{key}"] += 1
            elif len(usable) == 2 and row["sensor"] != late["sensor"]:
                issues[f"sensor_changed_between_runs.{key}"] += 1
    if not compared:
        raise ValueError("No comparable replay sensor values")
    return issues, compared


def replay(root, extra_races):
    races = [p for p in sessions(root) if p.name.endswith("_Race")]
    selected = [
        p
        for p in races
        if p.parent.name.endswith(("_Singapore_Grand_Prix", "_Abu_Dhabi_Grand_Prix"))
    ]
    for folder in reversed(races):
        if len(selected) >= 2:
            break
        if folder not in selected:
            selected.append(folder)
    for name in extra_races:
        match = [folder for folder in races if folder.name == name]
        if len(match) != 1:
            raise ValueError(f"Expected one race directory named {name}")
        if match[0] not in selected:
            selected.extend(match)
    details = {}
    issues = Counter()
    counts = Counter()
    for folder in selected:
        data = _replay(folder)
        details[str(folder.relative_to(root))] = data
        problems, compared = compare_replay(data)
        issues.update(problems)
        counts.update(compared)
    return {
        "deviations": dict(issues),
        "comparable_values": dict(counts),
        "sessions": details,
    }


def main():
    start = monotonic()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument(
        "--root",
        type=Path,
        help="Streams directory. Alternatively set F1_ARCHIVE_ROOT to the directory containing the years.",
    )
    parser.add_argument(
        "--fail-on-findings",
        action="store_true",
        help="Exit 1 for any reported difference, including unresolved candidates.",
    )
    parser.add_argument(
        "--add-race",
        action="append",
        default=[],
        metavar="YYYY-MM-DD_Race",
        help="Include an additional recording in the replay checks. Repeat for more races.",
    )
    args = parser.parse_args()
    root = args.root
    if root is None:
        if not os.environ.get("F1_ARCHIVE_ROOT"):
            parser.error("Pass --root or set F1_ARCHIVE_ROOT")
        root = (
            Path(os.environ["F1_ARCHIVE_ROOT"])
            / str(args.year)
            / "import_requests/Streams"
        )
    root = root.expanduser().resolve()
    try:
        coverage = inventory(root, args.year)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    report = {
        "year": args.year,
        "revision": _git("rev-parse", "HEAD"),
        "component_tree": _git("rev-parse", "HEAD:custom_components/f1_sensor"),
        "component_dirty": bool(
            _git("status", "--porcelain", "--", "custom_components/f1_sensor")
        ),
        "coverage": coverage,
        "checks": {},
        "errors": {},
    }
    out = REPO / "test-results" / f"season-audit-{args.year}.json"
    out.parent.mkdir(exist_ok=True)
    print(
        f"{report['revision']} | {coverage['weekends']} weekends, {coverage['sessions']} sessions | {coverage['by_type']}",
        flush=True,
    )
    gaps = coverage["missing_streams"]
    if gaps:
        print(
            "Missing feeds by session count",
            dict(Counter(feed for missing in gaps.values() for feed in missing)),
        )
    from . import feeds, positions, session, tyres

    flagged = False
    for name, run in (
        ("session", session.audit),
        ("tyres", tyres.audit),
        ("positions", positions.audit),
        ("feeds", feeds.audit),
        ("replay", None),
    ):
        print(f"Checking {name}...", flush=True)
        try:
            result = run(root, COMPONENT) if run else replay(root, args.add_race)
            report["checks"][name] = result
            deltas = result.get("deviations", {})
            if name == "session":
                deltas = {
                    key: row["count"] for key, row in result["observations"].items()
                }
                if (
                    result["counts"].get("sessions_completed", 0)
                    != coverage["sessions"]
                ):
                    report["errors"][name] = "Incomplete session scan"
            if (
                name == "tyres"
                and result["counts"].get("sessions", 0) != coverage["sessions"]
            ):
                report["errors"][name] = "Incomplete tyre and timing scan"
            if name == "replay" and not result["sessions"]:
                report["errors"][name] = "No race available for replay"
            if deltas:
                flagged = True
                print("Review", deltas, flush=True)
        except (
            ValueError,
            TypeError,
            AttributeError,
            IndexError,
            StopIteration,
            KeyError,
            OSError,
            RuntimeError,
            subprocess.CalledProcessError,
        ) as exc:
            report["errors"][name] = str(exc)
            print(f"Incomplete {name} check: {exc}", file=sys.stderr)
    required_missing = any(set(missing) - {"TeamRadio"} for missing in gaps.values())
    incomplete = bool(report["errors"]) or required_missing
    report["result"] = (
        "incomplete"
        if incomplete
        else "review"
        if flagged
        else "no differences observed"
    )
    report["elapsed_seconds"] = round(monotonic() - start, 2)
    out.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"{report['result'].upper()} | {out}")
    if incomplete:
        return 2
    return int(flagged and args.fail_on_findings)


if __name__ == "__main__":
    sys.exit(main())
