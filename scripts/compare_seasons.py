"""Run identical offline season checks against two pinned local Git revisions."""

import argparse
from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from .season_audit.archive import inventory, sessions
from .season_audit.boundaries import plan
from .season_audit.tyre_reference import race_origin
from .season_comparison import compare, markdown
from .season_track_limits import reference

REPO = Path(__file__).resolve().parents[1]
RUNNER = Path("scripts/season_audit")
COMPONENT = "custom_components/f1_sensor"


def _git(*args, cwd=REPO):
    return subprocess.check_output(["git", *args], cwd=cwd, text=True).strip()


def _pin(ref):
    return _git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}")


def _digest(root, paths):
    digest = hashlib.sha256()
    for path in sorted(paths):
        digest.update(path.relative_to(root).as_posix().encode() + b"\0")
        with path.open("rb") as stream:
            digest.update(hashlib.file_digest(stream, "sha256").digest())
    return digest.hexdigest()


def _snapshot(root, target, year):
    """Read the potentially remote archive once. Both probes use these same bytes."""
    for folder in sessions(root):
        dest = target / folder.relative_to(root)
        dest.mkdir(parents=True)
        for src in folder.glob("*.txt"):
            if src.name.startswith("._"):
                continue
            shutil.copyfile(src, dest / src.name)
    coverage = inventory(target, year)
    if any(set(gaps) - {"TeamRadio"} for gaps in coverage["missing_streams"].values()):
        raise ValueError(f"Required streams missing: {coverage['missing_streams']}")
    return coverage


def _event_plan(root, labels):
    """Retain the requested coordinates independently of returned observations."""
    return {
        label: points
        for label in labels
        if label.endswith(("_Race", "_Sprint"))
        and (points := plan(root / label, race_origin(root / label)))
    }


def _scan(tmp, sha, year, races):
    checkout = tmp / "source"
    _git(
        "clone", "--shared", "--quiet", "--no-checkout", "--", str(REPO), str(checkout)
    )
    _git("checkout", "--quiet", "--detach", sha, cwd=checkout)
    if (checkout / RUNNER).exists():
        shutil.rmtree(checkout / RUNNER)
    shutil.copytree(tmp / "runner", checkout / RUNNER)
    command = [
        sys.executable,
        "-m",
        "scripts.season_audit",
        "--root",
        str(tmp / "streams"),
        "--year",
        str(year),
        "--collect-timers",
    ]
    for race in races:
        command.extend(("--add-race", race))
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in {"PYTHONPATH", "PYTEST_ADDOPTS", "PYTEST_PLUGINS"}
    }
    probe = subprocess.run(command, cwd=checkout, env=env, check=False)
    path = checkout / "test-results" / f"season-audit-{year}.json"
    if not path.is_file():
        raise ValueError(f"{sha} produced no audit report (exit {probe.returncode})")
    report = json.loads(path.read_text(encoding="utf-8"))
    if probe.returncode:
        raise ValueError(
            f"{sha} audit failed (exit {probe.returncode}): {report.get('errors')}"
        )
    if _digest(checkout / RUNNER, (checkout / RUNNER).rglob("*.py")) != _digest(
        tmp / "runner", (tmp / "runner").rglob("*.py")
    ):
        raise ValueError(f"Runner changed during {sha}")
    if (
        report["revision"] != sha
        or report["component_tree"] != _git("rev-parse", f"{sha}:{COMPONENT}")
        or report["component_dirty"]
        or _git("status", "--porcelain", "--", COMPONENT, cwd=checkout)
    ):
        raise ValueError(f"Component changed or incorrect revision for {sha}")
    shutil.rmtree(checkout)
    return report


def _write(path, data):
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def run(args, output):
    refs = {"baseline": args.baseline, "candidate": args.candidate}
    pins = {k: _pin(ref) for k, ref in refs.items()}
    with tempfile.TemporaryDirectory(prefix="season-compare-") as work:
        tmp = Path(work)
        runner = tmp / "runner"
        shutil.copytree(
            REPO / RUNNER, runner, ignore=shutil.ignore_patterns("__pycache__", "*.pyc")
        )
        streams = tmp / "streams"
        print(f"Snapshotting {args.year} recordings", flush=True)
        coverage = _snapshot(args.root, streams, args.year)
        labels = [p.relative_to(streams).as_posix() for p in sessions(streams)]
        races = [Path(p).name for p in labels if p.endswith("_Race")]
        if not races:
            raise ValueError("No recorded races")
        meta = {
            "year": args.year,
            "refs": refs,
            "revisions": pins,
            "coverage": coverage,
            "sessions": labels,
            "event_plan": _event_plan(streams, labels),
            "track_limits": {
                s: reference(streams / s) for s in labels if s.endswith("_Race")
            },
            "recordings_sha256": _digest(streams, streams.rglob("*.txt")),
            "runner_sha256": _digest(runner, runner.rglob("*.py")),
            "python": sys.version,
            "platform": sys.platform,
        }
        _write(output / "inputs.json", meta)
        reports = {}
        for role, sha in pins.items():
            print(f"Scanning {role} {sha}, {len(races)} races", flush=True)
            report = _scan(tmp, sha, args.year, races)
            if _digest(runner, runner.rglob("*.py")) != meta["runner_sha256"]:
                raise ValueError("Audit tools changed during comparison")
            if _digest(streams, streams.rglob("*.txt")) != meta["recordings_sha256"]:
                raise ValueError("Recordings changed during comparison")
            _write(output / f"{role}.json", report)
            reports[role] = report

    return write_comparison(output, meta, reports, args.fail_on_review)


def write_comparison(output, meta, reports, fail_on_review):
    """Write the human and machine views from the same paired reports."""
    result = compare(meta, **reports)
    summary = markdown(result)
    _write(output / "comparison.json", result)
    (output / "comparison.md").write_text(summary, encoding="utf-8")
    print(f"{result['result'].upper()} | {output / 'comparison.md'}")
    return int(result["result"] == "review" and fail_on_review)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--baseline", required=True, help="Local tag of the published stable release"
    )
    parser.add_argument(
        "--candidate",
        required=True,
        help="Candidate commit or ref, for example origin/dev",
    )
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument(
        "--root",
        type=Path,
        help="Streams directory, or set F1_ARCHIVE_ROOT to its archive",
    )
    parser.add_argument("--fail-on-review", action="store_true")
    args = parser.parse_args()
    if args.root is None:
        if not os.environ.get("F1_ARCHIVE_ROOT"):
            parser.error("Pass --root or set F1_ARCHIVE_ROOT")
        args.root = (
            Path(os.environ["F1_ARCHIVE_ROOT"])
            / str(args.year)
            / "import_requests/Streams"
        )
    args.root = args.root.expanduser().resolve()
    results = REPO / "test-results"
    results.mkdir(exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    output = Path(
        tempfile.mkdtemp(dir=results, prefix=f"season-compare-{args.year}-{stamp}-")
    )
    print(f"Output: {output}", flush=True)
    try:
        return run(args, output)
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        subprocess.CalledProcessError,
    ) as exc:
        _write(output / "incomplete.json", {"result": "incomplete", "error": str(exc)})
        print(f"INCOMPLETE | {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
