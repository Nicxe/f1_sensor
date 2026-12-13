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
from .season_quality.assessment import review_for_year
from .season_quality.history import evidence, load_previous
from .season_quality.report import quality_report, render
from .season_track_limits import reference

REPO = Path(__file__).resolve().parents[1]
RUNNER = Path("scripts/season_audit")
QUALITY = Path("scripts/season_quality")
COMPONENT = "custom_components/f1_sensor"
TEST_PROFILE = ("conftest.py", "pyproject.toml")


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


def _copy_test_profile(source, target):
    """Keep pytest fixtures and plugin selection paired with the current runner."""
    for name in TEST_PROFILE:
        shutil.copyfile(source / name, target / name)


def _scan(tmp, sha, year, races, quality=None):
    checkout = tmp / "source"
    _git(
        "clone", "--shared", "--quiet", "--no-checkout", "--", str(REPO), str(checkout)
    )
    _git("checkout", "--quiet", "--detach", sha, cwd=checkout)
    # Older revisions select a different HA pytest plugin. Only replace
    # runner configuration inside this disposable clone.
    _copy_test_profile(tmp / "profile", checkout)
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
    if quality is not None:
        # Older candidates need the new probes too. Never import integration
        # modules from the checkout that launched the comparison.
        tools = checkout / QUALITY
        if tools.exists():
            shutil.rmtree(tools)
        shutil.copytree(tmp / "quality", tools)
        subprocess.run(
            [
                sys.executable,
                "-m",
                "scripts.season_quality",
                str(tmp / "streams"),
                str(path),
                str(tmp / "probes.json"),
                str(quality["repeats"]),
                *quality["races"],
            ],
            cwd=checkout,
            env=env,
            check=True,
        )
        if _probe_digest(tools) != quality["sha256"]:
            raise ValueError("Quality probes changed during comparison")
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


def _probe_digest(tools):
    return _digest(tools, tools.rglob("*.py"))


def session_hashes(root, labels):
    return {
        label: _digest(
            root,
            (p for p in (root / label).glob("*.txt") if not p.name.startswith("._")),
        )
        for label in labels
    }


def run(args, output):
    refs = {"baseline": args.baseline, "candidate": args.candidate}
    pins = {k: _pin(ref) for k, ref in refs.items()}
    previous = load_previous(args.previous.expanduser()) if args.previous else None
    with tempfile.TemporaryDirectory(prefix="season-compare-") as work:
        tmp = Path(work)
        profile = tmp / "profile"
        profile.mkdir()
        _copy_test_profile(REPO, profile)
        runner = tmp / "runner"
        shutil.copytree(
            REPO / RUNNER, runner, ignore=shutil.ignore_patterns("__pycache__", "*.pyc")
        )
        tools = tmp / "quality"
        shutil.copytree(
            REPO / QUALITY, tools, ignore=shutil.ignore_patterns("__pycache__", "*.pyc")
        )
        streams = tmp / "streams"
        print(f"Snapshotting {args.year} recordings", flush=True)
        coverage = _snapshot(args.root, streams, args.year)
        labels = [p.relative_to(streams).as_posix() for p in sessions(streams)]
        races = [Path(p).name for p in labels if p.endswith("_Race")]
        if not races:
            raise ValueError("No recorded races")
        for race in args.timing_race:
            if races.count(race) != 1 or args.timing_race.count(race) != 1:
                raise ValueError(f"Expected one unique timing race for {race}")
        meta = {
            "year": args.year,
            "refs": refs,
            "revisions": pins,
            "coverage": coverage,
            "sessions": labels,
            "session_sha256": session_hashes(streams, labels),
            "reviewed_sources": review_for_year(args.year),
            "event_plan": _event_plan(streams, labels),
            "track_limits": {
                s: reference(streams / s) for s in labels if s.endswith("_Race")
            },
            "recordings_sha256": _digest(streams, streams.rglob("*.txt")),
            "runner_sha256": _digest(runner, runner.rglob("*.py")),
            "test_profile_sha256": _digest(profile, profile.iterdir()),
            "quality": {
                "sha256": _probe_digest(tools),
                "repeats": args.timing_repeats,
                "races": args.timing_race,
            },
            "python": sys.version,
            "platform": sys.platform,
        }
        _write(output / "inputs.json", meta)
        reports = {}
        for role, sha in pins.items():
            print(f"Scanning {role} {sha}, {len(races)} races", flush=True)
            report = _scan(
                tmp,
                sha,
                args.year,
                races,
                meta["quality"] if role == "candidate" else None,
            )
            if _digest(runner, runner.rglob("*.py")) != meta["runner_sha256"]:
                raise ValueError("Audit tools changed during comparison")
            if _digest(streams, streams.rglob("*.txt")) != meta["recordings_sha256"]:
                raise ValueError("Recordings changed during comparison")
            _write(output / f"{role}.json", report)
            reports[role] = report
        probes = json.loads((tmp / "probes.json").read_text(encoding="utf-8"))

    return write_comparison(
        output, meta, reports, args.fail_on_review, probes=probes, previous=previous
    )


def write_comparison(output, meta, reports, fail_on_review, *, probes, previous):
    """Write the human and machine views from the same paired reports."""
    result = compare(meta, **reports)
    summary = markdown(result)
    _write(output / "comparison.json", result)
    (output / "comparison.md").write_text(summary, encoding="utf-8")
    _write(output / "probes.json", probes)
    quality = quality_report(result, reports["candidate"], probes, previous)
    quality["evidence_sha256"] = evidence(output)
    _write(output / "quality.json", quality)
    (output / "quality.md").write_text(render(quality), encoding="utf-8")
    verdict = quality.get("assessment", {}).get("status", "unassessed")
    print(
        f"{verdict.upper()} | raw {quality['result'].upper()} | {output / 'quality.md'}"
    )
    return int(quality["result"] == "review" and fail_on_review)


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
    parser.add_argument(
        "--previous",
        type=Path,
        help="Directory of a reviewed season comparison to use as the previous candidate",
    )
    parser.add_argument(
        "--timing-race",
        action="append",
        default=[],
        metavar="YYYY-MM-DD_Race",
        help="Repeat this race instead of the default Monaco and Hungary controls. Repeat for multiple races.",
    )
    parser.add_argument(
        "--timing-repeats",
        type=int,
        default=3,
        help="Additional isolated runs per timing race (default 3)",
    )
    args = parser.parse_args()
    if args.timing_repeats < 1:
        parser.error("--timing-repeats must be positive")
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
        AttributeError,
        IndexError,
        subprocess.CalledProcessError,
    ) as exc:
        _write(
            output / "incomplete.json",
            {
                "result": "incomplete",
                "assessment": {"status": "fail"},
                "error": str(exc),
            },
        )
        print(f"INCOMPLETE | {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
