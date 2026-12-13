"""Compare complete season observations by source event and replay checkpoint."""

from collections import Counter, defaultdict
from itertools import zip_longest
import json

from .season_audit import REPLAY_MODES
from .season_audit.boundaries import targets
from .season_track_limits import compare_limits

# Event coordinates, never the observed result. A corrected value on the same
# driver/line must not look like the disappearance of a different incident.
TRIGGER_FIELDS = (
    "stream",
    "line",
    "timing_line",
    "offset_ms",
    "driver",
    "member",
    "field",
    "part",
    "sector",
    "source_lap",
    "source",
    "index",
    "cycle",
    "sample",
    "seconds",
    "mode",
    "dataset",
    "channel",
    "phase",
)
MISSING = (None, "unknown", "unavailable")
CHECKS = ("session", "positions", "tyres", "feeds", "replay")


def _validate(meta, report, role):
    labels = meta["sessions"]
    races = {label for label in labels if label.endswith("_Race")}
    if (
        report["errors"]
        or report["result"] not in {"review", "no differences observed"}
        or report["year"] != meta["year"]
        or report["coverage"] != meta["coverage"]
        or report["revision"] != meta["revisions"][role]
        or report["component_dirty"]
        or not report["component_tree"]
        or len(set(labels)) != len(labels)
        or len(labels) != report["coverage"]["sessions"]
        or not races
    ):
        raise ValueError(f"Incomplete or inconsistent {role} scan")
    checks = report["checks"]
    if set(checks) != set(CHECKS):
        raise ValueError(f"Different checks on {role}")
    for name in CHECKS:
        group = checks[name]
        expected = labels
        if name == "replay":
            expected = races
            completed = group["sessions"]
        elif name in {"positions", "tyres"}:
            if name == "positions":
                expected = [s for s in labels if s.endswith(("_Race", "_Sprint"))]
            completed = group["per_session"]
        else:
            completed = group["scanned"]
        if sorted(completed) != sorted(expected):
            raise ValueError(f"Incomplete {role} coverage for {name}")
        totals = (
            {k: v["count"] for k, v in group["observations"].items()}
            if name == "session"
            else group["deviations"]
        )
        events = group["findings"]
        if Counter(row["code"] for row in events) != totals or any(
            row["session"] not in expected
            and not (
                name == "replay"
                and row["session"] in group.get("boundaries", {})
                and row["session"] in labels
            )
            and not (name == "feeds" and row["session"] == "")
            for row in events
        ):
            raise ValueError(f"Missing or misplaced {role} findings in {name}")
    products = None
    for race, paths in checks["replay"]["sessions"].items():
        if set(paths) != set(REPLAY_MODES):
            raise ValueError(f"Missing replay mode for {race}")
        for points in paths.values():
            if set(points) != {"60", "120", "748"}:
                raise ValueError(f"Incomplete checkpoints for {race}")
            if not any(
                row.get("sensor") not in MISSING
                for rows in points.values()
                for row in rows.values()
            ):
                raise ValueError(f"No comparable replay sensors for {race}")
            for rows in points.values():
                products = products or set(rows)
                if not rows or set(rows) != products:
                    raise ValueError(f"Inconsistent products for {race}")
                for row in rows.values():
                    if not {"sensor", "card", "status"} <= row.keys():
                        raise ValueError(f"Incomplete replay row for {race}")

    if "event_plan" in meta:
        _validate_sources(meta["event_plan"], checks["replay"], role)


def _validate_sources(plan, replay, role):
    """Fail on missing measurements, including a dropped repeat after rewind."""
    gaps = {(r["session"], r["seconds"], r["dataset"]) for r in replay["source_gaps"]}
    counts = Counter()
    for race, paths in replay["sessions"].items():
        for path in paths.values():
            for second, products in path.items():
                for key, row in products.items():
                    if len(row.get("details", ())) != 2:
                        raise ValueError(f"Incomplete {role} fields for {race} {key}")
                    if (race, second, key) not in gaps:
                        counts[key] += 2
    if counts != replay["source_counts"] or set(plan) != set(replay["boundaries"]):
        raise ValueError(f"Incomplete {role} source comparisons")
    events = Counter()
    for label, points in plan.items():
        paths = replay["boundaries"][label]
        if set(paths) != set(REPLAY_MODES):
            raise ValueError(f"Incomplete {role} event modes for {label}")
        for mode, rows in paths.items():
            for point, row in zip(targets(points, mode), rows, strict=True):
                key = point["product"]
                field = "rows" if key == "current_tyres" else "details"
                if len(row.get(field, ())) != 2 or any(
                    row.get(k) != v for k, v in point.items()
                ):
                    raise ValueError(f"Incomplete {role} event for {label} {key}")
                events[key] += 2
    if events != replay["boundary_counts"]:
        raise ValueError(f"Incomplete {role} boundary comparisons")


