"""Approximate replay-only panel spans for the track map pilot."""

from __future__ import annotations

from typing import Any

from .marshal_flags import MarshalSnapshot
from .marshal_replay import marshal_event

# These reviewed GPs have no general annotation layer to bind to.
DIRECT_MARSHAL_MAPS = frozenset({("63", 2025), ("152", 2026)})

# In ten-thousandths of the displayed, closed SVG path, ordered by FIA panel
# number. Its first vertex is not the start line. See quality/marshal-panels.mjs
# and quality/marshal-flags.md for the calibration and sources.
_PANEL_STARTS = {
    (
        "61",
        "marina_bay_post_2023",
        "sha256:7fcbc8eecbacafcb486b7d899bb360f9d61d5eb3bc139a0fcafea9e3688a513d",
    ): (
        4739,
        5336,
        5940,
        6531,
        7143,
        8100,
        8653,
        9032,
        9839,
        246,
        700,
        1247,
        1617,
        2400,
        3287,
        4091,
    ),
    (
        "14",
        "interlagos_2026_baseline",
        "sha256:1de54000ff58e22c7247bbd3051a71a0f015d5e6f2d3a9c25ab1531594fe73d2",
    ): (
        6270,
        6716,
        7390,
        8084,
        9049,
        9832,
        770,
        1122,
        1581,
        1865,
        2386,
        3013,
        3615,
        4402,
        4723,
        5484,
    ),
    (
        "63",
        None,
        "sha256:6e74d4c591a2fc06660b9d578f8bb75f473cd0af36ff8714dac36ccbfa3eeabd",
    ): (
        184,
        1328,
        2027,
        2780,
        3414,
        3709,
        4004,
        4290,
        4655,
        5033,
        5288,
        6447,
        6902,
        7132,
        7688,
        8170,
        9063,
        9628,
    ),
    (
        "10",
        "albert_park_2026",
        "sha256:66c423247155e8a3301701cdfd4cc8f1b9abb43c5de8c11abfd70d06068b7ece",
    ): (
        6932,
        7378,
        7917,
        8283,
        8820,
        9175,
        9572,
        9917,
        225,
        841,
        1448,
        2037,
        2459,
        2997,
        3323,
        4046,
        4474,
        5044,
        5609,
        5898,
    ),
    (
        "2",
        "silverstone_2026",
        "sha256:12fd0cc2db904d2d4cbe62a324107ff79e5cdfef4e1c60ba5b694accb0aa5935",
    ): (
        544,
        952,
        1906,
        2265,
        2581,
        3144,
        3613,
        4248,
        4812,
        5545,
        6507,
        7160,
        7551,
        7955,
        8616,
        9628,
        164,
    ),
    (
        "65",
        "rodriguez_2026_baseline",
        "sha256:97a7bf15ec00f6a4a61c50d04ce056db80f4ff3d08989da73d74ed832e9fd43e",
    ): (
        9503,
        773,
        1886,
        2649,
        3368,
        3931,
        4638,
        5046,
        5385,
        5877,
        6313,
        7003,
        7797,
        8272,
        8719,
        9111,
    ),
    (
        "39",
        "monza_2026",
        "sha256:d89602916e3d71384223e8f5626efcc46f3fc13c9e9a7f0df60daa7eff6b8ff0",
    ): (
        8288,
        9093,
        9633,
        112,
        575,
        983,
        1659,
        2362,
        3091,
        3601,
        4149,
        4348,
        4805,
        5899,
        6862,
        7413,
        7726,
    ),
    (
        "23",
        "montreal_2026",
        "sha256:5dce429fe44d7b55024043a65b16fbc060b8b7f8012c47e003a53eaadd3cf631",
    ): (
        9530,
        390,
        862,
        1335,
        1833,
        2161,
        2656,
        3344,
        3908,
        4397,
        5316,
        6052,
        6863,
        8096,
        8704,
    ),
    (
        "19",
        "spielberg_2026",
        "sha256:7307402ab80ed1bce269b1f01310150446e34f2069cf885bdee9eebf86fbca3c",
    ): (
        5558,
        6427,
        6905,
        7507,
        8249,
        8622,
        9121,
        9890,
        525,
        1110,
        1606,
        2463,
        3183,
        3719,
        4177,
        4807,
    ),
    (
        "144",
        "baku_2026",
        "sha256:10d5818c4f422f6dfc793ed69bbc33c65eb739920d6d071070373629cadd45e5",
    ): (
        9775,
        89,
        663,
        1239,
        2020,
        2511,
        2991,
        3279,
        3750,
        4185,
        4373,
        4657,
        5061,
        5433,
        5793,
        6044,
        6602,
        6770,
        7316,
        7952,
        8809,
    ),
    (
        "7",
        "spa_2026",
        "sha256:cd6116e4b748d6bf56db894b03e708e126fd8d4254fc2bf14c4a58176fe8b23e",
    ): (
        200,
        582,
        1134,
        1558,
        1940,
        2502,
        3468,
        3983,
        4332,
        4707,
        5389,
        5898,
        6449,
        6969,
        7145,
        7526,
        8094,
        8494,
        9134,
        9573,
        9971,
    ),
    (
        "9",
        "americas_2026_baseline",
        "sha256:3a2cb242b5768e52e2913dbb82902279abb6c58f33c4d0afa1a25b639d9d3d9c",
    ): (
        9935,
        535,
        915,
        1272,
        1940,
        2622,
        2881,
        3329,
        3700,
        4410,
        4936,
        5311,
        5818,
        6645,
        7106,
        7545,
        8102,
        8357,
        9035,
        9581,
    ),
    (
        "152",
        None,
        "sha256:8e3a17dc7b7534c35a2290058522d1f87d63529487a22cede8b1261b516cda73",
    ): (
        8869,
        9228,
        9606,
        76,
        699,
        1092,
        1654,
        1888,
        2062,
        2336,
        2852,
        3180,
        3517,
        3901,
        4506,
        5139,
        5922,
        7022,
        7474,
        7957,
        8432,
    ),
    (
        "150",
        "losail_2026_baseline",
        "sha256:73f502dc3efb7683dadfd6723b6f574363eabf065a37f020a33bc0f900403ee3",
    ): (
        347,
        905,
        1469,
        2254,
        2677,
        3361,
        3829,
        4121,
        4935,
        5444,
        5849,
        6042,
        6629,
        7212,
        7679,
        8160,
        8504,
        9045,
        9401,
        177,
    ),
}


