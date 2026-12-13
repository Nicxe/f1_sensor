"""Assess measured evidence separately from raw changes against a release."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import re

_LIMITS = {"sector_source_gap", "ideal_slower_than_segment_best"}
_EMPTY = {
    "status": "ready",
    "card": "None",
    "sensor": "unavailable",
    "details": [{"racing_number": None}, {"racing_number": None}],
}


def review_for_year(year):
    path = (
        Path(__file__).resolve().parents[2]
        / "quality"
        / "season-reviews"
        / f"{year}.json"
    )
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if (
        data["year"] != year
        or not data["sessions"]
        or not re.fullmatch("[0-9a-f]{40}", data["reviewed_revision"])
    ):
        raise ValueError("Invalid reviewed season")
    for label, item in data["sessions"].items():
        if (
            not label.startswith(f"{year}-")
            or item.keys() - {"sha256", "missing_radio", "sectors", "evidence_sha256"}
            or any(
                not re.fullmatch("[0-9a-f]{64}", item[k])
                for k in ("sha256", "evidence_sha256")
            )
            or item.get("missing_radio", True) is not True
            or any(
                row["code"] not in _LIMITS or "session" in row
                for row in item.get("sectors", [])
            )
        ):
            raise ValueError(f"Invalid source review for {label}")
    return data["sessions"]


def _radio_coverage(row, positive):
    required = {
        "sessions",
        "captures",
        "normalized",
        "matched",
        "sensor_matches",
        "card_matches",
        "visible_expected",
        "empty_sessions",
        "missing_streams",
        "empty_checks",
        "media_checks",
        "media_source_checks",
    }
    if not required <= row.keys() or row["sessions"] != 1:
        return False
    empty = row["captures"] == 0
    transition = empty and positive
    if row["empty_sessions"] != int(empty) or row["missing_streams"] > int(empty):
        return False
    if any(
        row.get(k) != int(transition)
        for k in ("handovers", "restores", "session_info_changes")
    ):
        return False
    if row["media_checks"] != (10 if transition else 0):
        return False
    if empty:
        # Start, three seek/late pairs and stop on both channels. A positive
        # control adds eleven observations per channel across entry lifetimes.
        return (
            row["empty_checks"] == (38 if transition else 16)
            and not row["visible_expected"]
        )
    return row["empty_checks"] >= 2 and 0 < row["visible_expected"] <= row["captures"]


def validate_deep(labels, probes):
    """Check individual session coverage before using aggregated evidence."""
    if not labels or len(set(labels)) != len(labels):
        raise ValueError("Empty or duplicate session selection")
    for name in ("sector_laps", "radio"):
        data = probes.get(name, {})
        rows = data.get("per_session", {})
        if set(rows) != set(labels):
            raise ValueError(f"Incomplete {name} coverage")
        totals = Counter(sessions=0 if name == "radio" else len(labels))
        if name == "sector_laps" and set(data.get("unproven_sha256", {})) != set(
            labels
        ):
            raise ValueError("Incomplete sector evidence fingerprints")
        positive = any(row.get("captures") for row in rows.values())
        observations = Counter(r["session"] for r in data["findings"])
        for label, row in rows.items():
            if any(type(n) is not int or n < 0 for n in row.values()):
                raise ValueError(f"Invalid {name} counters for {label}")
            if name == "sector_laps":
                if not (
                    row.get("sensor_checks")
                    and row.get("checked_splits", 0) > 0
                    and row.get("mismatches") == observations[label]
                    and re.fullmatch("[0-9a-f]{64}", data["unproven_sha256"][label])
                    and row["checked_splits"] + row.get("unproven", 0)
                    == row.get("source_splits")
                ):
                    raise ValueError(f"Missing sector evidence for {label}")
            elif not _radio_coverage(row, positive):
                raise ValueError(f"Missing radio evidence for {label}")
            totals.update(row)
        if dict(totals) != data.get("counts") or any(
            row["session"] not in rows or not row["code"] for row in data["findings"]
        ):
            raise ValueError(f"Inconsistent {name} observations")


def run_deep(root, labels):
    from . import radio, sector_laps

    print(f"Checking sector laps and radio in {len(labels)} sessions", flush=True)
    probes = {
        "sector_laps": sector_laps.run(root, labels),
        "radio": radio.run(root, labels),
    }
    validate_deep(labels, probes)
    return probes


def _rows(rows):
    # Preserve duplicates and distinguish JSON false from 0.
    return Counter(json.dumps(row, sort_keys=True, allow_nan=False) for row in rows)


def evidence_digest(label, checks):
    """Bind the reviewed measurements to coverage and exact source evidence.

    Exclude product findings. A previously observed bug can never be an exemption.
    """
    sector = checks["sector_laps"]
    row = sector["per_session"][label]
    evidence = {
        "splits": {
            k: row[k]
            for k in (
                "checked_splits",
                "unproven",
                "sensor_checks",
                "checkpoint_checks",
            )
        },
        "unproven_sha256": sector["unproven_sha256"][label],
        "sector_evidence": [
            item
            for item in checks["tyres"].get("sector_evidence", [])
            if item["session"] == label
        ],
        "captures": checks["radio"]["per_session"][label]["captures"],
    }
    return hashlib.sha256(
        json.dumps(evidence, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def assess(
    hashes, missing, checks, review, *, full=False, changes=False, incomplete=False
):
    """Limit exceptions to the exact reviewed source bytes and observations."""
    errors, pending, known = Counter(), Counter(), Counter()
    if incomplete or not hashes or set(missing) - hashes.keys():
        errors["incomplete measurement"] += 1
    if full:
        errors["missing reviewed sessions"] += len(review.keys() - hashes.keys())
        pending["unreviewed sessions"] += len(hashes.keys() - review.keys())
    if changes:
        pending["changed or incomparable evidence"] += 1

    expected_sectors, actual_sectors = [], []
    expected_gaps = []
    replay = checks.get("replay", {})
    for label, digest in hashes.items():
        reviewed = review.get(label, {})
        if reviewed and reviewed["sha256"] != digest:
            pending["changed recording"] += 1
            reviewed = {}
        unproven = (
            checks["sector_laps"]
            .get("per_session", {})
            .get(label, {})
            .get("unproven", 0)
        )
        if (
            "evidence_sha256" in reviewed
            and evidence_digest(label, checks) != reviewed["evidence_sha256"]
        ):
            pending["changed coverage or sector evidence"] += 1
            reviewed = {}
        if unproven:
            if "evidence_sha256" in reviewed:
                known["splits without a reliable lap"] += unproven
            else:
                pending["unverified split coverage"] += 1
        expected_sectors.extend(
            dict(row, session=label) for row in reviewed.get("sectors", [])
        )
        absent = set(missing.get(label, ()))
        if absent - {"TeamRadio"}:
            errors["missing required stream"] += 1
        if ("TeamRadio" in absent) != reviewed.get("missing_radio", False):
            pending["changed radio availability"] += 1
        elif "TeamRadio" in absent:
            known["missing radio sessions"] += 1
        radio = checks["radio"]["per_session"][label]
        if "missing_streams" in radio and radio["missing_streams"] != int(
            "TeamRadio" in absent
        ):
            errors["radio inventory mismatch"] += 1
        if "captures" in radio and (
            any(radio[key] != radio["captures"] for key in ("normalized", "matched"))
            or any(
                radio[key] != radio["visible_expected"]
                for key in ("sensor_matches", "card_matches", "media_source_checks")
            )
        ):
            errors["radio delivery incomplete in session"] += 1
        if "TeamRadio" not in absent:
            if radio.get("empty_sessions"):
                pending["empty radio recording"] += 1
            continue
        if any(
            radio.get(key)
            for key in ("captures", "normalized", "sensor_matches", "card_matches")
        ):
            errors["radio without source"] += 1
        modes = replay.get("sessions", {}).get(label)
        if modes is None:
            continue
        for second in modes["continuous"]:
            expected_gaps.append(
                {
                    "session": label,
                    "dataset": "team_radio",
                    "seconds": second,
                    "reason": "Missing TeamRadio",
                }
            )
            for mode in ("continuous", "connected", "late"):
                if modes[mode][second]["team_radio"] != _EMPTY:
                    errors["nonempty radio during source gap"] += 1
    if _rows(replay.get("source_gaps", [])) != _rows(expected_gaps):
        pending["changed replay gaps"] += 1

    for group, data in checks.items():
        for row in data["findings"]:
            code = row["code"]
            if group == "tyres" and code in _LIMITS:
                actual_sectors.append(row)
            elif group == "timing" and code == "timing_gap":
                if (
                    row.get("attempt") != 0
                    or {k: v for k, v in row.items() if k not in ("attempt", "code")}
                    not in expected_gaps
                ):
                    pending["unreviewed timing gap"] += 1
            elif (
                group in ("sector_laps", "radio", "restart")
                or (
                    group == "timing"
                    and code
                    in (
                        "timing_unstable",
                        "timing_source_mismatch",
                        "missing_timing_session",
                    )
                )
                or (
                    group == "replay"
                    and code.startswith(
                        (
                            "source_mismatch.",
                            "event_mismatch.",
                            "event_availability.",
                            "driver_list_timer_after_unload",
                        )
                    )
                )
            ):
                errors[
                    code if group in ("radio", "sector_laps") else f"{group}.{code}"
                ] += 1
            else:
                pending[f"{group}.{code}"] += 1
    if _rows(actual_sectors) != _rows(expected_sectors):
        pending["changed sector observations"] += 1
    else:
        known["sector observations"] += len(expected_sectors)
    errors, pending, known = +errors, +pending, +known
    status = (
        "fail"
        if errors
        else "review"
        if pending
        else "pass_with_known_limits"
        if known
        else "pass"
    )
    return {
        "status": status,
        "failures": dict(errors),
        "review": dict(pending),
        "known": dict(known),
    }