def _source_summary(baseline, candidate):
    """Count channel observations separately from individual mismatched fields."""
    old, new = (r["checks"]["replay"] for r in (baseline, candidate))
    for field in ("source_counts", "boundary_counts", "source_gaps"):
        if old.get(field) != new.get(field):
            raise ValueError(f"Different reference coverage for {field}")
    rows = defaultdict(Counter)
    for field, category in (("source_counts", "fixed"), ("boundary_counts", "events")):
        for product, count in new.get(field, {}).items():
            rows[product][category] = count
    for gap in new.get("source_gaps", []):
        rows[gap["dataset"]]["gaps"] += 1
    for label, report in (("baseline_fields", old), ("candidate_fields", new)):
        for finding in report["findings"]:
            if finding["code"].startswith(
                ("source_mismatch.", "event_mismatch.", "event_availability.")
            ):
                rows[finding["dataset"]][label] += 1
    return dict(rows)


def _key(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, ensure_ascii=False)


def _events(checks):
    grouped = defaultdict(Counter)
    for check, group in checks.items():
        for row in group["findings"]:
            identity = {k: row[k] for k in TRIGGER_FIELDS if k in row}
            if check in {"restart", "timing"}:
                identity.update(
                    {k: row[k] for k in ("attempt", "stage", "utc", "text") if k in row}
                )
            if "decision" in row:
                identity["decision_line"] = row["decision"]["line"]
            location = _key(identity)
            grouped[check, row["code"], row["session"], location][_key(row)] += 1
    return grouped


def finding_changes(before, after, *, earlier=None):
    """Pair observations at the same trigger, retaining repeated occurrences."""
    old, new = _events(before), _events(after)
    past = _events(earlier) if earlier else {}
    counts, by_code = Counter(), defaultdict(Counter)
    changes = []
    for key in sorted(old.keys() | new.keys()):
        check, code, session, _ = key
        a, b = old[key], new[key]
        kinds = by_code[f"{check}.{code}"]
        same = (a & b).total()
        if same:
            kinds["unchanged"] += same
            counts["unchanged"] += same
        # Match identical observations first, retaining repeated occurrences.
        returned = max(0, past[key].total() - a.total()) if key in past else 0
        for prev, curr in zip_longest(
            sorted((a - b).elements()), sorted((b - a).elements())
        ):
            kind = "new" if prev is None else "cleared" if curr is None else "changed"
            if kind == "new" and returned:
                kind = "returned"
                returned -= 1
            kinds[kind] += 1
            counts[kind] += 1
            changes.append(
                {
                    "check": check,
                    "session": session,
                    "code": code,
                    "change": kind,
                    "baseline": json.loads(prev) if prev else None,
                    "candidate": json.loads(curr) if curr else None,
                }
            )
    return {"counts": dict(counts), "by_code": dict(by_code), "changes": changes}


def _available(row, key):
    if row is None or row[key] in MISSING:
        return False
    return key == "sensor" or (row["status"] == "ready" and row["card"] != "None")


def _classify(a, b):
    if a is None:
        return "dataset_added"
    if b is None:
        return "dataset_removed"
    before, after = _available(a, "sensor"), _available(b, "sensor")
    if before != after:
        return "sensor_lost" if before else "sensor_gained"
    if _key(a) == _key(b):
        return "unchanged" if before else "unavailable_both"
    ready_a, ready_b = _available(a, "card"), _available(b, "card")
    if ready_a != ready_b:
        return "card_lost" if ready_a else "card_gained"
    if not before and not ready_a and {**a, "status": b["status"]} == b:
        return "gap_status_changed"
    return "value_changed"


def _changed_fields(a, b):
    """Report simultaneous changes even when card delivery also improved."""
    if not a or not b or a["sensor"] in MISSING or b["sensor"] in MISSING:
        return []

    def sensor_value(row, field):
        value = row.get(field)
        # Attributes carry the sensor and card projections in that order.
        return value[0] if isinstance(value, list) else value

    return sorted(
        field
        for field in (a.keys() | b.keys()) - {"status", "card"}
        if _key(sensor_value(a, field)) != _key(sensor_value(b, field))
    )