def map_marshal_flags(
    snapshot: dict[str, Any],
    flags: MarshalSnapshot | None,
    *,
    generation: int,
    replay_year: int | None,
) -> dict[str, Any] | None:
    """Bind the shared flag state to a reviewed, currently displayed v2 map."""
    session = snapshot.get("session")
    track = snapshot.get("track")
    if (
        flags is None
        or replay_year is None
        or snapshot["source"] != "replay"
        or snapshot["replay_state"] not in ("playing", "paused")
        or snapshot["stale"]
        or not session
        or not track
        or track["source"] != "static_circuit_geometry"
        or not flags.session_key
        or session["session_key"] != flags.session_key
        or session["circuit_key"] != track["circuit_key"]
    ):
        return None
    circuit = session["circuit_key"]
    event = marshal_event(
        circuit,
        session.get("meeting_key"),
        session.get("path"),
        session.get("start_date"),
    )
    if event is None or replay_year != event.season:
        return None
    fingerprint = track["geometry_fingerprint"]
    annotations = snapshot["annotations"]
    identity = {}
    if (circuit, replay_year) in DIRECT_MARSHAL_MAPS:
        # Carry the GP identity so the client can validate it independently.
        if annotations is not None:
            return None
        layout = None
        identity = {
            "season": replay_year,
            "circuit_key": circuit,
            "geometry_fingerprint": fingerprint,
        }
    else:
        if annotations is None or replay_year != 2026:
            return None
        binding = annotations["binding"]
        if (
            binding["source"] != "replay"
            or binding["season"] != replay_year
            or binding["session_key"] != flags.session_key
            or binding["session_generation"] != generation
            or binding["circuit_key"] != circuit
            or binding["geometry_fingerprint"] != fingerprint
        ):
            return None
        layout = binding["layout_key"]
    panels = _PANEL_STARTS.get((circuit, layout, fingerprint))
    if (
        not panels
        or len(panels) != event.sectors
        or any(not 1 <= n <= len(panels) for n, _ in flags.flags)
    ):
        return None
    return {
        **identity,
        "session_generation": generation,
        "session_key": flags.session_key,
        "status": flags.status,
        "sectors": [
            [n, flag, panels[n - 1], panels[n % len(panels)]] for n, flag in flags.flags
        ],
    }
