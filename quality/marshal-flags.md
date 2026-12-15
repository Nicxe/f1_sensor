# Marshal flags for the track map and automations

[Map request #996](https://github.com/Nicxe/f1_sensor/issues/996) and
[WLED investigation #1066](https://github.com/Nicxe/f1_sensor/issues/1066)
share one interpretation of Race Control. The replay pilot offers an optional
map layer and a disabled-by-default HA sensor. Live timing is outside the pilot.
The integration sends no commands to WLED.

## Replay pilot

Select **Show marshal flags (replay pilot)** under **Module options**
in the modular track map. The option is off by default. A single yellow
line represents yellow, two amber lines represent double yellow. Read
sector numbers and flag types below the map. A clear state removes the
highlights. Missing evidence is reported separately. These are approximate
marshal sectors, distinct from the three timing sectors.

The map covers the 2025 Bahrain GP at Sakhir and the 2026 Melbourne,
Montréal, Spielberg, Silverstone, Spa-Francorchamps, Monza, Baku, Singapore,
Austin, Mexico City, São Paulo, Las Vegas and Lusail weekends. The sensor
also covers Jeddah in 2025 and Shanghai, Suzuka, Miami, Monaco, the
Hungaroring, Madrid and Yas Marina in 2026. The season, meeting, circuit,
session and GP directory in `SessionInfo.Path` must match. Use the exact
directory from the feed, including the trailing slash. The directory can
use the race date even for Friday practice, and the local archive folder
can have a different name. A conflict hides the overlay and leaves the
sensor unknown with no sector binding. No 2027 sessions are enabled.

An enabled sensor or a visible map requesting `marshal_flags: true` on
the shared v2 subscription triggers preparation. Resync uses the same
option. The first consumer starts one executor read for the loaded index.
Consumers joining during playback or pause get the current playhead after
validation. Releasing the last consumer detaches the playhead listener.
A finished read stays with that index until it is discarded. Plain maps
and opted-in maps have independent sequence numbers so a flag change
cannot cause gaps or unnecessary updates on ordinary subscriptions.

Before reading the file, check the session identity, the five input counts
and the reviewed Race Control count. After the start, every session
and track status change must match the time, order and value in
`SessionData.StatusSeries`. This catches a missing finish or clear even
when the loss predates indexing. The start snapshot itself can include
the previous day's history, as in Mexico City. A discrepancy disables
flags for that replay. Only the flag changes are retained.
A seek looks up the last change at or before the playhead. A pause holds
the flags until resume or an explicit seek. Playback does not require
extra network calls. A cached recording missing a required stream or its
parse counts cannot prove continuity. The existing map throttle can
combine changes within 500 ms, so the map is unsuitable as an event feed
for automations. The sensor reads the same snapshot before this throttle.

Enable `sensor.f1_marshal_flags` before loading a replay. Home Assistant can
reload the entry when enabling it, which stops playback. A new sensor starts
unknown. It never restores a previous session. A change to the set of sectors
updates the entity even if its state remains `active`. The string keys in
`sectors` are Race Control numbers. Values are `YELLOW` or `DOUBLE YELLOW`.
Check `source` and the complete `season/circuit_key/session_key` binding
before applying a segment map. A stop or seek removes the binding. Keep a
single writer and re-read the latest complete state before issuing commands.
Never use a delayed trigger payload as a queue of effects.

The v2 field `marshal_flags` is separate from the static annotations.
Its session key and generation must match the annotation binding. For the
2025 Bahrain GP and the 2026 Las Vegas GP there is no annotation catalog.
For these two weekends the report carries
the circuit, season and geometry fingerprint and must match the session's
`marshal_generation`. The GP path and meeting exclude testing. Each active row
contains the sector number, source flag and two distances in ten-thousandths
of the **displayed** closed path. Sector N runs from panel N to the next
panel, wrapping from the final panel to 1. The path seam is inside sector 9 in Singapore
and sector 6 at Interlagos. The overlay uses the base SVG path and inherits
its orientation. Unsupported seasons, unmatched geometry and unbound
sessions do not produce spans. V1 retains the existing format.

## Panel calibration and limits

On 2026-12-14 we checked the 16 numbered light panels on page 2 of each
FIA event map against the corresponding coordinate data.

| Circuit | FIA reference | Coordinate input |
| --- | --- | --- |
| Marina Bay | [2026 document 7](https://www.fia.com/system/files/decision-document/2026_singapore_grand_prix_-_competition_notes_-_circuit_map_pit_lane_drawing_and_emergency_exits_map.pdf#page=2) | [Circuit 61](https://api.multiviewer.app/api/v1/circuits/61/2026) |
| Interlagos | [2026 document 7](https://www.fia.com/system/files/decision-document/2026_sao_paulo_grand_prix_-_competition_notes_-_circuit_map_pit_lane_drawing_emergency_exits_map_and_red_zone.pdf#page=2) | [Circuit 14](https://api.multiviewer.app/api/v1/circuits/14/2026) |

Both coordinate responses identify the underlying layout as 2023.
The `marshalLights` points agree with the FIA panel order. At Interlagos,
the separate `marshalSectors` points fall approximately 25–56% of the way
along each panel span. Using them as starts would put several boundaries
on the opposite side of a corner. The panel-to-panel convention is a
visual approximation. Neither the exact limits nor their validity in
another season can be inferred from these checks.

On 2026-12-15 the project owner approved distribution of map data and
flag signals for #996 and #1066, including the pilot and derived panel
distances. This is the project decision recorded as `rights_status=cleared`
under the [map contract](track-map-annotations-contract.md). Technical
validation of each layout and the live recovery check remain separate.

Reproduce the projection with `node quality/marshal-panels.mjs DIRECTORY`
using saved coordinate responses named `61-2026.json` and `14-2026.json`.
Compare the two fingerprints and distances with `marshal_map.py`.
Only the derived distances are used by the local pilot. No artwork or
complete coordinate response is bundled. Recheck after a geometry or
curve change.

On both 2026 sample laps the cars passed panels 1–16 in order. Relative to the
static centreline, Leclerc's lap 41 in Singapore had 356 on-track fixes,
with a median deviation of about 0.6 m and a maximum of 4.4 m. Antonelli's
lap 55 in São Paulo had 267 fixes, with a median of 3.5 m and a maximum
of 41 m near turns 2–3. These are vehicle-to-line distances on two laps.
They do not measure error in the reported flag locations.

## Additional replay layouts

The [calibration records](marshal-panel-candidates.json) record the historical
event, source year, FIA reference, geometry fingerprint and projected starts.
The component uses the reviewed values in `marshal_map.py`. The 2027 season
requires fresh layout and session evidence. Use the actual circuit key.
In particular, the 2026 Bahrain GP recording is Sepang (12).

| Circuit | Reference GP | Coordinate year | Panels | Sector crossing path origin | Largest marker-to-path distance |
| --- | --- | --- | ---: | ---: | ---: |
| Sakhir (63) | 2025 | 2022 | 18 | 18 | 15.6 m |
| Melbourne (10) | 2026 | 2022 | 20 | 8 | 1.6 m |
| Silverstone (2) | 2026 | 2022 | 17 | 16 | 1.6 m |
| Mexico City (65) | 2026 | 2021 | 16 | 1 | 2.1 m |
| Monza (39) | 2026 | 2021 | 17 | 3 | 14.9 m |
| Montréal (23) | 2026 | 2022 | 15 | 1 | 11.0 m |
| Spielberg (19) | 2026 | 2022 | 16 | 8 | 15.8 m |
| Baku (144) | 2026 | 2022 | 21 | 1 | 11.4 m |
| Spa-Francorchamps (7) | 2026 | 2021 | 21 | 21 | 17.9 m |
| Austin (9) | 2026 | 2021 | 20 | 1 | 14.2 m |
| Las Vegas (152) | 2026 | 2023 | 21 | 3 | 2.4 m |
| Lusail (150) | 2026 | 2023 | 20 | 19 | 3.5 m |

The numbered light panels follow the circuit order in the historical FIA
diagrams. Silverstone has 17 light panels and only 16 separate sector markers.
Inspect adjacent branches at Sakhir panel 9, Silverstone panels 5 and 12 and
Mexico City panel 9. Small projection distances measure how close a marker
is to the displayed path. They do not establish which end of the interval
corresponds to a Race Control number.

At Baku, cars pass close to panels 9 and 20 in both directions. Check the
direction of travel between turns 6 and 7 for panel 9 and between turns 19
and 20 for panel 20. Proximity alone can select the opposite straight.
At Spielberg the car positions and lap timing cross the control line about
three seconds apart in the sample. Use the fixed panel locations for the
overlay. Avoid inferring a car's flag status from the replay position.

Shanghai has 20 panels in both sources. The [2019 coordinates](https://api.multiviewer.app/api/v1/circuits/49/2026)
place panel 17 before the speed trap on the back straight. The
[2026 FIA map](https://www.fia.com/system/files/decision-document/2026_chinese_grand_prix_-_competition_notes_-_circuit_map_pit_lane_drawing_emergency_exits_map_battery_containment_area_and_red_zone.pdf#page=2)
places it after the trap. Keep this meeting sensor-only until its position
is established.

The FIA maps show 22 panels at [Jeddah in 2025](https://www.fia.com/system/files/decision-document/2025_saudi_arabian_grand_prix_-_event_notes_-_circuit_map_pit_lane_and_quarantine_zone.pdf#page=2)
and 21 at [Miami in 2026](https://www.fia.com/system/files/decision-document/2026_miami_grand_prix_-_competition_notes_-_circuit_map_pit_lane_drawing_emergency_exits_map_and_red_zone.pdf#page=2).
The coordinate responses for [Jeddah](https://api.multiviewer.app/api/v1/circuits/149/2025)
and [Miami](https://api.multiviewer.app/api/v1/circuits/151/2026) contain 21
and 19 numbered lights respectively. Keep the Race Control sector numbers
for automations and omit highlights for both meetings.

The [2026 Suzuka diagram](https://www.fia.com/system/files/decision-document/2026_japanese_grand_prix_-_competition_notes_-_circuit_map_pit_lane_drawing_emergency_exits_map_battery_containment_area_and_red_zone.pdf#page=2)
shows 29 panels. The [available coordinates](https://api.multiviewer.app/api/v1/circuits/46/2026)
contain 22. Even an ordered lap through those points misses panels near
the crossover. At the [Hungaroring](https://www.fia.com/system/files/decision-document/2026_hungarian_grand_prix_-_competition_notes_-_circuit_map_pit_lane_drawing_emergency_exits_map_and_red_zone.pdf#page=2)
the [19 coordinates](https://api.multiviewer.app/api/v1/circuits/4/2026) omit
panel 16 between the second timing line and turn 12. The remaining panel
numbers shift by one. Both meetings support the full Race Control numbering
in the sensor without drawing an overlay.

The [Las Vegas map](https://www.fia.com/system/files/decision-document/2026_las_vegas_grand_prix_-_competition_notes_-_circuit_map_pit_lane_drawing_emergency_exits_map_and_red_zone.pdf#page=2)
and the [panel coordinates](https://api.multiviewer.app/api/v1/circuits/152/2026)
agree on the sequence of all 21 numbers. The review covers light panels only.
Keep the corner labels independent of this review.

At [Lusail](https://www.fia.com/system/files/decision-document/2026_qatar_grand_prix_-_competition_notes_-_circuit_map_pit_lane_drawing_emergency_exits_map_and_red_zone.pdf#page=2)
two labels read 08 near the first timing line before turn 6. Treat both as
one number. All 20 labels align more closely with the
[light panels](https://api.multiviewer.app/api/v1/circuits/150/2026) than with
the separate marshal sector coordinates. For number 8 those two positions
are about 186 m apart along the circuit. The recorded weekend had no
sector 8 bulletin. Its display was checked with a simulated flag.

The [Yas Marina diagram](https://www.fia.com/system/files/decision-document/2026_abu_dhabi_grand_prix_-_competition_notes_-_circuit_map_pit_lane_drawing_emergency_exits_map_and_red_zone.pdf#page=2)
shows 30 track numbers and three separate pit exit labels, PX01 to PX03.
The [2021 coordinates](https://api.multiviewer.app/api/v1/circuits/70/2026)
only cover 20 numbers. Practice 3 included simultaneous flags in sectors
29, 30 and 1. Keep all 30 track numbers in the sensor and omit the overlay.

To check the candidates from the repository root, set `DIRECTORY` to the
private directory containing the responses named `KEY-SEASON.json`,
using the reference GP season. The following command reads the current
static geometry and recomputes the layout fingerprints and displayed starts.

```sh
.venv-ci/bin/python -B - <<'PY' | node quality/marshal-panels.mjs "$DIRECTORY" --check-candidates
import json
from custom_components.f1_sensor.track_map_annotation_contract import geometry_fingerprint
from custom_components.f1_sensor.track_map_static_geometry import STATIC_TRACK_GEOMETRIES

print(json.dumps({
    key: dict(track, geometry_fingerprint=geometry_fingerprint(track))
    for key, track in STATIC_TRACK_GEOMETRIES.items()
}))
PY
```

## Consumer contract

Use one `MarshalFlags` instance per config entry, session and source generation.
Compare the immutable `snapshot` values at the consumer's presentation time.
Each snapshot has a session key, status and sorted pairs of integer marshal
sector number and source flag (`YELLOW` or `DOUBLE YELLOW`).

| Status | Map | Automation |
| --- | --- | --- |
| active | Highlight only sectors with verified layout and season boundaries. | Apply each reported sector to its configured segment. Preserve simultaneous flags. |
| clear | Remove local highlights. | Clear the local flag effect. |
| unknown | Withdraw highlights and indicate missing evidence. | Use the configured unavailable behaviour. Never infer a green track or retain an old flag. |

A local `CLEAR` affects one sector. An explicit `TRACK CLEAR` or a new
`TrackStatus=1` clears the set. A delayed Race Control track clear removes
only flags at or before its source time and index. An out-of-order red
withdraws the observation until history can be rebuilt.
A green pit exit can coincide with a double yellow. Global yellow, safety car
and virtual safety car alone cannot establish local sector numbers. Red,
non-running phases and empty results without positive clear evidence are
unknown. `Finished` can end a qualifying part. Only `Finalised` and `Ends`
retire the session.

## Source and recovery

- Match dated starts in `SessionData.StatusSeries` to `SessionStatus` starts
  in order. Supply the actual first start on the local session date as
  `not_before` and its source offset as `start_position_ms`. Race Control has
  whole-second precision. This keeps Miami's early start and excludes the
  previous day in Mexico. Missing or ambiguous alignment means unknown.
- Call `observe` in source order using a common millisecond timeline.
  Use the complete Race Control stream before notification filtering,
  including unrelated bulletins. A missing numeric index can hide a clear.
  The replay reader validates the prefix from index zero, including rows
  before the first start. Ignore identical repeats and reject conflicting
  repetitions, malformed scopes and missing indices. Replay also rejects
  timestamps beyond the recording end plus one minute of clock tolerance.
  Arrays represent complete indexed prefixes. Preserve order within a
  second. Retain the normal delay and spoiler boundaries before publication.
- Call `invalidate()` on lost continuity, stale transport, stop or seek.
  Call `rebuild(frames)` with a verified chronological prefix through the
  target, including the original start. Publish only after reconstruction.
  Discard an old instance on session or source change. A latest message,
  truncated event log or unordered checkpoint cannot establish that prefix.

The model has no network access, persistence, wall clock or listeners.
The caller owns freshness, completeness and generation checks. Live recovery
still requires evidence that a continuous prefix can be obtained. Keep
unknown when it cannot. Check this before enabling WLED output.

## Reviewing a historical recording

`marshal_replay_checksums.py` binds each season, meeting and session to
the expected number of Race Control rows and a SHA-256 digest. The digest
covers replay milliseconds and each ordered bulletin's index, UTC time,
category, scope, sector and flag. Message wording and JSON whitespace
are excluded. A changed count or digest withdraws the flags for that
recording, including when a shorter download produced a consistent index.
Other replay features continue to work.

When adding a recording, compare the separate Race Control source with
the merged replay rows. Review the start and end, indices, sector numbers,
changes and clears before pinning the count and digest. Use the ordered
field projection in `_race_control_digest` and compare against an independent
read of the source. Never generate the trusted reference from a user's
cache at runtime. A provider correction requires a new review. A matching
digest establishes agreement with the reviewed recording. It cannot
establish completeness of the original broadcast.

## Offline verification

Run the following from the repository root with the local archive root set.

```sh
.venv-ci/bin/python -B -m unittest ci_tests.test_marshal_flags_audit
.venv-ci/bin/python -B -m scripts.season_quality.marshal_flags \
  "$F1_ARCHIVE_ROOT/2025/GrandPrix" \
  "$F1_ARCHIVE_ROOT/2026/import_requests/Streams"
```

This checks the flag model against ordered recorded events. Run the
integration tests separately for replay identity, checksums, transport,
WebSocket subscriptions and sensor lifecycle. Live reconnection still
needs an uninterrupted reference alongside a reconnect through a flag
change and a clear at the same presentation delay.