def _replay(baseline, candidate):
    old, new = (r["checks"]["replay"]["sessions"] for r in (baseline, candidate))
    changes = []
    counts, by_dataset = Counter(), defaultdict(Counter)
    sensor_changes = Counter()
    availability = {"sensor": Counter(), "card": Counter()}
    for session, paths in sorted(old.items()):
        for mode, points in paths.items():
            for seconds, before in sorted(
                points.items(), key=lambda pair: int(pair[0])
            ):
                after = new[session][mode][seconds]
                for dataset in sorted(before.keys() | after.keys()):
                    a, b = before.get(dataset), after.get(dataset)
                    for output, totals in availability.items():
                        prev, curr = _available(a, output), _available(b, output)
                        if prev == curr:
                            totals["both" if prev else "neither"] += 1
                        else:
                            totals["lost" if prev else "gained"] += 1
                    kind = _classify(a, b)
                    counts[kind] += 1
                    by_dataset[dataset][kind] += 1
                    if kind in {"unchanged", "unavailable_both"}:
                        continue
                    fields = _changed_fields(a, b)
                    if fields:
                        sensor_changes[dataset] += 1
                    changes.append(
                        {
                            "sensor_fields": fields,
                            "session": session,
                            "mode": mode,
                            "seconds": int(seconds),
                            "dataset": dataset,
                            "change": kind,
                            "baseline": a,
                            "candidate": b,
                        }
                    )
    return {
        "counts": dict(counts),
        "by_dataset": dict(by_dataset),
        "availability": availability,
        "changes": changes,
        "sensor_changes": dict(sensor_changes),
    }


def _costs(baseline, candidate):
    rows = [
        {"elapsed_seconds": r["elapsed_seconds"], **(r["resources"] or {})}
        for r in (baseline, candidate)
    ]
    old, new = rows
    return {
        key: {
            "baseline": old[key],
            "candidate": new[key],
            "delta": round(new[key] - old[key], 3),
        }
        for key in sorted(old.keys() & new.keys())
    }


def _deltas(before, after):
    return {
        key: {"baseline": before.get(key), "candidate": after.get(key)}
        for key in sorted(before.keys() | after.keys())
        if before.get(key) != after.get(key)
    }


def compare(meta, baseline, candidate):
    """Distinguish changes in observations from changes in public values."""
    _validate(meta, baseline, "baseline")
    _validate(meta, candidate, "candidate")
    if baseline["ha_version"] != candidate["ha_version"]:
        raise ValueError("Home Assistant versions differ")
    references = _source_summary(baseline, candidate)
    events = finding_changes(baseline["checks"], candidate["checks"])
    replay = _replay(baseline, candidate)
    counters = {}
    per_session = {}
    for name in CHECKS:
        left, right = (r["checks"][name] for r in (baseline, candidate))
        field = "comparable_values" if name == "replay" else "counts"
        for key, delta in _deltas(left.get(field, {}), right.get(field, {})).items():
            counters[f"{name}.{key}"] = delta
        if name in {"positions", "tyres"}:
            for label, before in left["per_session"].items():
                after = right["per_session"][label]
                if name == "tyres":
                    before, after = before["counts"], after["counts"]
                if changes := _deltas(before, after):
                    per_session.setdefault(label, {})[name] = changes
    limits = (
        compare_limits(meta["track_limits"], baseline, candidate)
        if "track_limits" in meta
        else None
    )
    review = bool(
        replay["changes"]
        or counters
        or any(row["gaps"] for row in references.values())
        or events["counts"]
        or per_session
        or (limits and limits["review"])
    )
    return {
        "result": "review" if review else "no differences observed",
        "inputs": meta,
        "ha_version": baseline["ha_version"],
        "reference_checks": references,
        "track_limits": limits,
        "findings": events,
        "replay": replay,
        "counter_changes": counters,
        "session_counter_changes": per_session,
        "resources": _costs(baseline, candidate),
    }


def _table(rows, columns):
    yield "| Check | " + " | ".join(columns) + " |"
    yield "|---|" + "---:|" * len(columns)
    for name, row in sorted(rows.items()):
        yield f"| {name} | " + " | ".join(str(row.get(k, 0)) for k in columns) + " |"


def _examples(events, replay):
    """Show one reproducible source or loss example per category."""
    seen = set()
    for change in events["changes"]:
        if change["change"] not in {"new", "changed"}:
            continue
        key = change["check"], change["code"], change["change"]
        if key in seen:
            continue
        seen.add(key)
        row = change["candidate"]
        at = ", ".join(f"{k} {row[k]}" for k in TRIGGER_FIELDS if k in row)
        yield f"- {change['change']} · {change['check']}.{change['code']} · {change['session'] or 'lifecycle'} {at}".rstrip()
    for change in replay["changes"]:
        kind, product = change["change"], change["dataset"]
        if (
            kind in {"sensor_lost", "card_lost", "dataset_removed"}
            and (kind, product) not in seen
        ):
            seen.add((kind, product))
            yield f"- {kind} · {product} · {change['session']} · {change['mode']} +{change['seconds']}s"


