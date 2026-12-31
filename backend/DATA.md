# Tyre data

Source: OpenF1 (unofficial), https://openf1.org. Check its terms before any commercial use.

| Field | Unit | Meaning | Missing value |
|---|---|---|---|
| lap_time_s | seconds | Lap time (target) | Lap removed |
| tyre_age | laps | Age at stint start plus laps since | Lap removed |
| compound | SOFT, MEDIUM, HARD | Relative compound at that event | Others removed |
| lap_number | count | Race lap; fuel load falls as it rises | Required |
| stint_number, driver_number | id | Grouping keys | Required |
| track_temp_c | Celsius | Race average, so known only after the race | Left empty |
| year, circuit, session_key | id | Provenance; split train and test by session_key | Required |

Removed: lap 1, pit in and out laps, safety car and red flag laps, races where wet or intermediate tyres were used,
laps over 107% of the driver's median. Not available: fuel load, tyre wear, traffic.
