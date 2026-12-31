import {translate} from '@docusaurus/Translate';
// Documentation for the current modular card registry. One record per module type.
export const cardsCatalog = [
  {
    "id": "overview",
    "title": translate({id: "website.d4b1ea5708dd5329", message: "Overview"}),
    "category": translate({id: "website.21cc305095786cd3", message: "Planning"}),
    "description": translate({id: "website.a551492c35db6b69", message: "Show the meeting, circuit and countdown, with optional session status, lap progress and session rain risk."}),
    "href": "/cards/weekend#overview-module",
    "availability": [
      translate({id: "website.546decd75199c1f4", message: "Schedule and session context"})
    ],
    "keywords": "meeting countdown circuit lap flags session rain risk",
    "sources": [
      "next_race",
      "current_season",
      "current_session",
      "session_status",
      "replay_status",
      "replay_player",
      "race_lap_count",
      "track_status",
      "session_time_elapsed",
      "session_time_remaining",
      "race_time_to_three_hour_limit",
      "session_rain_risk"
    ]
  },
  {
    "id": "calendar",
    "title": translate({id: "website.f4830a1dae298044", message: "Schedule"}),
    "category": translate({id: "website.21cc305095786cd3", message: "Planning"}),
    "description": translate({id: "website.17c81b7e6ac86083", message: "Show weekend or season session times, and choose Home Assistant, circuit or UTC time."}),
    "href": "/cards/weekend#calendar-module",
    "availability": [
      translate({id: "website.34e9dde3134ccb8c", message: "Published schedule"})
    ],
    "keywords": "calendar schedule timezone weekend season sessions timetable start times",
    "sources": [
      "next_race",
      "current_season"
    ]
  },
  {
    "id": "weather",
    "title": translate({id: "website.a0bba63812466406", message: "Weather"}),
    "category": translate({id: "website.21cc305095786cd3", message: "Planning"}),
    "description": translate({id: "website.5e4baa9ea20153e2", message: "Compare current conditions, race-start forecasts, track measurements and the session's published rain risk."}),
    "href": "/cards/weekend#weather-module",
    "availability": [
      translate({id: "website.9089a2b4487597cc", message: "Forecasts and session measurements differ"})
    ],
    "keywords": "weather forecast temperature rain wind track session rain risk race control",
    "sources": [
      "weather",
      "track_weather",
      "session_rain_risk"
    ]
  },
  {
    "id": "radar",
    "title": translate({id: "website.bfc88c901d26cb35", message: "Precipitation radar (beta)"}),
    "category": translate({id: "website.21cc305095786cd3", message: "Planning"}),
    "description": translate({id: "website.3699b2794ae3d0c3", message: "Play recent precipitation maps and near-term forecasts around a circuit, using LibreWXR radar, satellite estimates and weather models."}),
    "href": "/cards/weekend#radar-module",
    "availability": [
      translate({id: "website.1a351fa0fec69cd5", message: "Current weather; ground radar coverage varies"})
    ],
    "keywords": "radar precipitation rain satellite weather map animation librewxr beta showers",
    "sources": [
      "current_season",
      "next_race",
      "replay_status",
      "live_delay_number"
    ]
  },
  {
    "id": "timing",
    "title": translate({id: "website.fc4e84255a41a3a2", message: "Timing"}),
    "category": translate({id: "website.6959b4159575d8dd", message: "Session"}),
    "description": translate({id: "website.8e963b3f2a610405", message: "Compare positions, laps and sectors, then open driver details or follow push laps."}),
    "href": "/cards/timing",
    "availability": [
      translate({id: "website.e7924729faca8c6d", message: "Session timing"})
    ],
    "keywords": "positions laps qualifying practice push sectors gaps leaderboard lap times live standings",
    "sources": [
      "driver_positions",
      "driver_list",
      "current_tyres",
      "current_session",
      "session_status",
      "starting_grid",
      "investigations"
    ]
  },
  {
    "id": "minisectors",
    "title": translate({id: "website.18c4ad5951df1257", message: "Minisectors"}),
    "category": translate({id: "website.6959b4159575d8dd", message: "Session"}),
    "description": translate({id: "website.fe5bddf4ecbfd8f6", message: "Follow provider status blocks within S1, S2 and S3; these are not individual minisector times."}),
    "href": "/cards/minisectors",
    "availability": [
      translate({id: "website.e5478ece1cbb5d15", message: "Provider status, not segment times"})
    ],
    "keywords": "minisectors mini sectors segments colors purple green",
    "sources": [
      "driver_positions",
      "driver_list",
      "current_session",
      "session_status"
    ]
  },
  {
    "id": "race_control",
    "title": translate({id: "website.97363a92e63cb551", message: "Race Control"}),
    "category": translate({id: "website.6959b4159575d8dd", message: "Session"}),
    "description": translate({id: "website.e102e09d74379699", message: "Read official messages and filter by text, category or driver focus."}),
    "href": "/cards/session#race-control-module",
    "availability": [
      translate({id: "website.0f92b5462f7ffb6a", message: "Published Race Control messages"})
    ],
    "keywords": "race control flags yellow safety car stewards red",
    "sources": [
      "race_control",
      "current_session"
    ]
  },
  {
    "id": "team_radio",
    "title": translate({id: "website.db68db4799e12c2d", message: "Team Radio (experimental)"}),
    "category": translate({id: "website.6959b4159575d8dd", message: "Session"}),
    "description": translate({id: "website.096a88114ec4b33d", message: "Play published radio clips and optionally transcribe the latest clip manually."}),
    "href": "/cards/team-radio",
    "availability": [
      translate({id: "website.2afc08cf26f434fc", message: "Experimental curated clips"})
    ],
    "keywords": "team radio audio transcription speech driver recordings messages",
    "sources": [
      "team_radio",
      "driver_list"
    ]
  },
  {
    "id": "tyres",
    "title": translate({id: "website.a693cdab364e9c19", message: "Tyres"}),
    "category": translate({id: "website.6959b4159575d8dd", message: "Session"}),
    "description": translate({id: "website.362c54840d567418", message: "Choose current tyres per driver or compound statistics, usage and best recorded runs."}),
    "href": "/cards/session#tyres-module",
    "availability": [
      translate({id: "website.f2c6ddf4dc99ba62", message: "Session tyre data"})
    ],
    "keywords": "tyres tires compounds soft medium hard stints",
    "sources": [
      "current_tyres",
      "tyre_statistics",
      "driver_list"
    ]
  },
  {
    "id": "pit_stops",
    "title": translate({id: "website.bbb1da6738a995c0", message: "Pit stops"}),
    "category": translate({id: "website.6959b4159575d8dd", message: "Session"}),
    "description": translate({id: "website.b08aed75f708276c", message: "Follow reported pit visits and available stop times while keeping counts and timed records separate."}),
    "href": "/cards/pit-stops",
    "availability": [
      translate({id: "website.08e49d428cdf0ec3", message: "Counts and detailed times differ"})
    ],
    "keywords": "pit stops pitstops stationary lane loss delta",
    "sources": [
      "pitstops",
      "driver_list",
      "driver_positions",
      "f1tv_token_status"
    ]
  },
  {
    "id": "incidents",
    "title": translate({id: "website.bfe868931580fb3b", message: "Incidents"}),
    "category": translate({id: "website.6959b4159575d8dd", message: "Session"}),
    "description": translate({id: "website.da9b138bb452ecb2", message: "Show steward investigations, penalties or track-limit violations and summaries."}),
    "href": "/cards/session#incidents-module",
    "availability": [
      translate({id: "website.567d2e322d79e4f4", message: "Investigations and track limits"})
    ],
    "keywords": "incidents investigations penalties steward deleted laps track limits",
    "sources": [
      "investigations",
      "track_limits",
      "driver_list"
    ]
  },
  {
    "id": "results",
    "title": translate({id: "website.219c4a6c86a716e9", message: "Results"}),
    "category": translate({id: "website.219c4a6c86a716e9", message: "Results"}),
    "description": translate({id: "website.9325fdc53d5f1008", message: "Choose latest race, race or sprint classifications, or the current weekend starting grid."}),
    "href": "/cards/results#results-module",
    "availability": [
      translate({id: "website.7a02bf1fcda05b69", message: "Classification and grid sources differ"})
    ],
    "keywords": "results classification starting grid sprint race points",
    "sources": [
      "last_race_results",
      "season_results",
      "sprint_results",
      "starting_grid"
    ]
  },
  {
    "id": "teammate_duels",
    "title": translate({id: "website.630ea6d8470812ce", message: "Teammate duels"}),
    "category": translate({id: "website.219c4a6c86a716e9", message: "Results"}),
    "description": translate({id: "website.7fd8eddf2f3446ac", message: "Choose GP statistics, qualifying, sprint races and retirements for each teammate pairing."}),
    "href": "/cards/comparisons#teammate-duels-module",
    "availability": [
      translate({id: "website.0ae4c4038e9f2f7c", message: "Published Grand Prix, qualifying or sprint results"})
    ],
    "keywords": "head to head teammates team driver comparison classified wins season rounds qualifying sprint DNF retirement points",
    "sources": [
      "teammate_duels",
      "teammate_gp_stats",
      "teammate_qualifying",
      "teammate_sprint"
    ]
  },
  {
    "id": "team_statistics",
    "title": translate({id: "website.d8ff2e9ff32f6aaf", message: "Team statistics"}),
    "category": translate({id: "website.219c4a6c86a716e9", message: "Results"}),
    "description": translate({id: "website.1e4bed735f35ba67", message: "Follow one team, compare selected constructors or sort the whole field by points, podiums, retirements and more."}),
    "href": "/cards/comparisons#team-statistics-module",
    "availability": [
      translate({id: "website.b4f9ab8482770571", message: "Published results for the current season"})
    ],
    "keywords": "team statistics constructor comparison season standings points wins podiums DNF reliability sprint qualifying form",
    "sources": [
      "constructor_standings",
      "team_gp_stats",
      "team_sprint_stats",
      "team_qualifying"
    ]
  },
  {
    "id": "standings",
    "title": translate({id: "website.074cf451142b4ec4", message: "Championship"}),
    "category": translate({id: "website.219c4a6c86a716e9", message: "Results"}),
    "description": translate({id: "website.9335ec4e48be1f32", message: "Follow driver or team standings, with prediction fields when the source supplies them."}),
    "href": "/cards/results#standings-module",
    "availability": [
      translate({id: "website.3fcd89142d847707", message: "Prediction coverage is separate"})
    ],
    "keywords": "championship standings drivers constructors teams prediction points table",
    "sources": [
      "driver_standings",
      "constructor_standings",
      "championship_prediction_drivers",
      "championship_prediction_teams"
    ]
  },
  {
    "id": "archive",
    "title": translate({id: "website.b00891eca9ee22c4", message: "Historical archive"}),
    "category": translate({id: "website.219c4a6c86a716e9", message: "Results"}),
    "description": translate({id: "website.cc4bf4f6621970e7", message: "Choose a year and event for published classifications, lap times or lap-position charts."}),
    "href": "/features/historical-results#add-the-archive-module",
    "availability": [
      translate({id: "website.8611de04e962f09f", message: "Archive coverage varies"})
    ],
    "keywords": "historical archive history year results laps qualifying charts",
    "sources": [
      "history"
    ]
  },
  {
    "id": "progression",
    "title": translate({id: "website.423567a3380edb7a", message: "Season progression"}),
    "category": translate({id: "website.219c4a6c86a716e9", message: "Results"}),
    "description": translate({id: "website.d81d3ec24667f4b6", message: "Chart cumulative points, points per round or wins for selected drivers or teams."}),
    "href": "/cards/results#progression-module",
    "availability": [
      translate({id: "website.ee2b8c956538bfa2", message: "Season points and wins"})
    ],
    "keywords": "season progression championship chart points cumulative wins",
    "sources": [
      "driver_points_progression",
      "constructor_points_progression"
    ]
  },
  {
    "id": "lap_chart",
    "title": translate({id: "website.af9409b8fa9a1ceb", message: "Lap history chart"}),
    "category": translate({id: "website.e70d8eb9050021ad", message: "Analysis"}),
    "description": translate({id: "website.ac1a2591eeb4e124", message: "Compare observed lap times or changes between laps for selected drivers and lap ranges."}),
    "href": "/cards/lap-history#lap-chart-module",
    "availability": [
      translate({id: "website.3479ce845999037e", message: "Observed session laps"})
    ],
    "keywords": "lap history chart laps time pace change graph",
    "sources": [
      "driver_positions",
      "driver_list",
      "current_session"
    ]
  },
  {
    "id": "timeline",
    "title": translate({id: "website.388b5b874026eaa3", message: "Session timeline"}),
    "category": translate({id: "website.e70d8eb9050021ad", message: "Analysis"}),
    "description": translate({id: "website.47fd5dd740fa6119", message: "Browse observed session events, filter categories and search their text."}),
    "href": "/features/weekend-analysis#read-the-session-timeline",
    "availability": [
      translate({id: "website.9d021b7b7b213916", message: "Observed events and interpretations"})
    ],
    "keywords": "timeline events race control lap pit weather radio incidents",
    "sources": [
      "analysis"
    ]
  },
  {
    "id": "strategy",
    "title": translate({id: "website.9cdde9e2158a3872", message: "Strategy analysis"}),
    "category": translate({id: "website.e70d8eb9050021ad", message: "Analysis"}),
    "description": translate({id: "website.bc8164a84569e22b", message: "Compare stints, compounds and teammate pace, with clean-sample filters and evidence scores."}),
    "href": "/features/weekend-analysis#understand-strategy-estimates",
    "availability": [
      translate({id: "website.e6b93c68dbd06175", message: "Clean samples and estimates"})
    ],
    "keywords": "strategy tyres tires stints degradation pace compounds crossover pit loss",
    "sources": [
      "analysis"
    ]
  },
  {
    "id": "battles",
    "title": translate({id: "website.b942b5896c1d2df8", message: "Battles and position changes"}),
    "category": translate({id: "website.e70d8eb9050021ad", message: "Analysis"}),
    "description": translate({id: "website.089ccea0d04e6fe9", message: "Review active battles, their history or detected position exchanges and supporting evidence."}),
    "href": "/features/weekend-analysis#understand-battles-and-position-changes",
    "availability": [
      translate({id: "website.da6115abbda1141a", message: "A position change does not prove an overtake"})
    ],
    "keywords": "battles overtake overtakes position exchange gap history",
    "sources": [
      "analysis"
    ]
  },
  {
    "id": "map",
    "title": translate({id: "website.2c365bb4427d8dcf", message: "Track map"}),
    "category": translate({id: "website.e70d8eb9050021ad", message: "Analysis"}),
    "description": translate({id: "website.f3263022579872d4", message: "Place available car positions on a circuit map with labels and optional track markings."}),
    "href": "/features/track-map#add-the-track-map-module",
    "availability": [
      translate({id: "website.682dd70ffc564d72", message: "Usable position data required"})
    ],
    "keywords": "track map car positions circuit corners sectors gps",
    "sources": [
      "track_map",
      "driver_positions",
      "current_session",
      "race_lap_count",
      "track_status"
    ]
  },
  {
    "id": "replay",
    "title": translate({id: "website.c8dae6371b33b8d6", message: "Replay"}),
    "category": translate({id: "website.22e75bd847e0228b", message: "Watch later"}),
    "description": translate({id: "website.107023654fe47e48", message: "Select and load a completed session, then control playback, position and sync."}),
    "href": "/features/replay-mode#using-replay-mode",
    "availability": [
      translate({id: "website.f89e68929c4e159e", message: "Published session archive"})
    ],
    "keywords": "replay playback watch later seek pause sync archive recording rewind",
    "sources": [
      "replay_status",
      "replay_player",
      "replay_year_select",
      "replay_session_select",
      "replay_start_reference",
      "replay_load",
      "replay_refresh"
    ]
  },
  {
    "id": "telemetry",
    "title": translate({id: "website.46032ede59d99982", message: "Replay telemetry"}),
    "category": translate({id: "website.22e75bd847e0228b", message: "Watch later"}),
    "description": translate({id: "website.8ecc74c7f5b20ba4", message: "Compare recorded telemetry for selected driver/lap pairs from a loaded replay."}),
    "href": "/features/weekend-analysis#compare-replay-laps",
    "availability": [
      translate({id: "website.2a4fed39ba5e9e73", message: "Usable samples in a loaded replay"})
    ],
    "keywords": "replay telemetry speed throttle brake gear rpm delta comparison",
    "sources": [
      "replay_status",
      "replay_player",
      "analysis/telemetry_catalog",
      "analysis/telemetry_compare"
    ]
  },
  {
    "id": "documents",
    "title": translate({id: "website.c481a2c9fa717570", message: "FIA documents"}),
    "category": translate({id: "website.97d54911a8a3d47f", message: "Officials"}),
    "description": translate({id: "website.b62ea20a2a7ee639", message: "List published FIA documents, search titles or show the latest document."}),
    "href": "/cards/session#documents-module",
    "availability": [
      translate({id: "website.9e93c0f579b80b57", message: "Published documents"})
    ],
    "keywords": "fia documents stewards official pdf decisions",
    "sources": [
      "fia_documents"
    ]
  }
];
