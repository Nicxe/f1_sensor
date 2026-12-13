"""Check public replay counts against dated Race Control events in the archive."""

from collections import Counter
from pathlib import Path

from .season_audit.track_reference import counts


def reference(folder: Path):
    """Read public aggregate evidence from the per-driver reference."""
    return counts(folder)


def _verdict(row, key, expected):
    value = row.get(key)
    if expected is None:
        return "uncertain"
    if (key == "card" and row.get("status") != "ready") or value in {
        None,
        "None",
        "unavailable",
        "unknown",
    }:
        return "missing"
    return "correct" if value == str(expected) else "wrong"


def compare_limits(reference_points, baseline, candidate):
    """Expose shared errors and changes in correctness, even on a recovered card."""
    old, new = (r["checks"]["replay"]["sessions"] for r in (baseline, candidate))
    if reference_points.keys() != old.keys():
        raise ValueError("Track limits reference does not cover the recorded races")
    counts = {"sensor": Counter(), "card": Counter()}
    mismatches = []
    for race, points in reference_points.items():
        for mode, snapshots in old[race].items():
            for seconds, products in snapshots.items():
                source = points[seconds]
                before = products.get("track_limits", {})
                after = new[race][mode][seconds].get("track_limits", {})
                for key in counts:
                    a, b = (
                        _verdict(row, key, source["expected"])
                        for row in (before, after)
                    )
                    counts[key][f"{a}_to_{b}"] += 1
                    if b != "correct":
                        mismatches.append(
                            {
                                "session": race,
                                "seconds": int(seconds),
                                "mode": mode,
                                "output": key,
                                "baseline": before.get(key),
                                "candidate": after.get(key),
                                "transition": f"{a}_to_{b}",
                                **source,
                            }
                        )
    return {"counts": counts, "review": mismatches}
