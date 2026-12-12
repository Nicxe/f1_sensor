"""Offline checks for recorded Grand Prix weekends."""

REPLAY_MODES = ("late", "connected", "continuous")
OBSERVED_ATTRIBUTES = {
    "track_weather": ("air_temperature", "track_temperature"),
    "race_time_to_three_hour_limit": ("race_start_utc", "race_three_hour_cap_utc"),
}
