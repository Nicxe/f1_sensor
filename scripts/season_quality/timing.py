"""Repeat continuous replay in fresh HA processes and retain intermittent errors."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from scripts.season_audit import reference
from scripts.season_audit.archive import sessions

_REPO = Path(__file__).resolve().parents[2]
# On these weekends the card could miss decisions delivered in a single burst.
_DEFAULTS = ("Monaco", "Hungarian")


def _probe(folder: Path, seed: int) -> dict:
    """Publish at normal integration cadence while replay skips wall-clock waits."""
    env = os.environ.copy()
    for key in ("PYTHONPATH", "PYTEST_ADDOPTS", "PYTEST_PLUGINS", "F1_AUDIT_PROBES"):
        env.pop(key, None)
    with tempfile.TemporaryDirectory() as output:
        env.update(
            PYTHONHASHSEED=str(seed),
            F1_AUDIT_RACE=str(folder.resolve()),
            F1_AUDIT_OUTPUT=output,
        )
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "-q",
                "--tb=short",
                "--show-capture=no",
                "scripts/season_audit/replay.py::test_archive_replay[continuous]",
            ],
            cwd=_REPO,
            env=env,
            check=True,
        )
        return json.loads(
            (Path(output) / "continuous.json").read_text(encoding="utf-8")
        )


def _references(folder: Path) -> dict:
    """Build the same independent expectations once for all attempts."""
    start = reference.race_origin(folder)
    expected = {str(s): {} for s in reference.CHECKPOINTS}
    for ref in reference.REFERENCES:
        for second, values in ref.reference(
            folder, start, reference.CHECKPOINTS
        ).items():
            if expected[second].keys() & values.keys():
                raise ValueError(f"Overlapping source checks at {second}")
            expected[second].update(values)
    return expected


def select_races(folders, races, findings):
    folders = [p for p in folders if p.name.endswith("_Race")]
    selected = []
    for key in races or _DEFAULTS:
        if races:
            matches = [p for p in folders if p.name == key]
        else:
            matches = [
                p for p in folders if p.parent.name.endswith(f"_{key}_Grand_Prix")
            ]
            if not matches:
                findings.append({"code": "missing_timing_session", "session": key})
                continue
        if len(matches) != 1 or matches[0] in selected:
            raise ValueError(f"Expected one unique timing race for {key}")
        selected.append(matches[0])
    return selected


def _check_attempt(
    label, attempt, points, original, sources, findings, counts, unstable
):
    if set(points) != set(sources):
        raise ValueError(f"Incomplete timing checkpoints for {label} attempt {attempt}")
    for second, products in sources.items():
        rows = points[second]
        if not products or set(rows) != set(products):
            raise ValueError(f"Incomplete timing products for {label} at {second}s")
        for key, source in products.items():
            row = rows[key]
            if (
                not {"card", "sensor", "status"} <= row.keys()
                or len(row.get("details", ())) != len(reference.CHANNELS)
                or not all(isinstance(d, dict) for d in row["details"])
            ):
                raise ValueError(
                    f"Incomplete timing row for {label} at {second}s {key}"
                )
            location = {
                "session": label,
                "seconds": second,
                "dataset": key,
                "attempt": attempt,
            }
            if attempt:
                # Retain the first changed field per reading. The independent
                # source check below still records every incorrect field.
                change = next(reference.differences(original[second][key], row), None)
                if change:
                    unstable.add((label, second, key))
                    field, initial, current = change
                    findings.append(
                        {
                            **location,
                            "code": "timing_unstable",
                            "field": field,
                            "original": initial,
                            "actual": current,
                        }
                    )
            if "gap" in source:
                if not attempt:
                    counts["gaps"] += 1
                    findings.append(
                        {
                            **location,
                            "code": "timing_gap",
                            "reason": source["gap"],
                        }
                    )
                continue
            counts["source_checks"] += len(reference.CHANNELS)
            for mismatch in reference.compare_row(row, source, location):
                counts["mismatches"] += 1
                findings.append({**mismatch, "code": "timing_source_mismatch"})


def run(root: Path, replay: dict, races: list[str], repeats: int) -> dict:
    """Compare attempt 0 and every new reading to the source as well as each other."""
    if repeats < 1:
        raise ValueError("At least one timing repeat is required")
    findings = []
    selected = select_races(sessions(root), races, findings)
    counts = {
        "sessions": len(selected),
        "runs": 0,
        "source_checks": 0,
        "gaps": len(findings),
        "mismatches": 0,
        "unstable": 0,
    }
    per_session = {}
    unstable = set()
    for folder in selected:
        label = folder.relative_to(root).as_posix()
        original = replay["sessions"][label]["continuous"]
        sources = _references(folder)
        attempts = []
        for attempt in range(repeats + 1):
            if attempt:
                print(f"Timing {label} attempt {attempt}/{repeats}", flush=True)
                points = _probe(folder, attempt)
            else:
                points = original
            _check_attempt(
                label, attempt, points, original, sources, findings, counts, unstable
            )
            attempts.append(
                {
                    "attempt": attempt,
                    "investigations": {
                        s: rows["investigations"] for s, rows in points.items()
                    },
                }
            )
        counts["runs"] += repeats
        per_session[label] = {"attempts": attempts}
    counts["unstable"] = len(unstable)
    return {"counts": counts, "findings": findings, "per_session": per_session}
