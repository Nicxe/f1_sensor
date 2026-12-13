"""Check the two public channels independently against recorded source fields."""

from collections import Counter

from . import (
    context_reference,
    grid_reference,
    officials_reference,
    track_reference,
    tyre_reference,
)
from .tyre_reference import race_origin

CHECKPOINTS = (120, 748, 60)
CHANNELS = ("sensor", "card")
REFERENCES = (
    context_reference,
    grid_reference,
    officials_reference,
    track_reference,
    tyre_reference,
)
MISSING = (None, "None", "unknown", "unavailable")


def details(key, attrs, channel):
    """Whitelist the fields used for comparison, especially for radio clips."""
    if key in ("driver_list", "driver_positions", "starting_grid"):
        return grid_reference.details(key, attrs, channel)
    if key in ("current_tyres", "tyre_statistics"):
        return tyre_reference.details(key, attrs)
    if key == "track_limits":
        return track_reference.details(key, attrs)
    return context_reference.details(key, attrs) or officials_reference.details(
        key, attrs
    )


def differences(expected, actual, path=""):
    """Match complete nested data within the explicitly selected fields."""
    if isinstance(expected, dict) and isinstance(actual, dict):
        for key in sorted(expected.keys() | actual.keys()):
            field = f"{path}.{key}" if path else key
            if key not in actual or key not in expected:
                yield field, expected.get(key, "<absent>"), actual.get(key, "<absent>")
            else:
                yield from differences(expected[key], actual[key], field)
    elif isinstance(expected, list) and isinstance(actual, list):
        if len(expected) != len(actual):
            yield path + ".length", len(expected), len(actual)
        for i, (wanted, observed) in enumerate(zip(expected, actual, strict=False)):
            yield from differences(wanted, observed, f"{path}[{i}]")
    elif expected != actual or isinstance(expected, bool) != isinstance(actual, bool):
        yield path, expected, actual


def compare_row(row, expected, location):
    """A matching sensor and card can still both be wrong."""
    for channel, details_row in zip(CHANNELS, row["details"], strict=True):
        value = row[channel]
        wanted = expected["state"]
        check = {"state": wanted}
        seen = {"state": None if value in MISSING else value}
        fields = expected.get("attrs", {}).copy()
        if channel == "card":
            fields.update(expected.get("card_attrs", {}))
            if "status" in expected or wanted is not None:
                check["status"] = expected.get("status", "ready")
                seen["status"] = row["status"]
        check.update(fields)
        seen.update({key: details_row[key] for key in fields if key in details_row})
        for field, want, got in differences(check, seen):
            yield {
                **location,
                "channel": channel,
                "field": field,
                "expected": want,
                "actual": got,
                "source": expected["source"],
                "code": "source_mismatch." + location["dataset"],
            }


def compare(folder, label, data, findings):
    """Record missing evidence separately from successful checks."""
    start = race_origin(folder)
    references = {str(s): {} for s in CHECKPOINTS}
    for ref in REFERENCES:
        for second, values in ref.reference(folder, start, CHECKPOINTS).items():
            if references[second].keys() & values.keys():
                raise ValueError(f"Overlapping source checks at {second}")
            references[second].update(values)
    counts = Counter()
    gaps = []
    for second, expected in references.items():
        products = data["connected"][second]
        for key in products:
            source = expected.get(key, {"gap": "No source reference"})
            location = {"session": label, "dataset": key, "seconds": second}
            if "gap" in source:
                gaps.append({**location, "reason": source["gap"]})
                continue
            for mode, points in data.items():
                findings.extend(
                    compare_row(points[second][key], source, {**location, "mode": mode})
                )
                counts[key] += len(CHANNELS)
    return dict(counts), gaps
