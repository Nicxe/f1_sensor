"""Summarise candidate quality separately from release and history differences."""

from collections import Counter
from pathlib import Path

from scripts.season_audit.reference import CHANNELS

from .assessment import assess, validate_deep
from .history import history
from .timing import select_races


def _validate(meta, probes, replay):
    if "session_sha256" in meta:
        if set(meta["session_sha256"]) != set(meta["sessions"]):
            raise ValueError("Incomplete recording fingerprints")
        validate_deep(meta["sessions"], probes)
    restart = probes["restart"]
    totals = Counter(sessions=len(meta["sessions"]))
    for row in restart["per_session"].values():
        totals.update(row)
    if (
        set(restart["per_session"]) != set(meta["sessions"])
        or totals != restart["counts"]
        or totals["other_session"] != totals["investigations"] + totals["track_limits"]
        or any(
            row["session"] not in restart["per_session"] for row in restart["findings"]
        )
    ):
        raise ValueError("Incomplete restart coverage")
    plan = meta["quality"]
    timing = probes["timing"]
    runs = timing["per_session"]
    missing = []
    expected = select_races(map(Path, meta["sessions"]), plan["races"], missing)
    if set(runs) != {folder.as_posix() for folder in expected}:
        raise ValueError("Wrong timing races")
    readings = {
        (session, second, key)
        for session in runs
        for second, products in replay["sessions"][session]["continuous"].items()
        for key in products
    }
    gaps = {
        (row["session"], row["seconds"], row["dataset"])
        for row in replay.get("source_gaps", [])
        if row["session"] in runs
    }
    observed = Counter()
    unstable = set()
    for row in timing["findings"]:
        if row["code"] == "missing_timing_session":
            continue
        key = (row["session"], row["seconds"], row["dataset"])
        if key not in readings or not 0 <= row["attempt"] <= plan["repeats"]:
            raise ValueError("Unexpected timing observation")
        if row["code"] == "timing_unstable":
            unstable.add(key)
        elif row["code"] == "timing_gap":
            observed[key] += 1
    counts = timing["counts"]
    if (
        observed != Counter(gaps)
        or counts["mismatches"]
        != sum(r["code"] == "timing_source_mismatch" for r in timing["findings"])
        or counts["unstable"] != len(unstable)
        or counts["gaps"] != len(missing) + len(gaps)
        or counts["source_checks"]
        != len(readings - gaps) * len(CHANNELS) * (1 + plan["repeats"])
        or missing
        != [
            row for row in timing["findings"] if row["code"] == "missing_timing_session"
        ]
        or len(runs) != counts["sessions"]
        or counts["runs"] != len(runs) * plan["repeats"]
        or any(
            [row["attempt"] for row in session["attempts"]]
            != list(range(plan["repeats"] + 1))
            for session in runs.values()
        )
    ):
        raise ValueError("Incomplete timing coverage")


def quality_report(comparison, candidate, probes, previous):
    meta = comparison["inputs"]
    _validate(meta, probes, candidate["checks"]["replay"])
    trend = history(previous, meta, candidate, probes)
    coverage = meta["coverage"]
    gaps = Counter(key for keys in coverage["missing_streams"].values() for key in keys)
    findings = {
        group: Counter(f["code"] for f in data["findings"])
        for group, data in (candidate["checks"] | probes).items()
    }
    refs = comparison["reference_checks"]
    changes = (
        trend["status"] == "not comparable"
        or trend.get("probes") == "not comparable"
        or trend.get("readings")
        or trend.get("coverage_changes")
        or trend.get("findings", {}).get("changes")
    )
    extended = {}
    if "session_sha256" in meta:
        losses = any(
            comparison["replay"]["counts"].get(key)
            for key in ("sensor_lost", "card_lost", "dataset_removed")
        )
        extended["assessment"] = assess(
            meta["session_sha256"],
            coverage["missing_streams"],
            candidate["checks"] | probes,
            meta["reviewed_sources"],
            full=True,
            changes=changes
            or losses
            or trend.get("probes") == "not measured previously",
        )
        for name in ("sector_laps", "radio"):
            extended[name] = probes[name]["counts"]
    review = (
        comparison["result"] == "review"
        or any(findings.values())
        or gaps
        or changes
        or extended.get("assessment", {}).get("status") in ("fail", "review")
    )
    return {
        **extended,
        "result": "review" if review else "no differences observed",
        "year": meta["year"],
        "revision": candidate["revision"],
        "component_tree": candidate["component_tree"],
        "ha_version": candidate["ha_version"],
        "baseline": meta["revisions"]["baseline"],
        "sessions": coverage["sessions"],
        "weekends": coverage["weekends"],
        "by_type": coverage["by_type"],
        "missing_streams": dict(gaps),
        "source": {
            "datasets": len(refs),
            **{
                field: sum(row.get(field, 0) for row in refs.values())
                for field in ("fixed", "events", "gaps", "candidate_fields")
            },
        },
        "observations": findings,
        "examples": {
            group: data["findings"][:5]
            for group, data in (candidate["checks"] | probes).items()
            if data["findings"]
        },
        "restart": probes["restart"]["counts"],
        "timing": probes["timing"]["counts"],
        "timing_sessions": list(probes["timing"]["per_session"]),
        "stable_findings": comparison["findings"]["counts"],
        "history": trend,
    }


def _counts(counts):
    return (
        ", ".join(f"{key} {count}" for key, count in sorted(counts.items())) or "none"
    )