def _limits_table(limits):
    if limits is None:
        yield "No independent track limits reference supplied."
        return
    yield "Each count compares the sensor or card subscription with recorded deletions and warnings at the same timestamp."
    yield ""
    columns = sorted(set().union(*limits["counts"].values()))
    yield from _table(limits["counts"], columns)
    yield ""
    seen = set()
    for row in limits["review"]:
        key = (row["session"], row["output"], row["transition"])
        if key in seen:
            continue
        seen.add(key)
        yield (
            f"- {row['session']} · {row['output']} · {row['mode']} +{row['seconds']}s · "
            f"{row['transition']} · {row['baseline']} → {row['candidate']} · expected {row['expected']}"
        )


def markdown(result):
    """Render a compact review with links to the full paired evidence."""
    meta = result["inputs"]
    coverage = meta["coverage"]
    events = result["findings"]
    replay = result["replay"]
    gaps = Counter(
        feed for missing in coverage["missing_streams"].values() for feed in missing
    )
    lines = [
        f"# Season comparison {meta['year']} · {result['result'].upper()}",
        "",
        f"Baseline `{meta['revisions']['baseline']}` → candidate `{meta['revisions']['candidate']}`",
        "",
        f"Home Assistant {result['ha_version']} · {coverage['sessions']} sessions · {coverage['weekends']} weekends · {coverage['by_type']['Race']} races",
        "",
        "Missing inputs by session count — "
        + (", ".join(f"{k} {v}" for k, v in gaps.items()) or "none"),
        "",
        "[Inputs and fingerprints](inputs.json) · [Baseline](baseline.json) · [Candidate](candidate.json) · [All differences](comparison.json)",
        "",
        "## Independent checks of recorded values",
        "",
        "Fixed and events count sensor and card readings separately on each version. Gaps count checkpoints without a usable source before multiplying by modes and channels. The final two columns count mismatched fields, including missing values and event availability failures. One bug can affect many fields.",
        "",
        *_table(
            result["reference_checks"],
            ("fixed", "events", "gaps", "baseline_fields", "candidate_fields"),
        ),
        "",
        "## Track limits against Race Control",
        "",
        *_limits_table(result["track_limits"]),
        "",
        "## First examples of new or changed findings and lost values",
        "",
        *(list(_examples(events, replay)) or ["None observed."]),
        "",
        "## Findings by source event",
        "",
        "Each occurrence counts once. Cleared means the observation did not recur. Review new and changed evidence before attributing a defect.",
        "",
        *_table(
            events["by_code"] | {"**Total**": events["counts"]},
            ("new", "changed", "cleared", "unchanged"),
        ),
        "",
        "## Availability",
        "",
        "These counts track sensors and card subscriptions independently. A reading can appear on both at once. A present reading may still be wrong.",
        "",
        *_table(replay["availability"], ("lost", "gained", "both", "neither")),
        "",
        "## Sensor and card snapshots",
        "",
        "Each snapshot has one category. A sensor loss or gain takes precedence over a simultaneous card change. A changed value needs independent verification. Shared gaps provide no value comparison. The gap_status_changed column isolates a change of card status while both versions lack a reading.",
        "",
        *_table(
            replay["by_dataset"] | {"**Total**": replay["counts"]},
            sorted(replay["counts"]),
        ),
        "",
        "## Sensor changes with readings on both versions",
        "",
        "These counts overlap the snapshots above and include sampled sensor attributes and clock anchors, even when the card also gained or lost a value.",
        "",
        *(
            [
                f"- {key} · {value}"
                for key, value in sorted(replay["sensor_changes"].items())
            ]
            or ["None observed."]
        ),
        "",
        "## Audit process cost",
        "",
        "Single offline run per revision, including test setup. CPU covers the worker and its children. Memory is the highest single process peak. Live performance requires separate measurement.",
        "",
        *_table(result["resources"], ("baseline", "candidate", "delta")),
        "",
        "## Counters that changed",
        "",
        f"Timing or position counters changed in {len(result['session_counter_changes'])} sessions. See `session_counter_changes` for details, including changes that cancel out across sessions.",
        "",
        *_table(result["counter_changes"], ("baseline", "candidate")),
    ]
    return "\n".join(lines) + "\n"
