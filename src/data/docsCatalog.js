import {translate} from '@docusaurus/Translate';
// Curated reference metadata. Keep page IDs and standard entity IDs aligned with their reference pages.
export const entityCatalog = [
  {
    "id": "championship-prediction-drivers",
    "title": translate({id: "website.e1bb42dd8af0d303", message: "Championship Prediction (Drivers)"}),
    "href": "/entities/championship-prediction-drivers",
    "anchorCategory": "Results and championship",
    "category": translate({id: "website.76070922e65f97a9", message: "Results and championship"}),
    "entityIds": [
      "sensor.f1_championship_prediction_drivers"
    ],
    "description": translate({id: "website.c6a834fe5323f73c", message: "See how the drivers’ standings could change if the current running order holds."}),
    "availability": translate({id: "website.4accd2cef147c53d", message: "F1TV Auth / replay"}),
    "scope": "live",
    "keywords": "predicted_driver_p1 drivers last_update racing_number tla points entry RacingNumber CurrentPosition PredictedPosition CurrentPoints PredictedPoints unknown session_key session_type prediction_status",
    "related": [
      {
        "label": translate({id: "website.5769a2206deca8c8", message: "Constructor championship prediction"}),
        "href": "/entities/championship-prediction-teams"
      },
      {
        "label": translate({id: "website.90afca99954f6e65", message: "Current driver standings"}),
        "href": "/entities/driver-standings"
      },
      {
        "label": translate({id: "website.da4fcbcdb7730c19", message: "Account and live feed availability"}),
        "href": "/features/f1tv-auth"
      }
    ]
  },
  {
    "id": "championship-prediction-teams",
    "title": translate({id: "website.385c99cc3595de8b", message: "Championship Prediction (Teams)"}),
    "href": "/entities/championship-prediction-teams",
    "anchorCategory": "Results and championship",
    "category": translate({id: "website.76070922e65f97a9", message: "Results and championship"}),
    "entityIds": [
      "sensor.f1_championship_prediction_teams"
    ],
    "description": translate({id: "website.7092a1a2ced762ad", message: "Compare projected constructor points with the published standings during a race."}),
    "availability": translate({id: "website.4accd2cef147c53d", message: "F1TV Auth / replay"}),
    "scope": "live",
    "keywords": "predicted_team_p1 teams last_update team_key team_name points entry TeamKey TeamName CurrentPosition PredictedPosition CurrentPoints PredictedPoints unknown session_key session_type prediction_status",
    "related": [
      {
        "label": translate({id: "website.0c32b6cb94eaf5cf", message: "Driver championship prediction"}),
        "href": "/entities/championship-prediction-drivers"
      },
      {
        "label": translate({id: "website.23d791d4328288f2", message: "Current constructor standings"}),
        "href": "/entities/constructor-standings"
      },
      {
        "label": translate({id: "website.da4fcbcdb7730c19", message: "Account and live feed availability"}),
        "href": "/features/f1tv-auth"
      }
    ]
  },
  {
    "id": "constructor-points-progression",
    "title": translate({id: "website.f40203e0511e33c0", message: "Constructor Points Progression"}),
    "href": "/entities/constructor-points-progression",
    "anchorCategory": "Results and championship",
    "category": translate({id: "website.76070922e65f97a9", message: "Results and championship"}),
    "entityIds": [
      "sensor.f1_constructor_points_progression"
    ],
    "description": translate({id: "website.9ae888733d3073f7", message: "Chart each constructor’s points and wins across rounds, including sprint points."}),
    "availability": translate({id: "website.627fcf80617331a0", message: "Season data"}),
    "scope": "static",
    "keywords": "season rounds constructors series round race_name date name constructorId points_per_round cumulative_points wins_per_round totals labels key data cumulative sensor.f1_constructor_points_progression { points, wins } series.series identity.name identity.constructorId",
    "related": [
      {
        "label": translate({id: "website.e630d3e6782a425b", message: "Driver points by round"}),
        "href": "/entities/driver-points-progression"
      },
      {
        "label": translate({id: "website.23d791d4328288f2", message: "Current constructor standings"}),
        "href": "/entities/constructor-standings"
      },
      {
        "label": translate({id: "website.63c0e7490479acb5", message: "Season progression dashboard"}),
        "href": "/cards/modular"
      }
    ]
  },
  {
    "id": "constructor-standings",
    "title": translate({id: "website.8ec67960b564fa62", message: "Constructor Standings"}),
    "href": "/entities/constructor-standings",
    "anchorCategory": "Results and championship",
    "category": translate({id: "website.76070922e65f97a9", message: "Results and championship"}),
    "entityIds": [
      "sensor.f1_constructor_standings"
    ],
    "description": translate({id: "website.a02fde8228113c08", message: "Find the leading constructor and compare points and wins in the published standings."}),
    "availability": translate({id: "website.627fcf80617331a0", message: "Season data"}),
    "scope": "static",
    "keywords": "season round constructor_standings sensor.f1_constructor_standings Constructor position positionText points wins constructorId url name nationality",
    "related": [
      {
        "label": translate({id: "website.37e65b426670414b", message: "Driver standings"}),
        "href": "/entities/driver-standings"
      },
      {
        "label": translate({id: "website.f0122057f7229c52", message: "Constructor points by round"}),
        "href": "/entities/constructor-points-progression"
      }
    ]
  },
  {
    "id": "current-season",
    "title": translate({id: "website.9fe71af9cde59b04", message: "Current Season"}),
    "href": "/entities/current-season",
    "anchorCategory": "Schedule and weather",
    "category": translate({id: "website.15ce9f64e1e01b23", message: "Schedule and weather"}),
    "entityIds": [
      "sensor.f1_current_season"
    ],
    "description": translate({id: "website.9a0aea44556d5653", message: "Look up the season schedule, including round numbers, circuits and session dates."}),
    "availability": translate({id: "website.627fcf80617331a0", message: "Season data"}),
    "scope": "static",
    "keywords": "season races country_code country_flag_url circuit_map_url circuit_outline_url scheduled_laps sensor.f1_current_season Sprint",
    "related": [
      {
        "label": translate({id: "website.2ed1c48fd76aadfa", message: "Native calendar and calendar automations"}),
        "href": "/entities/season-calendar"
      },
      {
        "label": translate({id: "website.57542078b446c3f4", message: "Next race and session times"}),
        "href": "/entities/next-race"
      }
    ]
  },
  {
    "id": "current-session",
    "title": translate({id: "website.386c79325aa5aa22", message: "Current Session"}),
    "href": "/entities/current-session",
    "anchorCategory": "Session and track",
    "category": translate({id: "website.81c5150c385ea40e", message: "Session and track"}),
    "entityIds": [
      "sensor.f1_current_session"
    ],
    "description": translate({id: "website.45807db23498fcfd", message: "Identify the practice, qualifying, sprint or race session that F1 Sensor is following."}),
    "availability": translate({id: "website.18bf15dcdcfbc405", message: "Public live / replay"}),
    "scope": "live",
    "keywords": "type name number session_part meeting_key meeting_name meeting_location Location meeting_country Country circuit_short_name gmt_offset start end live_status active last_label live Practice 1 2 3 Qualifying Sprint Race unknown unavailable Type Name SessionStatus Started Finished",
    "related": [
      {
        "label": translate({id: "website.1cc4af359f0c285b", message: "Session lifecycle"}),
        "href": "/entities/session-status"
      },
      {
        "label": translate({id: "website.a0bcaeafcb6a85cb", message: "Session clock"}),
        "href": "/entities/session-time-remaining"
      }
    ]
  },
  {
    "id": "current-tyres",
    "title": translate({id: "website.26ec59dc0446ed55", message: "Current Tyres"}),
    "href": "/entities/current-tyres",
    "anchorCategory": "Drivers and timing",
    "category": translate({id: "website.bf6ceb83a5bc999d", message: "Drivers and timing"}),
    "entityIds": [
      "sensor.f1_current_tyres"
    ],
    "description": translate({id: "website.d2cbc416e0d64cfb", message: "Check each driver’s compound, tyre age and available stint history."}),
    "availability": translate({id: "website.18bf15dcdcfbc405", message: "Public live / replay"}),
    "scope": "live",
    "keywords": "drivers racing_number tla team_color team_color_rgb position compound compound_short compound_color compound_color_rgb new stint_laps list [54, 113, 198] [255, 0, 0] tires tire age lap_current lap_total completed_laps retired in_pit stint_history_complete stints stint_index first_lap last_lap tyre_age_at_start total_laps is_current coverage",
    "related": [
      {
        "label": translate({id: "website.847ed54bb2593b3d", message: "Tyre performance statistics"}),
        "href": "/entities/tyre-statistics"
      },
      {
        "label": translate({id: "website.413a9b514a0b93dd", message: "Weekend analysis and strategy"}),
        "href": "/features/weekend-analysis"
      }
    ]
  },
  {
    "id": "driver-list",
    "title": translate({id: "website.8b37c57ea2a232b0", message: "Driver List"}),
    "href": "/entities/driver-list",
    "anchorCategory": "Drivers and timing",
    "category": translate({id: "website.bf6ceb83a5bc999d", message: "Drivers and timing"}),
    "entityIds": [
      "sensor.f1_driver_list"
    ],
    "description": translate({id: "website.ff875e828a1afa40", message: "Match a racing number to a driver, team, color or headshot."}),
    "availability": translate({id: "website.18bf15dcdcfbc405", message: "Public live / replay"}),
    "scope": "live",
    "keywords": "drivers racing_number tla name first_name last_name team team_color team_color_rgb headshot_small headshot_large reference [54, 113, 198]",
    "related": [
      {
        "label": translate({id: "website.d510c51700bb6a75", message: "Follow your favorite driver"}),
        "href": "/features/favorite-driver"
      },
      {
        "label": translate({id: "website.34f4d577c3f332f8", message: "Current driver timing"}),
        "href": "/entities/driver-positions"
      }
    ]
  },
  {
    "id": "driver-points-progression",
    "title": translate({id: "website.a6385c8a34d16dc2", message: "Driver Points Progression"}),
    "href": "/entities/driver-points-progression",
    "anchorCategory": "Results and championship",
    "category": translate({id: "website.76070922e65f97a9", message: "Results and championship"}),
    "entityIds": [
      "sensor.f1_driver_points_progression"
    ],
    "description": translate({id: "website.cb98520be38bb1f1", message: "Chart a driver’s points and wins across rounds, including sprint points."}),
    "availability": translate({id: "website.627fcf80617331a0", message: "Season data"}),
    "scope": "static",
    "keywords": "season rounds drivers series round race_name date name code driverId points_per_round cumulative_points wins_per_round totals labels key data cumulative sensor.f1_driver_points_progression { points, wins } series.series identity.name identity.code identity.driverId",
    "related": [
      {
        "label": translate({id: "website.f0122057f7229c52", message: "Constructor points by round"}),
        "href": "/entities/constructor-points-progression"
      },
      {
        "label": translate({id: "website.90afca99954f6e65", message: "Current driver standings"}),
        "href": "/entities/driver-standings"
      },
      {
        "label": translate({id: "website.63c0e7490479acb5", message: "Season progression dashboard"}),
        "href": "/cards/modular"
      }
    ]
  },
  {
    "id": "driver-positions",
    "title": translate({id: "website.23064da6f3000f60", message: "Driver Positions"}),
    "href": "/entities/driver-positions",
    "anchorCategory": "Drivers and timing",
    "category": translate({id: "website.bf6ceb83a5bc999d", message: "Drivers and timing"}),
    "entityIds": [
      "sensor.f1_driver_positions"
    ],
    "description": translate({id: "website.192ecb239ce4f011", message: "Compare positions, gaps, lap times and sector times across the field."}),
    "availability": translate({id: "website.18bf15dcdcfbc405", message: "Public live / replay"}),
    "scope": "live",
    "keywords": "drivers total_laps fastest_lap current_qualifying_part racing_number tla name team team_color team_color_rgb grid_position current_position laps completed_laps best_lap_time best_lap_time_secs best_lap_time_source best_lap_lap best_lap_gap status gap_to_leader interval_to_position_ahead in_pit pit_out retired stopped fastest_lap_time fastest_lap_time_secs fastest_lap_lap sector_1 sector_2 sector_3 sector_1_lap sector_2_lap sector_3_lap sector_1_source sector_2_source sector_3_source sector_1_overall_fastest sector_1_personal_fastest sector_2_overall_fastest sector_2_personal_fastest sector_3_overall_fastest sector_3_personal_fastest best_sector_1 best_sector_2 best_sector_3 best_sector_1_lap best_sector_2_lap best_sector_3_lap best_sector_1_session_part best_sector_2_session_part best_sector_3_session_part sector_state sector_current_lap last_completed_sector sectors q1_time q1_knocked_out q1_position q2_time q2_knocked_out q2_position q3_time q3_knocked_out q3_position sensor.f1_driver_positions unknown null [54, 113, 198] {\"1\": \"1:32.456\", \"2\": \"1:31.789\"} official observed on_track pit_in out current personal_best false fastest_lap: sector_*_lap sector_*_source current.sector_1 current.sector_2 current.sector_3 _knocked_out _position q1_knocked_out: true q2_knocked_out: leaderboard lap times live timing",
    "related": [
      {
        "label": translate({id: "website.ffa17c6690e3495b", message: "Favorite Driver sensor"}),
        "href": "/entities/favorite-driver"
      },
      {
        "label": translate({id: "website.ea5b9113c1b62c6d", message: "Current tyres"}),
        "href": "/entities/current-tyres"
      },
      {
        "label": translate({id: "website.780dd10eb6ef5e90", message: "Starting Grid"}),
        "href": "/entities/starting-grid"
      }
    ]
  },
  {
    "id": "driver-standings",
    "title": translate({id: "website.897a3662eabbb5f9", message: "Driver Standings"}),
    "href": "/entities/driver-standings",
    "anchorCategory": "Results and championship",
    "category": translate({id: "website.76070922e65f97a9", message: "Results and championship"}),
    "entityIds": [
      "sensor.f1_driver_standings"
    ],
    "description": translate({id: "website.450d151ea017ee49", message: "Look up the championship leader and each driver’s published points and wins."}),
    "availability": translate({id: "website.627fcf80617331a0", message: "Season data"}),
    "scope": "static",
    "keywords": "season round driver_standings position positionText points wins Driver Constructors driverId permanentNumber code url givenName familyName dateOfBirth nationality Nationality constructorId name sensor.f1_driver_standings",
    "related": [
      {
        "label": translate({id: "website.704744f9ca804f97", message: "Constructor standings"}),
        "href": "/entities/constructor-standings"
      },
      {
        "label": translate({id: "website.e630d3e6782a425b", message: "Driver points by round"}),
        "href": "/entities/driver-points-progression"
      },
      {
        "label": translate({id: "website.bbd5497a8b384e1f", message: "Automatic card data and optional sensors"}),
        "href": "/features/card-data-and-sensors"
      }
    ]
  },
  {
    "id": "favorite-driver",
    "title": translate({id: "website.127b8331d5d7657d", message: "Favorite Driver"}),
    "href": "/entities/favorite-driver",
    "anchorCategory": "Drivers and timing",
    "category": translate({id: "website.bf6ceb83a5bc999d", message: "Drivers and timing"}),
    "entityIds": [
      "sensor.f1_favorite_driver",
      "select.f1_favorite_driver"
    ],
    "description": translate({id: "website.7607708436859ae1", message: "Select one driver and follow their timing, position and status in Home Assistant."}),
    "availability": translate({id: "website.18bf15dcdcfbc405", message: "Public live / replay"}),
    "scope": "live",
    "keywords": "selected racing_number tla name team team_color team_color_rgb position grid_position gap_to_leader interval_to_position_ahead last_lap best_lap in_pit pit_out pit_stops retired stopped status_code compound stint_laps new_tyres select.f1_favorite_driver sensor.f1_favorite_driver # favourite driver",
    "related": [
      {
        "label": translate({id: "website.5ac1e49cb72b35ef", message: "Choose and use your favorite driver"}),
        "href": "/features/favorite-driver"
      },
      {
        "label": translate({id: "website.73a6bef61ecdca37", message: "Drivers device triggers"}),
        "href": "/reference/device-triggers#drivers-device"
      },
      {
        "label": translate({id: "website.78da3e4a4888df15", message: "Favorite Driver event payload"}),
        "href": "/entities/events#favorite-driver"
      }
    ]
  },
  {
    "id": "fia-decision-documents",
    "title": translate({id: "website.161c50b242fc6830", message: "FIA Decision Documents"}),
    "href": "/entities/fia-decision-documents",
    "anchorCategory": "Officials and incidents",
    "category": translate({id: "website.d18f8cce2035ca45", message: "Officials and incidents"}),
    "entityIds": [
      "sensor.f1_fia_documents"
    ],
    "description": translate({id: "website.fd37dbd436ad0fc5", message: "Find the latest FIA decision and open published documents for the weekend."}),
    "availability": translate({id: "website.c481a2c9fa717570", message: "FIA documents"}),
    "scope": "static",
    "keywords": "name url published documents race document_number season round race_name race_date race_time circuit_name locality country 0",
    "related": [
      {
        "label": translate({id: "website.c8561e4fbecb5563", message: "Investigations and pending penalties"}),
        "href": "/entities/investigations"
      },
      {
        "label": translate({id: "website.b00a7abf6ebadb0e", message: "Officials device triggers"}),
        "href": "/reference/device-triggers#officials-device"
      }
    ]
  },
  {
    "id": "formation-start",
    "title": translate({id: "website.012e0fa7dd7454c9", message: "Formation Start"}),
    "href": "/entities/formation-start",
    "anchorCategory": "Session and track",
    "category": translate({id: "website.81c5150c385ea40e", message: "Session and track"}),
    "entityIds": [
      "binary_sensor.f1_formation_start"
    ],
    "description": translate({id: "website.412d66daf5b3a8a7", message: "Start an automation when the formation start signal becomes available in live timing or replay."}),
    "availability": translate({id: "website.4accd2cef147c53d", message: "F1TV Auth / replay"}),
    "scope": "live",
    "keywords": "status scheduled_start formation_start delta_seconds source session_type session_name error on off",
    "related": [
      {
        "label": translate({id: "website.da4fcbcdb7730c19", message: "Account and live feed availability"}),
        "href": "/features/f1tv-auth"
      },
      {
        "label": translate({id: "website.68e7fc9d68c4cc22", message: "Session device triggers"}),
        "href": "/reference/device-triggers#session-device"
      }
    ]
  },
  {
    "id": "investigations",
    "title": translate({id: "website.21476f00fdcfab75", message: "Investigations"}),
    "href": "/entities/investigations",
    "anchorCategory": "Officials and incidents",
    "category": translate({id: "website.d18f8cce2035ca45", message: "Officials and incidents"}),
    "entityIds": [
      "sensor.f1_investigations"
    ],
    "description": translate({id: "website.7e5b8bfcf5e90cc5", message: "Check which incidents the stewards are investigating and which penalties are pending."}),
    "availability": translate({id: "website.18bf15dcdcfbc405", message: "Public live / replay"}),
    "scope": "live",
    "keywords": "noted under_investigation no_further_action penalties last_update utc lap drivers racing_numbers location reason after_race nfi_utc driver racing_number penalty sensor.f1_investigations",
    "related": [
      {
        "label": translate({id: "website.6c1ee6138160773f", message: "Track limits violations"}),
        "href": "/entities/track-limits"
      },
      {
        "label": translate({id: "website.f28fdfb5ada65514", message: "Official FIA documents"}),
        "href": "/entities/fia-decision-documents"
      },
      {
        "label": translate({id: "website.3e8b3c270d68353d", message: "Official Race Control messages"}),
        "href": "/entities/race-control"
      }
    ]
  },
  {
    "id": "lap-position-progression",
    "title": translate({id: "website.05e0a2efc21a0eab", message: "Lap Position Progression"}),
    "href": "/entities/lap-position-progression",
    "anchorCategory": "Results and championship",
    "category": translate({id: "website.76070922e65f97a9", message: "Results and championship"}),
    "entityIds": [
      "sensor.f1_lap_position_progression"
    ],
    "description": translate({id: "website.cc5b659438115588", message: "Find completed sessions and check whether lap-by-lap position data can be loaded."}),
    "availability": translate({id: "website.627fcf80617331a0", message: "Season data"}),
    "scope": "static",
    "keywords": "season source updated_at data_mode session_data_api websocket session_data_type sessions key type status reason round race_name date total_laps driver_count sensor.f1_lap_position_progression unsupported jolpica metadata f1_sensor/lap_position/session race:2026:1 sprint:2026:5 race sprint available jolpica_laps jolpica_sprint_results null hass.states",
    "related": [
      {
        "label": translate({id: "website.52510705b1cb7dd4", message: "Historical archive and lap position chart"}),
        "href": "/features/historical-results"
      },
      {
        "label": translate({id: "website.ac1b43db5009abe1", message: "Race classification"}),
        "href": "/entities/season-results"
      }
    ]
  },
  {
    "id": "last-race-results",
    "title": translate({id: "website.6566deef20cd871e", message: "Last Race Results"}),
    "href": "/entities/last-race-results",
    "anchorCategory": "Results and championship",
    "category": translate({id: "website.76070922e65f97a9", message: "Results and championship"}),
    "entityIds": [
      "sensor.f1_last_race_results"
    ],
    "description": translate({id: "website.efa895d223cf1c0d", message: "Find the winner and classification of the latest published Grand Prix."}),
    "availability": translate({id: "website.627fcf80617331a0", message: "Season data"}),
    "scope": "static",
    "keywords": "round race_name race_url circuit_id circuit_name circuit_url circuit_lat Latitude circuit_long Longitude circuit_locality circuit_country Country circuit_timezone race_start_utc race_start race_start_local results sensor.f1_last_race_results unknown {number, grid, position, laps, time, points, status, driver{permanentNumber, code, givenName, familyName}, constructor{constructorId, name}} time",
    "related": [
      {
        "label": translate({id: "website.b0cb3f814c829455", message: "All season results"}),
        "href": "/entities/season-results"
      },
      {
        "label": translate({id: "website.565eba9e989254f9", message: "Sprint classification"}),
        "href": "/entities/sprint-results"
      },
      {
        "label": translate({id: "website.6534914d7fbfe6ed", message: "Browse historical results"}),
        "href": "/features/historical-results"
      }
    ]
  },
  {
    "id": "marshal-flags",
    "title": translate({id: "website.0a16c112d82c2c3f", message: "Replay marshal flags"}),
    "href": "/entities/marshal-flags",
    "anchorCategory": "Session and track",
    "category": translate({id: "website.81c5150c385ea40e", message: "Session and track"}),
    "entityIds": [
      "sensor.f1_marshal_flags"
    ],
    "description": translate({id: "website.27b8ae07b8daeea8", message: "Follow local yellow and double yellow flags by sector in supported recordings."}),
    "availability": translate({id: "website.984340f859ebd64b", message: "Replay only"}),
    "scope": "replay",
    "keywords": "yellow double flags marshal WLED sectors binding source season circuit_key session_key",
    "related": [
      {
        "label": translate({id: "website.c26cc7332e00740a", message: "Replay controls"}),
        "href": "/reference/replay-controls"
      },
      {
        "label": translate({id: "website.f4d4ca7d36ff9259", message: "Track Map coverage"}),
        "href": "/features/track-map#yellow-flags-in-replay"
      }
    ]
  },
  {
    "id": "next-race-weather",
    "title": translate({id: "website.a2b6ec783b9b65e2", message: "Next Race Weather"}),
    "href": "/entities/next-race-weather",
    "anchorCategory": "Schedule and weather",
    "category": translate({id: "website.15ce9f64e1e01b23", message: "Schedule and weather"}),
    "entityIds": [
      "weather.f1_weather"
    ],
    "description": translate({id: "website.e732b58825a2f75a", message: "Use Home Assistant’s weather card to check conditions and forecasts for the next circuit."}),
    "availability": translate({id: "website.075c7457cf4778c7", message: "Forecasts"}),
    "scope": "static",
    "keywords": "temperature humidity cloud_coverage wind_speed wind_gust_speed wind_bearing visibility race_start race_forecast_available season round race_name circuit_id circuit_name circuit_locality circuit_country Country weather.f1_weather sunny cloudy rainy lightning-rainy sensor.f1_weather weather forecast",
    "related": [
      {
        "label": translate({id: "website.cf22cb05f445883a", message: "Compact forecast sensor"}),
        "href": "/entities/weather-summary"
      },
      {
        "label": translate({id: "website.7f972f0c0bddb2f3", message: "Live trackside measurements"}),
        "href": "/entities/track-weather"
      },
      {
        "label": translate({id: "website.26f1fbcdcf453db4", message: "Dashboard modules"}),
        "href": "/cards/modular"
      }
    ]
  },
  {
    "id": "next-race",
    "title": translate({id: "website.9601cfc7fa9f64ce", message: "Next Race"}),
    "href": "/entities/next-race",
    "anchorCategory": "Schedule and weather",
    "category": translate({id: "website.15ce9f64e1e01b23", message: "Schedule and weather"}),
    "entityIds": [
      "sensor.f1_next_race"
    ],
    "description": translate({id: "website.e9777cb476d53a74", message: "Count down to the next Grand Prix and look up practice, qualifying and sprint times."}),
    "availability": translate({id: "website.627fcf80617331a0", message: "Season data"}),
    "scope": "static",
    "keywords": "season round race_name schedule_source race_start_estimated schedule_source_url scheduled_laps sprint_scheduled_laps race_url circuit_id circuit_name circuit_url circuit_lat Latitude circuit_long Longitude circuit_locality circuit_country Country country_code country_flag_url circuit_map_url circuit_outline_url circuit_timezone race_start_utc race_start race_start_local first_practice_start_utc first_practice_start first_practice_start_local second_practice_start_utc second_practice_start second_practice_start_local third_practice_start_utc third_practice_start third_practice_start_local qualifying_start_utc qualifying_start qualifying_start_local sprint_qualifying_start_utc sprint_qualifying_start sprint_qualifying_start_local sprint_start_utc sprint_start sprint_start_local sensor.f1_next_race unknown jolpica official_calendar_fallback true false null calendar start time timetable race_date",
    "related": [
      {
        "label": translate({id: "website.7c6f7df09a8c6e63", message: "Choose the right schedule entity"}),
        "href": "/entities/season-calendar"
      },
      {
        "label": translate({id: "website.3805fa21ce474c99", message: "Race week countdown"}),
        "href": "/entities/race-week"
      },
      {
        "label": translate({id: "website.edf6877596feaa1a", message: "Your first dashboard"}),
        "href": "/getting-started/first-dashboard"
      }
    ]
  },
  {
    "id": "on-track-incident",
    "title": translate({id: "website.fd0e24fd343c32d7", message: "On-track Incident"}),
    "href": "/entities/on-track-incident",
    "anchorCategory": "Officials and incidents",
    "category": translate({id: "website.d18f8cce2035ca45", message: "Officials and incidents"}),
    "entityIds": [
      "binary_sensor.f1_on_track_incident"
    ],
    "description": translate({id: "website.ec78d2d455a1c14c", message: "Check whether timing indicates a likely stopped car or incident with confirmed evidence."}),
    "availability": translate({id: "website.18bf15dcdcfbc405", message: "Public live / replay"}),
    "scope": "live",
    "keywords": "active_count highest_confidence latest_incident_id latest_driver_number latest_driver_tla latest_reason latest_phase session_type session_name data_quality binary_sensor.f1_on_track_incident on off unavailable medium high candidate confirmed updated cleared race sprint qualifying practice live replay stale bootstrap f1_sensor_incident",
    "related": [
      {
        "label": translate({id: "website.ac5141117a06d4bc", message: "Possible incidents and candidates"}),
        "href": "/entities/possible-on-track-incident"
      },
      {
        "label": translate({id: "website.5b8c9d107ae2f688", message: "Incident detection behavior"}),
        "href": "/features/incident-detection"
      },
      {
        "label": translate({id: "website.c5508759e0169a71", message: "Incident notifications blueprint"}),
        "href": "/blueprints/incident-notifications"
      }
    ]
  },
  {
    "id": "overtake-mode",
    "title": translate({id: "website.df0668d19c2a64c9", message: "Overtake Mode"}),
    "href": "/entities/overtake-mode",
    "anchorCategory": "Session and track",
    "category": translate({id: "website.81c5150c385ea40e", message: "Session and track"}),
    "entityIds": [
      "binary_sensor.f1_overtake_mode"
    ],
    "description": translate({id: "website.5229da989f784f66", message: "Check whether Overtake Mode is permitted across the track during a live session or replay."}),
    "availability": translate({id: "website.18bf15dcdcfbc405", message: "Public live / replay"}),
    "scope": "live",
    "keywords": "straight_mode restored binary_sensor.f1_overtake_mode on off normal_grip low_grip disabled unknown unavailable",
    "related": [
      {
        "label": translate({id: "website.f18963c4561c9432", message: "Straight mode permissions"}),
        "href": "/entities/straight-mode"
      },
      {
        "label": translate({id: "website.68e7fc9d68c4cc22", message: "Session device triggers"}),
        "href": "/reference/device-triggers#session-device"
      }
    ]
  },
  {
    "id": "pit-stops",
    "title": translate({id: "website.3c0aedb17a46a63d", message: "Pit Stops"}),
    "href": "/entities/pit-stops",
    "anchorCategory": "Drivers and timing",
    "category": translate({id: "website.bf6ceb83a5bc999d", message: "Drivers and timing"}),
    "entityIds": [
      "sensor.f1_pitstops"
    ],
    "description": translate({id: "website.eceeafe256d4034c", message: "Compare reported pit visits with the available stationary and pit-lane times."}),
    "availability": translate({id: "website.4accd2cef147c53d", message: "F1TV Auth / replay"}),
    "scope": "live",
    "keywords": "cars last_update tla name team count stops lap timestamp pit_stop_time pit_lane_time pit_delta source sensor.f1_pitstops 0 unavailable PitStopSeries PitLaneTimeCollection count: 2 stops: [] null pit lane",
    "related": [
      {
        "label": translate({id: "website.413a9b514a0b93dd", message: "Weekend analysis and strategy"}),
        "href": "/features/weekend-analysis"
      },
      {
        "label": translate({id: "website.0f5fe79fadabdb47", message: "Tyres currently fitted"}),
        "href": "/entities/current-tyres"
      },
      {
        "label": translate({id: "website.e0cac5c7206ca276", message: "Account and feed availability"}),
        "href": "/features/f1tv-auth"
      }
    ]
  },
  {
    "id": "possible-on-track-incident",
    "title": translate({id: "website.600589472d272f9b", message: "Possible On-track Incident"}),
    "href": "/entities/possible-on-track-incident",
    "anchorCategory": "Officials and incidents",
    "category": translate({id: "website.d18f8cce2035ca45", message: "Officials and incidents"}),
    "entityIds": [
      "binary_sensor.f1_possible_on_track_incident"
    ],
    "description": translate({id: "website.bd62a74ff5422137", message: "Include early candidates as well as confirmed incident signals in a dashboard indicator."}),
    "availability": translate({id: "website.18bf15dcdcfbc405", message: "Public live / replay"}),
    "scope": "live",
    "keywords": "active_count highest_confidence latest_incident_id latest_driver_number latest_driver_tla latest_reason latest_phase session_type session_name data_quality binary_sensor.f1_possible_on_track_incident candidate binary_sensor.f1_on_track_incident on confirmed updated off unavailable low medium high cleared race sprint qualifying practice live replay stale bootstrap",
    "related": [
      {
        "label": translate({id: "website.06bb601bad3abefe", message: "Confirmed incident indicator"}),
        "href": "/entities/on-track-incident"
      },
      {
        "label": translate({id: "website.042c8ec7f90aa4ce", message: "Incident event phases and confidence"}),
        "href": "/entities/events#on-track-incident"
      },
      {
        "label": translate({id: "website.16e7815d6dc36336", message: "Conservative notification defaults"}),
        "href": "/blueprints/incident-notifications"
      }
    ]
  },
  {
    "id": "race-control",
    "title": translate({id: "website.97363a92e63cb551", message: "Race Control"}),
    "href": "/entities/race-control",
    "anchorCategory": "Officials and incidents",
    "category": translate({id: "website.d18f8cce2035ca45", message: "Officials and incidents"}),
    "entityIds": [
      "sensor.f1_race_control"
    ],
    "description": translate({id: "website.ff4f02da9663f0c2", message: "Read the latest official message about flags, incidents or session changes."}),
    "availability": translate({id: "website.18bf15dcdcfbc405", message: "Public live / replay"}),
    "scope": "live",
    "keywords": "utc received_at category flag scope sector car_number message event_id sequence history raw_message unknown messages",
    "related": [
      {
        "label": translate({id: "website.64e55ab4eca6e175", message: "React to every Race Control message"}),
        "href": "/entities/events#race-control"
      },
      {
        "label": translate({id: "website.b1cb3f73d9ff9762", message: "Race Control notifications blueprint"}),
        "href": "/blueprints/race-control-notifications"
      },
      {
        "label": translate({id: "website.789581df42da4745", message: "Investigations and penalties"}),
        "href": "/entities/investigations"
      }
    ]
  },
  {
    "id": "race-lap",
    "title": translate({id: "website.b63c29452cf70c16", message: "Race Lap"}),
    "href": "/entities/race-lap",
    "anchorCategory": "Session and track",
    "category": translate({id: "website.81c5150c385ea40e", message: "Session and track"}),
    "entityIds": [
      "sensor.f1_race_lap_count"
    ],
    "description": translate({id: "website.214525ba1813853a", message: "Show the current lap and race distance on a dashboard."}),
    "availability": translate({id: "website.18bf15dcdcfbc405", message: "Public live / replay"}),
    "scope": "live",
    "keywords": "total_laps unknown",
    "related": [
      {
        "label": translate({id: "website.ccfc70ad81a1f56d", message: "Driver timing and completed laps"}),
        "href": "/entities/driver-positions"
      },
      {
        "label": translate({id: "website.14b06b414a50e389", message: "Session clock and race progress"}),
        "href": "/entities/session-time-remaining"
      }
    ]
  },
  {
    "id": "race-three-hour-limit",
    "title": translate({id: "website.48ac016b81b2433b", message: "Race Three Hour Limit"}),
    "href": "/entities/race-three-hour-limit",
    "anchorCategory": "Session and track",
    "category": translate({id: "website.81c5150c385ea40e", message: "Session and track"}),
    "entityIds": [
      "sensor.f1_race_time_to_three_hour_limit"
    ],
    "description": translate({id: "website.cef181f3038c057e", message: "Track the time left until three hours after the recorded race start."}),
    "availability": translate({id: "website.18bf15dcdcfbc405", message: "Public live / replay"}),
    "scope": "live",
    "keywords": "session_type session_name session_part session_status clock_phase clock_running source_quality session_start_utc reference_utc last_server_utc value_seconds formatted_hms race_start_utc race_three_hour_cap_utc sensor.f1_race_time_to_three_hour_limit H:MM:SS 2:14:30 unavailable idle running paused overtime finished",
    "related": [
      {
        "label": translate({id: "website.27cf13034b93e26c", message: "Elapsed session clock"}),
        "href": "/entities/session-time-elapsed"
      },
      {
        "label": translate({id: "website.e492e68d58a57b68", message: "Session time remaining"}),
        "href": "/entities/session-time-remaining"
      },
      {
        "label": translate({id: "website.4f3db33e47b33388", message: "Race lap progress"}),
        "href": "/entities/race-lap"
      }
    ]
  },
  {
    "id": "race-week",
    "title": translate({id: "website.d201f94078746387", message: "Race Week"}),
    "href": "/entities/race-week",
    "anchorCategory": "Schedule and weather",
    "category": translate({id: "website.15ce9f64e1e01b23", message: "Schedule and weather"}),
    "entityIds": [
      "binary_sensor.f1_race_week"
    ],
    "description": translate({id: "website.870d77446653d744", message: "Show race-week controls only when the next Grand Prix falls in the configured week."}),
    "availability": translate({id: "website.627fcf80617331a0", message: "Season data"}),
    "scope": "static",
    "keywords": "days_until_next_race next_race_name schedule_source race_start_estimated schedule_source_url binary_sensor.f1_race_week on off jolpica official_calendar_fallback null true false",
    "related": [
      {
        "label": translate({id: "website.a5e6a2f2d9a8787e", message: "Next race and estimated start times"}),
        "href": "/entities/next-race"
      },
      {
        "label": translate({id: "website.34c8d77a1bb5b294", message: "Device triggers for race week"}),
        "href": "/reference/device-triggers#race-device"
      }
    ]
  },
  {
    "id": "safety-car",
    "title": translate({id: "website.8c5ab4afd440ec9a", message: "Safety Car"}),
    "href": "/entities/safety-car",
    "anchorCategory": "Session and track",
    "category": translate({id: "website.81c5150c385ea40e", message: "Session and track"}),
    "entityIds": [
      "binary_sensor.f1_safety_car"
    ],
    "description": translate({id: "website.b39d01a6b30f8f9a", message: "React when either a Safety Car or Virtual Safety Car is active."}),
    "availability": translate({id: "website.18bf15dcdcfbc405", message: "Public live / replay"}),
    "scope": "live",
    "keywords": "track_status on SC VSC off CLEAR YELLOW RED",
    "related": [
      {
        "label": translate({id: "website.2001fae056a0f623", message: "Track status and flags"}),
        "href": "/entities/track-status"
      },
      {
        "label": translate({id: "website.e2b97b30944d47b0", message: "Make lights follow track flags"}),
        "href": "/blueprints/track-status-light"
      },
      {
        "label": translate({id: "website.68e7fc9d68c4cc22", message: "Session device triggers"}),
        "href": "/reference/device-triggers#session-device"
      }
    ]
  },
  {
    "id": "season-calendar",
    "title": translate({id: "website.edff397aedde5b94", message: "Season Calendar"}),
    "href": "/entities/season-calendar",
    "anchorCategory": "Schedule and weather",
    "category": translate({id: "website.15ce9f64e1e01b23", message: "Schedule and weather"}),
    "entityIds": [
      "calendar.f1_season_calendar"
    ],
    "description": translate({id: "website.02ad6c40826697c0", message: "Show sessions with published start times in the Home Assistant calendar."}),
    "availability": translate({id: "website.627fcf80617331a0", message: "Season data"}),
    "scope": "static",
    "keywords": "summary description location start end Session Qualifying Sprint Race calendar.f1_season_calendar on off sensor.f1_current_season",
    "related": [
      {
        "label": translate({id: "website.2aa9c9b7376cf718", message: "Season data for templates"}),
        "href": "/entities/current-season"
      },
      {
        "label": translate({id: "website.938f76b33b8740f5", message: "Next race timestamps"}),
        "href": "/entities/next-race"
      },
      {
        "label": translate({id: "website.550ae405c6d8ab12", message: "Automation recipes"}),
        "href": "/automation"
      }
    ]
  },
  {
    "id": "season-results",
    "title": translate({id: "website.5734ac47a3d518d2", message: "Season Results"}),
    "href": "/entities/season-results",
    "anchorCategory": "Results and championship",
    "category": translate({id: "website.76070922e65f97a9", message: "Results and championship"}),
    "entityIds": [
      "sensor.f1_season_results"
    ],
    "description": translate({id: "website.37bf2e5a55ae23b5", message: "Look up race classifications from earlier rounds of the current season."}),
    "availability": translate({id: "website.627fcf80617331a0", message: "Season data"}),
    "scope": "static",
    "keywords": "races sensor.f1_season_results {round, race_name, results:[...]} grid recorder:",
    "related": [
      {
        "label": translate({id: "website.1ee90bd6f4dd1039", message: "Most recent race"}),
        "href": "/entities/last-race-results"
      },
      {
        "label": translate({id: "website.565eba9e989254f9", message: "Sprint classification"}),
        "href": "/entities/sprint-results"
      },
      {
        "label": translate({id: "website.b00891eca9ee22c4", message: "Historical archive"}),
        "href": "/features/historical-results"
      }
    ]
  },
  {
    "id": "session-rain-risk",
    "title": translate({id: "website.04eba28ec1d55ea0", message: "Session Rain Risk"}),
    "href": "/entities/session-rain-risk",
    "anchorCategory": "Schedule and weather",
    "category": translate({id: "website.15ce9f64e1e01b23", message: "Schedule and weather"}),
    "entityIds": [
      "sensor.f1_session_rain_risk"
    ],
    "description": translate({id: "website.50463e4cb0b513b8", message: "Check the rain risk that Race Control published for the current session."}),
    "availability": translate({id: "website.18bf15dcdcfbc405", message: "Public live / replay"}),
    "scope": "live",
    "keywords": "rain risk percentage probability session_key meeting_key session_name utc message source race_control practice qualifying sprint forecast unknown unavailable 0 100",
    "related": [
      {
        "label": translate({id: "website.7e32b57bb8900ae4", message: "Original Race Control messages"}),
        "href": "/entities/race-control"
      },
      {
        "label": translate({id: "website.f317a532db18d22a", message: "Track weather observations"}),
        "href": "/entities/track-weather"
      },
      {
        "label": translate({id: "website.12e7047b168a4a57", message: "Weather provider forecast"}),
        "href": "/entities/weather-summary"
      }
    ]
  },
  {
    "id": "session-status",
    "title": translate({id: "website.30e08bdeea992a84", message: "Session Status"}),
    "href": "/entities/session-status",
    "anchorCategory": "Session and track",
    "category": translate({id: "website.81c5150c385ea40e", message: "Session and track"}),
    "entityIds": [
      "sensor.f1_session_status"
    ],
    "description": translate({id: "website.1f00cdb4415517e9", message: "Trigger an automation when a session starts, pauses or ends."}),
    "availability": translate({id: "website.18bf15dcdcfbc405", message: "Public live / replay"}),
    "scope": "live",
    "keywords": "meeting_name meeting_location meeting_country circuit_short_name gmt_offset start end track_grip pre live suspended break finished finalised ended → ↔ lights out session started",
    "related": [
      {
        "label": translate({id: "website.40e1871d4ffb2afd", message: "Current session label"}),
        "href": "/entities/current-session"
      },
      {
        "label": translate({id: "website.e85457207684849a", message: "Session phases explained"}),
        "href": "/reference/values#session-status"
      },
      {
        "label": translate({id: "website.68e7fc9d68c4cc22", message: "Session device triggers"}),
        "href": "/reference/device-triggers#session-device"
      }
    ]
  },
  {
    "id": "session-time-elapsed",
    "title": translate({id: "website.ffb9d2a901fc8cfc", message: "Session Time Elapsed"}),
    "href": "/entities/session-time-elapsed",
    "anchorCategory": "Session and track",
    "category": translate({id: "website.81c5150c385ea40e", message: "Session and track"}),
    "entityIds": [
      "sensor.f1_session_time_elapsed"
    ],
    "description": translate({id: "website.d122f83b49e2da58", message: "Show the time that has passed on the session clock."}),
    "availability": translate({id: "website.18bf15dcdcfbc405", message: "Public live / replay"}),
    "scope": "live",
    "keywords": "session_type session_name session_part session_status clock_phase clock_running source_quality session_start_utc reference_utc last_server_utc value_seconds formatted_hms clock_total_s clock_remaining_s Value official official_no_heartbeat sessiondata_fallback unavailable sensor.f1_session_time_elapsed H:MM:SS 0:23:45 idle running paused overtime finished",
    "related": [
      {
        "label": translate({id: "website.864927fe11e01252", message: "Time remaining"}),
        "href": "/entities/session-time-remaining"
      },
      {
        "label": translate({id: "website.c31858e9de1bd1cf", message: "Race three-hour limit"}),
        "href": "/entities/race-three-hour-limit"
      },
      {
        "label": translate({id: "website.4f3db33e47b33388", message: "Race lap progress"}),
        "href": "/entities/race-lap"
      }
    ]
  },
  {
    "id": "session-time-remaining",
    "title": translate({id: "website.44a69dfee3a61ab0", message: "Session Time Remaining"}),
    "href": "/entities/session-time-remaining",
    "anchorCategory": "Session and track",
    "category": translate({id: "website.81c5150c385ea40e", message: "Session and track"}),
    "entityIds": [
      "sensor.f1_session_time_remaining"
    ],
    "description": translate({id: "website.8512f32d8eb1200f", message: "Check how much time is left on the session clock."}),
    "availability": translate({id: "website.18bf15dcdcfbc405", message: "Public live / replay"}),
    "scope": "live",
    "keywords": "session_type session_name session_part session_status clock_phase clock_running source_quality session_start_utc reference_utc last_server_utc value_seconds formatted_hms clock_total_s sensor.f1_session_time_remaining H:MM:SS 0:36:15 unavailable idle running paused overtime finished sensor.f1_race_lap_count",
    "related": [
      {
        "label": translate({id: "website.1ba05dfcd8a26a8c", message: "Elapsed time and source quality"}),
        "href": "/entities/session-time-elapsed"
      },
      {
        "label": translate({id: "website.c31858e9de1bd1cf", message: "Race three-hour limit"}),
        "href": "/entities/race-three-hour-limit"
      },
      {
        "label": translate({id: "website.4f3db33e47b33388", message: "Race lap progress"}),
        "href": "/entities/race-lap"
      }
    ]
  },
  {
    "id": "sprint-results",
    "title": translate({id: "website.60ca331520388040", message: "Sprint Results"}),
    "href": "/entities/sprint-results",
    "anchorCategory": "Results and championship",
    "category": translate({id: "website.76070922e65f97a9", message: "Results and championship"}),
    "entityIds": [
      "sensor.f1_sprint_results"
    ],
    "description": translate({id: "website.f90b0f3f482ddba8", message: "Find published sprint classifications for the current season."}),
    "availability": translate({id: "website.627fcf80617331a0", message: "Season data"}),
    "scope": "static",
    "keywords": "races round race_name results number grid position laps time points status driver constructor 0 { permanentNumber, code, givenName, familyName } name",
    "related": [
      {
        "label": translate({id: "website.67e638991b6a9c03", message: "Race results"}),
        "href": "/entities/season-results"
      },
      {
        "label": translate({id: "website.6534914d7fbfe6ed", message: "Browse historical results"}),
        "href": "/features/historical-results"
      }
    ]
  },
  {
    "id": "starting-grid",
    "title": translate({id: "website.780dd10eb6ef5e90", message: "Starting Grid"}),
    "href": "/entities/starting-grid",
    "anchorCategory": "Drivers and timing",
    "category": translate({id: "website.bf6ceb83a5bc999d", message: "Drivers and timing"}),
    "entityIds": [
      "sensor.f1_starting_grid"
    ],
    "description": translate({id: "website.eb033978bd9c7354", message: "Check whether the starting order for the next sprint or Grand Prix is provisional or confirmed."}),
    "availability": translate({id: "website.971af755e6bcd01a", message: "Current weekend grid"}),
    "scope": "live",
    "keywords": "Value waiting_for_sprint_qualifying waiting_for_qualifying collecting provisional confirmed unavailable completed sprint race none live_timing_qualifying live_timing_archive live_timing_gridpos null status grid_context weekend_key weekend_format meeting_name session_key source_session_name target_session_name source source_updated_at cleared_at cleared_reason grid_count grid grid_position qualifying_position racing_number tla driver_name team_name team_color qualifying_time qualifying_time_secs qualifying_segment qualifying_lap segment_times grid_delta changed_from_qualifying sensor.f1_starting_grid normal unknown Sprint Qualifying Race new_weekend sprint_completed race_completed ambiguous_grid_position Q3 SQ3 order pole position",
    "related": [
      {
        "label": translate({id: "website.34f4d577c3f332f8", message: "Current driver timing"}),
        "href": "/entities/driver-positions"
      },
      {
        "label": translate({id: "website.26f1fbcdcf453db4", message: "Dashboard modules"}),
        "href": "/cards/modular"
      },
      {
        "label": translate({id: "website.84e919d1a1eeae8c", message: "Replay Mode"}),
        "href": "/features/replay-mode"
      }
    ]
  },
  {
    "id": "straight-mode",
    "title": translate({id: "website.73aea66e558fa41b", message: "Straight Mode"}),
    "href": "/entities/straight-mode",
    "anchorCategory": "Session and track",
    "category": translate({id: "website.81c5150c385ea40e", message: "Session and track"}),
    "entityIds": [
      "sensor.f1_straight_mode"
    ],
    "description": translate({id: "website.1ab4999f7e349fd4", message: "Check whether active aero is permitted in the designated Straight Mode zones."}),
    "availability": translate({id: "website.18bf15dcdcfbc405", message: "Public live / replay"}),
    "scope": "live",
    "keywords": "Value normal_grip low_grip disabled overtake_enabled restored sensor.f1_straight_mode unknown unavailable",
    "related": [
      {
        "label": translate({id: "website.d981a43170ad3687", message: "Overtake mode enabled"}),
        "href": "/entities/overtake-mode"
      },
      {
        "label": translate({id: "website.9e40e80aa358fdb7", message: "State value definitions"}),
        "href": "/reference/values#straight-mode-2026-regulation"
      }
    ]
  },
  {
    "id": "team-radio",
    "title": translate({id: "website.e814a6fa9d9a9168", message: "Team Radio"}),
    "href": "/entities/team-radio",
    "anchorCategory": "Drivers and timing",
    "category": translate({id: "website.bf6ceb83a5bc999d", message: "Drivers and timing"}),
    "entityIds": [
      "sensor.f1_team_radio"
    ],
    "description": translate({id: "website.bbd824293e25f1c8", message: "Find the latest published radio clip and recent messages for the selected session."}),
    "availability": translate({id: "website.4accd2cef147c53d", message: "F1TV Auth / replay"}),
    "scope": "live",
    "keywords": "utc received_at racing_number driver_tla driver_name team_name team_color path clip_url sequence transcription_status transcription_text transcription_segments transcription_ai_task_entity_id transcription_generated_at transcription_error raw_message history unknown NOR HAM # processing completed failed A B null audio clips recording",
    "related": [
      {
        "label": translate({id: "website.1dcc2bcd3b9961bf", message: "Set up the Team Radio module"}),
        "href": "/cards/team-radio"
      },
      {
        "label": translate({id: "website.a92ac2de08a6e557", message: "Transcribe a team radio clip"}),
        "href": "/features/team-radio-transcription"
      },
      {
        "label": translate({id: "website.73a6bef61ecdca37", message: "Drivers device triggers"}),
        "href": "/reference/device-triggers#drivers-device"
      }
    ]
  },
  {
    "id": "teammate-duels",
    "title": translate({id: "website.630ea6d8470812ce", message: "Teammate duels"}),
    "href": "/entities/teammate-duels",
    "anchorCategory": "Results and championship",
    "category": translate({id: "website.76070922e65f97a9", message: "Results and championship"}),
    "entityIds": [
      "sensor.f1_teammate_duels"
    ],
    "description": translate({id: "website.56a7352cd1ea483f", message: "See which teammate finished ahead in each Grand Prix and which rounds counted."}),
    "availability": translate({id: "website.a6f86d99af240fa2", message: "Published Grand Prix results"}),
    "scope": "static",
    "keywords": "head to driver pair constructor standings classified season wins excluded round_count pairs unpaired",
    "related": [
      {
        "label": translate({id: "website.33e03bbf26f03f28", message: "Teammate duels dashboard module"}),
        "href": "/cards/cards-overview#teammate-duels-module"
      },
      {
        "label": translate({id: "website.1fa20729c60b0ce8", message: "Season results"}),
        "href": "/entities/season-results"
      },
      {
        "label": translate({id: "website.bbd5497a8b384e1f", message: "Automatic card data and optional sensors"}),
        "href": "/features/card-data-and-sensors"
      }
    ]
  },
  {
    "id": "top-three",
    "title": translate({id: "website.2f3762be2a552262", message: "Top Three"}),
    "href": "/entities/top-three",
    "anchorCategory": "Drivers and timing",
    "category": translate({id: "website.bf6ceb83a5bc999d", message: "Drivers and timing"}),
    "entityIds": [
      "sensor.f1_top_three_p1",
      "sensor.f1_top_three_p2",
      "sensor.f1_top_three_p3"
    ],
    "description": translate({id: "website.467b943f11909b31", message: "Follow the drivers in first, second and third place with three separate sensors."}),
    "availability": translate({id: "website.18bf15dcdcfbc405", message: "Public live / replay"}),
    "scope": "live",
    "keywords": "withheld position racing_number tla broadcast_name full_name first_name last_name team team_color team_color_rgb lap_time overall_fastest personal_fastest last_update_ts sensor.f1_top_three_p1 sensor.f1_top_three_p2 sensor.f1_top_three_p3 unknown [54, 113, 198] true",
    "related": [
      {
        "label": translate({id: "website.f75bd7c5147fe137", message: "Timing for every driver"}),
        "href": "/entities/driver-positions"
      },
      {
        "label": translate({id: "website.a32789d2b53dc704", message: "Current session"}),
        "href": "/entities/current-session"
      }
    ]
  },
  {
    "id": "track-limits",
    "title": translate({id: "website.dcce18898f20c4bc", message: "Track Limits"}),
    "href": "/entities/track-limits",
    "anchorCategory": "Officials and incidents",
    "category": translate({id: "website.d18f8cce2035ca45", message: "Officials and incidents"}),
    "entityIds": [
      "sensor.f1_track_limits"
    ],
    "description": translate({id: "website.cac96b5b5afde5f9", message: "Check lap deletions, warnings and penalties for each driver."}),
    "availability": translate({id: "website.18bf15dcdcfbc405", message: "Public live / replay"}),
    "scope": "live",
    "keywords": "by_driver total_deletions total_warnings total_penalties last_update racing_number deletions warning penalty violations utc lap turn type sensor.f1_track_limits time_deleted session_key",
    "related": [
      {
        "label": translate({id: "website.c8561e4fbecb5563", message: "Investigations and pending penalties"}),
        "href": "/entities/investigations"
      },
      {
        "label": translate({id: "website.3e8b3c270d68353d", message: "Official Race Control messages"}),
        "href": "/entities/race-control"
      }
    ]
  },
  {
    "id": "track-status",
    "title": translate({id: "website.c3743cb43b944590", message: "Track Status"}),
    "href": "/entities/track-status",
    "anchorCategory": "Session and track",
    "category": translate({id: "website.81c5150c385ea40e", message: "Session and track"}),
    "entityIds": [
      "sensor.f1_track_status"
    ],
    "description": translate({id: "website.60f0e9002e69d001", message: "Use track flags and Safety Car states to control your lights or trigger an automation."}),
    "availability": translate({id: "website.18bf15dcdcfbc405", message: "Public live / replay"}),
    "scope": "live",
    "keywords": "CLEAR YELLOW VSC SC RED track flags yellow flag lights safety car",
    "related": [
      {
        "label": translate({id: "website.f90f31a69b22ef3f", message: "Track flag values"}),
        "href": "/reference/values#track-status"
      },
      {
        "label": translate({id: "website.e44e40fc3237af83", message: "Safety Car indicator"}),
        "href": "/entities/safety-car"
      },
      {
        "label": translate({id: "website.e2b97b30944d47b0", message: "Make lights follow track flags"}),
        "href": "/blueprints/track-status-light"
      }
    ]
  },
  {
    "id": "track-time",
    "title": translate({id: "website.25ae51bb195a970e", message: "Track Time"}),
    "href": "/entities/track-time",
    "anchorCategory": "Schedule and weather",
    "category": translate({id: "website.15ce9f64e1e01b23", message: "Schedule and weather"}),
    "entityIds": [
      "sensor.f1_track_time"
    ],
    "description": translate({id: "website.9dba9624ec17f1b6", message: "Show the local time at the next Grand Prix circuit."}),
    "availability": translate({id: "website.627fcf80617331a0", message: "Season data"}),
    "scope": "static",
    "keywords": "timezone utc_offset offset_from_home circuit_name circuit_locality circuit_country Country sensor.f1_track_time HH:MM unknown +HHMM",
    "related": [
      {
        "label": translate({id: "website.938f76b33b8740f5", message: "Next race timestamps"}),
        "href": "/entities/next-race"
      },
      {
        "label": translate({id: "website.e2b89b9c415bb3be", message: "Season calendar"}),
        "href": "/entities/season-calendar"
      }
    ]
  },
  {
    "id": "track-weather",
    "title": translate({id: "website.a5c2799d1cd8ef39", message: "Track Weather"}),
    "href": "/entities/track-weather",
    "anchorCategory": "Schedule and weather",
    "category": translate({id: "website.15ce9f64e1e01b23", message: "Schedule and weather"}),
    "entityIds": [
      "sensor.f1_track_weather"
    ],
    "description": translate({id: "website.7f926e8156af8d0d", message: "Check measured track and air temperatures, rainfall and wind during a session."}),
    "availability": translate({id: "website.18bf15dcdcfbc405", message: "Public live / replay"}),
    "scope": "live",
    "keywords": "air_temperature air_temperature_unit humidity humidity_unit pressure hPa pressure_unit rainfall mm rainfall_unit track_temperature track_temperature_unit wind_speed wind_speed_unit wind_from_direction_degrees wind_from_direction_unit measurement_inferred unknown",
    "related": [
      {
        "label": translate({id: "website.5865045873ba6eed", message: "Circuit forecasts"}),
        "href": "/entities/next-race-weather"
      },
      {
        "label": translate({id: "website.381eb2cfd66011ad", message: "Compact forecast attributes"}),
        "href": "/entities/weather-summary"
      }
    ]
  },
  {
    "id": "tyre-statistics",
    "title": translate({id: "website.328b3a2d24411374", message: "Tyre Statistics"}),
    "href": "/entities/tyre-statistics",
    "anchorCategory": "Drivers and timing",
    "category": translate({id: "website.bf6ceb83a5bc999d", message: "Drivers and timing"}),
    "entityIds": [
      "sensor.f1_tyre_statistics"
    ],
    "description": translate({id: "website.bb7398b75940fcb2", message: "Compare tyre compounds by usage and recorded performance."}),
    "availability": translate({id: "website.18bf15dcdcfbc405", message: "Public live / replay"}),
    "scope": "live",
    "keywords": "fastest_time fastest_time_secs deltas start_compounds compounds best_times total_laps sets_used sets_used_total compound_color compound_color_rgb time racing_number tla compound list sensor.f1_tyre_statistics unknown {\"MEDIUM\": \"+0.342\", \"HARD\": \"+0.891\"} [255, 0, 0] tire statistics",
    "related": [
      {
        "label": translate({id: "website.0f5fe79fadabdb47", message: "Tyres currently fitted"}),
        "href": "/entities/current-tyres"
      },
      {
        "label": translate({id: "website.413a9b514a0b93dd", message: "Weekend analysis and strategy"}),
        "href": "/features/weekend-analysis"
      }
    ]
  },
  {
    "id": "weather-summary",
    "title": translate({id: "website.151724e1dcd8b3f5", message: "Weather Summary"}),
    "href": "/entities/weather-summary",
    "anchorCategory": "Schedule and weather",
    "category": translate({id: "website.15ce9f64e1e01b23", message: "Schedule and weather"}),
    "entityIds": [
      "sensor.f1_weather"
    ],
    "description": translate({id: "website.301d9a2c9ba578fd", message: "Read current conditions and the race-start forecast in a template or standard card."}),
    "availability": translate({id: "website.075c7457cf4778c7", message: "Forecasts"}),
    "scope": "static",
    "keywords": "season round race_name race_url circuit_id circuit_name circuit_url circuit_lat Latitude circuit_long Longitude circuit_locality circuit_country Country current_temperature current_temperature_unit current_humidity current_humidity_unit current_cloud_cover current_cloud_cover_unit current_precipitation current_precipitation_amount_min current_precipitation_amount_max current_precipitation_probability current_precipitation_probability_unit current_precipitation_unit current_wind_speed current_wind_speed_unit current_wind_direction current_wind_from_direction_degrees current_wind_from_direction_unit current_wind_gusts current_wind_gusts_unit current_visibility current_visibility_unit current_weather_code current_weather_source race_temperature race_temperature_unit race_humidity race_humidity_unit race_cloud_cover race_cloud_cover_unit race_precipitation race_precipitation_amount_min race_precipitation_amount_max race_precipitation_probability race_precipitation_probability_unit race_precipitation_unit race_wind_speed race_wind_speed_unit race_wind_direction race_wind_from_direction_degrees race_wind_from_direction_unit race_wind_gusts race_wind_gusts_unit race_visibility race_visibility_unit race_weather_code race_weather_source race_weather_icon sensor.f1_weather unknown",
    "related": [
      {
        "label": translate({id: "website.6e42e66a0d395a15", message: "Native weather entity and forecasts"}),
        "href": "/entities/next-race-weather"
      },
      {
        "label": translate({id: "website.7f972f0c0bddb2f3", message: "Live trackside measurements"}),
        "href": "/entities/track-weather"
      }
    ]
  }
];

export function getEntityReference(id) {
  return entityCatalog.find(entry => entry.id === id);
}