def render(report):
    """Keep unknown coverage visible instead of displaying invented zeroes."""
    source = report["source"]
    restore = report["restart"]
    timing = report["timing"]
    trend = report["history"]
    lines = [
        f"# Season quality {report['year']} · {report['result'].upper()}",
        "",
        f"Candidate `{report['revision']}` · Home Assistant {report['ha_version']}",
        "",
        f"{report['weekends']} weekends · {report['sessions']} sessions · {_counts(report['by_type'])}",
        "",
        "| Candidate check | Observed |",
        "|---|---|",
        f"| Replay against recordings | {source['datasets']} datasets, {source['fixed'] + source['events']:,} readings ({source['fixed']:,} fixed and {source['events']:,} event), {source['candidate_fields']} mismatched fields |",
        f"| Missing inputs | Sessions per feed — {_counts(report['missing_streams'])}. {source['gaps']} fixed checkpoints without evidence |",
        f"| Restore and resend | {restore['sessions']} sessions, {restore['investigations']:,} investigation and penalty changes, {restore['track_limits']:,} track limits events, {restore['other_session']:,} cross-session checks |",
        f"| Continuous replay | {timing['runs']} additional runs in {timing['sessions']} races, {timing['unstable']} unstable readings, {timing['mismatches']} field mismatches, {timing['gaps']} gaps |",
        "",
        f"Timing controls ({timing['source_checks']:,} source checks including the original run) — {', '.join(report['timing_sessions']) or 'none available'}.",
        "",
        "An unstable reading is one dataset at one race checkpoint that differed in at least one attempt. Missing inputs do not count as matches.",
        "",
        "## Previous reviewed candidate",
        "",
    ]
    if trend["status"] == "compared":
        counts = trend["findings"]["counts"]
        lines += [
            f"Compared with `{trend['revision']}`. Additional probes were {trend['probes']}.",
            "",
            "| New | Returned | Changed | Unchanged | Cleared |",
            "|---:|---:|---:|---:|---:|",
            "| "
            + " | ".join(
                str(counts.get(k, 0))
                for k in ("new", "returned", "changed", "unchanged", "cleared")
            )
            + " |",
            "",
            f"{len(trend['readings'])} changed replay readings, including repeat visits. {len(trend['coverage_changes'])} changed coverage counters or session summaries.",
            "",
            "Returned means a trigger observed in the earlier stable scan disappeared from its reviewed candidate and appeared again. Counts describe observations, not confirmed defects.",
        ]
        for row in sorted(
            trend["findings"]["changes"], key=lambda r: r["change"] == "cleared"
        )[:10]:
            lines.append(
                f"- {row['change']} · {row['check']}.{row['code']} · {row['session']}"
            )
    elif trend["status"] == "not comparable":
        lines.append(
            f"Not comparable with `{trend['revision']}`. Different inputs — {', '.join(trend['differences'])}. No trend inferred."
        )
    else:
        lines.append(
            "No previous run supplied. Use `--previous` with a reviewed report directory to measure regressions."
        )
    lines += [
        "",
        "## Candidate observations",
        "",
        *(
            f"- {group} — {_counts(counts)}"
            for group, counts in report["observations"].items()
        ),
    ]
    if report["examples"]:
        lines += ["", "### First observations per check", ""]
        for group, rows in report["examples"].items():
            for row in rows:
                context = " · ".join(
                    f"{key} {row[key]}"
                    for key in (
                        "driver",
                        "sector",
                        "part",
                        "line",
                        "seconds",
                        "dataset",
                        "attempt",
                        "field",
                    )
                    if key in row
                )
                lines.append(
                    f"- {group}.{row['code']} · {row['session']}"
                    + (f" · {context}" if context else "")
                )
    lines += [
        "",
        "## Published baseline",
        "",
        f"Compared with `{report['baseline']}` — {_counts(report['stable_findings'])}. An improvement can also trigger review.",
        "",
        "[Quality details](quality.json) · [Probe evidence](probes.json) · [Release comparison](comparison.md) · [Candidate](candidate.json) · [Inputs](inputs.json)",
        "",
        "Offline checks cover selected fields. Live transport, audio playback and browser rendering require separate verification.",
        "",
    ]
    if "assessment" in report:
        assessment = report["assessment"]
        sector, radio = report["sector_laps"], report["radio"]
        lines[:1] = [
            f"# Season quality {report['year']} · {assessment['status'].upper()}",
            "",
            f"Raw comparison **{report['result'].upper()}**",
            "",
            *[
                f"- {key.title()} — {_counts(assessment[key])}"
                for key in ("failures", "review", "known")
            ],
            "",
            f"Sector laps · {sector['checked_splits']:,} checked of {sector['source_splits']:,} splits · {sector['sensor_checks']:,} sensor checks · {sector['checkpoint_checks']:,} restored checkpoints",
            "",
            f"Radio · {radio['captures']:,} source clips · {radio['matched']:,} normalized matches · {radio['visible_expected']:,} expected after deduplication · {radio['media_source_checks']:,} media requests checked · {radio['sensor_matches']:,} sensor matches · {radio['card_matches']:,} card matches · {radio['session_info_changes']} active session changes · {radio['handovers']} stop and restart checks · {radio['restores']} restores",
            *(
                []
                if radio["captures"]
                else [
                    "",
                    "No positive radio control in this selection. Session carryover and restore were not measured.",
                ]
            ),
        ]
    return "\n".join(lines)
