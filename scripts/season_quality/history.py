"""Compare to a specifically reviewed run, independently of release changes."""

import hashlib
import json

from scripts.season_comparison import compare, finding_changes

_SHARED = (
    "year",
    "sessions",
    "coverage",
    "recordings_sha256",
    "runner_sha256",
    "test_profile_sha256",
    "event_plan",
    "track_limits",
    "python",
    "platform",
)


def evidence(folder):
    """Bind the new summary to its exact trace files, even for the same SHA."""
    result = {}
    for name in ("inputs", "baseline", "candidate", "comparison", "probes"):
        with (folder / f"{name}.json").open("rb") as stream:
            result[name] = hashlib.file_digest(stream, "sha256").hexdigest()
    return result


def load_previous(folder):
    """A selected directory is the user's reference, never infer approval by age."""

    def read(name):
        return json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))

    if (folder / "incomplete.json").exists() or (
        (folder / "run.json").is_file() and read("run").get("result") == "incomplete"
    ):
        raise ValueError("Previous run was incomplete")
    meta = read("inputs")
    if not meta.get("recordings_sha256") or not meta.get("runner_sha256"):
        raise ValueError("Previous run lacks recording or runner fingerprints")
    baseline, candidate = read("baseline"), read("candidate")
    # Also validate legacy reports without restart and timing probes. Check the
    # actual scans, not just totals or the presence of a Markdown summary.
    saved = read("comparison")
    if saved["inputs"] != meta or saved != compare(meta, baseline, candidate):
        raise ValueError("Previous reports are inconsistent")
    probes = None
    if "quality" in meta:
        summary = read("quality")
        if (
            summary["evidence_sha256"] != evidence(folder)
            or summary["revision"] != candidate["revision"]
        ):
            raise ValueError("Previous quality report and evidence differ")
        probes = read("probes")
    return {
        "meta": meta,
        "candidate": candidate,
        "baseline": baseline,
        "probes": probes,
    }


def _different(left, right):
    # JSON values distinguish false from zero. Key order has no meaning.
    return json.dumps(left, sort_keys=True, allow_nan=False) != json.dumps(
        right, sort_keys=True, allow_nan=False
    )


def _readings(before, after):
    """Preserve first and repeated observations, even when both were unavailable."""
    for session, modes in before["sessions"].items():
        for mode, times in modes.items():
            for seconds, products in times.items():
                current = after["sessions"][session][mode][seconds]
                for key in sorted(products.keys() | current.keys()):
                    old, new = products.get(key), current.get(key)
                    if _different(old, new):
                        yield {
                            "session": session,
                            "mode": mode,
                            "seconds": seconds,
                            "dataset": key,
                            "previous": old,
                            "current": new,
                        }
    for session, modes in before.get("boundaries", {}).items():
        for mode, rows in modes.items():
            current = after["boundaries"][session][mode]
            for index, (old, new) in enumerate(zip(rows, current, strict=True)):
                if _different(old, new):
                    yield {
                        "session": session,
                        "mode": mode,
                        "sample": index,
                        "dataset": old["product"],
                        "previous": old,
                        "current": new,
                    }


def history(previous, meta, candidate, probes):
    if previous is None:
        return {"status": "not supplied"}
    old_meta = previous["meta"]
    old = previous["candidate"]
    differences = [k for k in _SHARED if old_meta.get(k) != meta.get(k)]
    if old["ha_version"] != candidate["ha_version"]:
        differences.append("ha_version")
    before, after = old["checks"].copy(), candidate["checks"].copy()
    for key in ("source_counts", "boundary_counts", "source_gaps"):
        if before["replay"].get(key) != after["replay"].get(key):
            differences.append(key)
    if differences:
        return {
            "status": "not comparable",
            "revision": old["revision"],
            "differences": differences,
        }

    if previous["probes"] is None:
        probe_status = "not measured previously"
    elif old_meta["quality"] != meta["quality"]:
        probe_status = "not comparable"
    else:
        probe_status = "compared"
        before.update(previous["probes"])
        after.update(probes)

    # Count a return only if this trigger was observed in the earlier stable
    # scan and had disappeared from its reviewed candidate.
    changes = finding_changes(before, after, earlier=previous["baseline"]["checks"])
    coverage_changes = []
    for group, left in before.items():
        right = after[group]
        for field in ("sector_evidence", "unproven_sha256"):
            if _different(left.get(field), right.get(field)):
                coverage_changes.append({"check": group, "field": field})
        for field in ("counts", "comparable_values"):
            if left.get(field) != right.get(field):
                coverage_changes.append({"check": group, "field": field})
        for session, prior in left.get("per_session", {}).items():
            current = right["per_session"].get(session, {})
            if group == "tyres":
                prior, current = prior["counts"], current.get("counts")
            if group != "timing" and prior != current:
                coverage_changes.append({"check": group, "session": session})
    return {
        "status": "compared",
        "revision": old["revision"],
        "probes": probe_status,
        "findings": changes,
        "coverage_changes": coverage_changes,
        "readings": list(_readings(before["replay"], after["replay"])),
    }
