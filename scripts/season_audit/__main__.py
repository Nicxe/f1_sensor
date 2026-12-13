"""Audit the local archive against the component in the current Git checkout."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from importlib.metadata import version
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from time import monotonic
from xml.etree import ElementTree

from . import OBSERVED_ATTRIBUTES, REPLAY_MODES, boundaries, reference
from .archive import inventory, sessions

REPO = Path(__file__).resolve().parents[2]
COMPONENT = REPO / "custom_components/f1_sensor"


def _git(*args):
    return subprocess.check_output(["git", *args], cwd=REPO, text=True).strip()


def _timer_errors(path):
    """Only accept completed probes with the known driver-list teardown error."""
    cases = ElementTree.parse(path).findall(".//testcase")
    modes = {f"test_archive_replay[{mode}]": mode for mode in REPLAY_MODES}
    if sorted(row.get("name", "") for row in cases) != sorted(modes):
        return []
    timers = []
    for case in cases:
        for error in case:
            message = error.get("message", "")
            if (
                error.tag != "error"
                or not message.startswith(
                    'failed on teardown with "Failed: Lingering timer after job <Job call_later '
                )
                or "F1DriverListSensor._handle_coordinator_update.<locals>._do_write"
                not in message
            ):
                return []
            timers.append(modes[case.get("name")])
    return timers


def _replay(folder, *, collect_timers, probes=()):
    with tempfile.TemporaryDirectory() as output:
        junit = Path(output) / "probe.xml"
        probe = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "-q",
                "--tb=short",
                "--show-capture=no",
                f"--junitxml={junit}",
                "scripts/season_audit/replay.py",
            ],
            cwd=REPO,
            env={
                **os.environ,
                "F1_AUDIT_RACE": str(folder),
                "F1_AUDIT_OUTPUT": output,
                "F1_AUDIT_PROBES": json.dumps(probes),
            },
            check=False,
        )
        timers = (
            _timer_errors(junit)
            if collect_timers and probe.returncode == 1 and junit.exists()
            else []
        )
        if not timers:
            probe.check_returncode()
        return {
            key: json.loads((Path(output) / f"{key}.json").read_text())
            for key in REPLAY_MODES
        }, timers


def compare_replay(data, findings=None, session=""):
    """Check each subscription against HA, then compare the same point across paths."""
    issues = Counter()
    compared = Counter()
    fields = {
        **OBSERVED_ATTRIBUTES,
        "driver_positions": ("grid_position", "best_sectors"),
    }

    def record(code):
        issues[code] += 1
        if findings is not None:
            findings.append(
                {"session": session, "seconds": seconds, "dataset": key, "code": code}
            )

    connected = data["connected"]
    for mode in REPLAY_MODES:
        if data[mode].keys() != connected.keys():
            raise ValueError(f"Different replay checkpoints for {mode}")
    for seconds, products in connected.items():
        snapshots = {mode: data[mode][seconds] for mode in REPLAY_MODES}
        if any(rows.keys() != products.keys() for rows in snapshots.values()):
            raise ValueError(f"Different replay products at {seconds}s")
        for key in products:
            sensors = {}
            for mode, rows in snapshots.items():
                row = rows[key]
                if row["sensor"] in {None, "unknown", "unavailable"}:
                    continue
                compared[mode] += 1
                sensors[mode] = {key: row["sensor"]}
                if row["status"] != "ready" or row["card"] != row["sensor"]:
                    record(f"{mode}_vs_sensor.{key}")
                for field in fields.get(key, ()):
                    sensor, card = row[field]
                    sensors[mode][field] = sensor
                    if row["status"] == "ready" and sensor != card:
                        record(f"{mode}_vs_sensor.{field}")
            for mode, availability, mismatch in (
                ("late", "availability_changed", "sensor_changed_between_runs"),
                ("continuous", "continuous_vs_seek_availability", "continuous_vs_seek"),
            ):
                if ("connected" in sensors) != (mode in sensors):
                    record(f"{availability}.{key}")
                elif mode in sensors:
                    for field, value in sensors[mode].items():
                        if value != sensors["connected"][field]:
                            record(f"{mismatch}.{field}")
    if not compared:
        raise ValueError("No comparable replay sensor values")
    return issues, compared


def replay(root, extra_races, *, collect_timers=False):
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
    counts = Counter()
    findings = []
    source_counts = Counter()
    gaps = []
    event_counts = Counter()
    events = {}
    tasks = [(folder, ()) for folder in selected]
    for folder in sessions(root):
        if folder.name.endswith(("_Race", "_Sprint")):
            points = boundaries.plan(folder, reference.race_origin(folder))
            if points:
                tasks.append((folder, points))

    def probe(task):
        folder, points = task
        label = folder.relative_to(root).as_posix()
        print(
            f"Events {label} ({len(points)} points)" if points else f"Replay {label}",
            flush=True,
        )
        return _replay(folder, collect_timers=collect_timers, probes=points)

    # Each worker only launches a separate, isolated HA process. Reduce results
    # in recording order regardless of when a probe finishes.
    workers = int(os.environ.get("F1_AUDIT_WORKERS", "1"))
    if workers not in (1, 2, 3):
        raise ValueError("F1_AUDIT_WORKERS must be 1, 2 or 3")
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for (folder, points), (data, timers) in zip(
            tasks, pool.map(probe, tasks), strict=True
        ):
            label = folder.relative_to(root).as_posix()
            for mode in timers:
                findings.append(
                    {
                        "session": label,
                        "mode": mode,
                        "code": "driver_list_timer_after_unload",
                        **({"phase": "events"} if points else {}),
                    }
                )
            if points:
                start = reference.race_origin(folder)
                event_counts.update(
                    boundaries.compare(folder, start, label, points, data, findings)
                )
                events[label] = data
                continue
            details[label] = data
            _, compared = compare_replay(data, findings, label)
            counts.update(compared)
            matched, missing = reference.compare(folder, label, data, findings)
            source_counts.update(matched)
            gaps.extend(missing)
    issues = Counter(row["code"] for row in findings)
    return {
        "source_counts": dict(source_counts),
        "source_gaps": gaps,
        "boundary_counts": dict(event_counts),
        "boundaries": events,
        "deviations": dict(issues),
        "findings": findings,
        "comparable_values": dict(counts),
        "sessions": details,
    }


def _resources():
    """Measure the audit process and its completed children, including HA pytest."""
    if sys.platform not in {"darwin", "linux"}:
        return None
    import resource

    rows = [
        resource.getrusage(who)
        for who in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN)
    ]
    return {
        "cpu_seconds": round(sum(r.ru_utime + r.ru_stime for r in rows), 3),
        "peak_process_mib": round(
            max(r.ru_maxrss for r in rows)
            / (1048576 if sys.platform == "darwin" else 1024),
            2,
        ),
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
    parser.add_argument("--collect-timers", action="store_true", help=argparse.SUPPRESS)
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

    if not args.collect_timers:
        from scripts.compare_seasons import session_hashes
        from scripts.season_quality.assessment import assess, review_for_year, run_deep

        labels = [p.relative_to(root).as_posix() for p in sessions(root)]
        hashes = session_hashes(root, labels)
        report["session_sha256"] = hashes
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
            result = (
                run(root, COMPONENT)
                if run
                else replay(root, args.add_race, collect_timers=args.collect_timers)
            )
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
            if name == "replay" and result["source_gaps"]:
                flagged = True
                print(
                    "Missing replay evidence",
                    dict(Counter(x["reason"] for x in result["source_gaps"])),
                    flush=True,
                )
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
    # Paired comparisons run the extended probes once inside the candidate.
    # A standalone scan measures the local component and its selected replays.
    if not args.collect_timers:
        try:
            report["probes"] = run_deep(root, labels)
            if hashes != session_hashes(
                root, [p.relative_to(root).as_posix() for p in sessions(root)]
            ):
                raise ValueError("Recordings changed during probes")
            report["assessment"] = assess(
                hashes,
                gaps,
                report["checks"] | report["probes"],
                review_for_year(args.year),
                full=True,
                incomplete=bool(report["errors"]),
            )
            flagged |= report["assessment"]["status"] != "pass"
        except (
            ValueError,
            KeyError,
            TypeError,
            IndexError,
            OSError,
            RuntimeError,
            ImportError,
            subprocess.CalledProcessError,
        ) as exc:
            report["errors"]["quality"] = str(exc)
            report["assessment"] = {
                "status": "fail",
                "failures": {"incomplete measurement": 1},
            }
        print("Assessment", report["assessment"], flush=True)
    incomplete = bool(report["errors"]) or required_missing
    report["result"] = (
        "incomplete"
        if incomplete
        else "review"
        if flagged
        else "no differences observed"
    )
    report["resources"] = _resources()
    report["ha_version"] = version("homeassistant")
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
