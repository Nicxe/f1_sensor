"""Plan recorded event probes and retain both first and settled observations."""

from collections import Counter

from . import REPLAY_MODES, track_reference
from .reference import CHANNELS, MISSING, compare_row, differences
from .tyre_reference import changes, expectations, public_tyre, tyre_points


def plan(folder, start):
    points = track_reference.boundary_points(folder, start)
    for change in changes(folder, start):
        if (
            change["lap"] - (int(change["total"]) - int(change["age"])) + 1
            != change["first"]
        ):
            raise ValueError(
                f"Conflicting tyre age and exit lap at {folder.name}:{change['line']}"
            )
        tags = tyre_points(change)
        for tag in [
            *tags,
            "named_before",
            "exit_before",
            "enter_before",
            "confirmed_after",
            "confirmed_before",
            "named_after",
        ]:
            points.append(
                {
                    "product": "current_tyres",
                    "driver": change["driver"],
                    "line": change["line"],
                    "offset_ms": tags[tag],
                    "phase": tag,
                }
            )
    return points


def measure(row, point):
    result = {k: row[k] for k in ("status", "card", "sensor")}
    if point["product"] == "current_tyres":
        result["rows"] = [public_tyre(attrs, point["driver"]) for attrs in row["raw"]]
    else:
        result["details"] = [
            track_reference.details(point["product"], attrs) for attrs in row["raw"]
        ]
    return result


def targets(points, mode):
    """Continuous playback visits every driver once per instant, including ties."""
    if mode != "continuous":
        return points
    unique = {
        (
            point["offset_ms"],
            point.get("product"),
            point.get("driver"),
            point.get("line"),
        ): point
        for point in points
    }
    return sorted(unique.values(), key=lambda point: point["offset_ms"])


def compare(folder, start, label, points, paths, findings):
    """Require every requested transition, including repeated backward seeks."""
    tyre = [p for p in points if p["product"] == "current_tyres"]
    track = {p["offset_ms"] / 1000 for p in points if p["product"] == "track_limits"}
    expected = expectations(folder, start, tyre) if tyre else {}
    limits = track_reference.reference(folder, start, tuple(track)) if track else {}
    counts = Counter()
    for mode in REPLAY_MODES:
        for i, (point, row) in enumerate(
            zip(targets(points, mode), paths[mode], strict=True)
        ):
            if any(row[k] != v for k, v in point.items()):
                raise ValueError(f"Different event for {label} {mode} #{i}")
            product = point["product"]
            offset = point["offset_ms"]
            location = {
                "session": label,
                "mode": mode,
                "sample": i,
                "dataset": product,
                **point,
            }
            if product == "current_tyres":
                want = expected[offset, point["driver"]]
                if not want["expected"]:
                    raise ValueError(f"No tyre reference for {location}")
                for channel, actual in zip(CHANNELS, row["rows"], strict=True):
                    for field, value, seen in differences(want["expected"], actual):
                        findings.append(
                            {
                                **location,
                                "channel": channel,
                                "field": field,
                                "expected": value,
                                "actual": seen,
                                "source": want["source"],
                                "code": "event_mismatch.current_tyres",
                            }
                        )
                if (
                    row["status"] != "ready"
                    or row["sensor"] in MISSING
                    or row["card"] != row["sensor"]
                ):
                    findings.append(
                        {**location, "code": "event_availability.current_tyres"}
                    )
            else:
                target = limits[str(offset / 1000)][product]
                if "gap" in target:
                    raise ValueError(
                        f"Missing event reference for {location}: {target['gap']}"
                    )
                findings.extend(compare_row(row, target, location))
            counts[product] += len(CHANNELS)
    return dict(counts)
