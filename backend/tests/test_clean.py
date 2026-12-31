from src.tyres.clean import clean, neutralised_laps


def tables(rain=0):
    laps = [{"driver_number": 1, "lap_number": n, "lap_duration": 90.0, "is_pit_out_lap": n == 6}
            for n in range(1, 11)]
    stints = [{"driver_number": 1, "stint_number": 1, "lap_start": 1, "lap_end": 10,
               "compound": "SOFT", "tyre_age_at_start": 3}]
    return {"laps": laps, "stints": stints, "pit": [{"driver_number": 1, "lap_number": 5}],
            "race_control": [], "weather": [{"rainfall": rain, "track_temperature": 30}]}


def test_removes_first_and_pit_laps():
    frame, counts = clean(tables())
    assert list(frame.lap_number) == [2, 3, 4, 7, 8, 9, 10]
    assert list(frame.tyre_age)[:2] == [4, 5]
    assert counts["kept"] == 7


def test_skips_race_with_wet_tyres():
    wet = tables()
    wet["stints"][0]["compound"] = "INTERMEDIATE"
    assert clean(wet)[0].empty


def test_brief_rain_on_slicks_is_kept():
    assert not clean(tables(rain=1))[0].empty


def test_virtual_safety_car_ends():
    messages = [{"date": "1", "lap_number": 10, "message": "VIRTUAL SAFETY CAR DEPLOYED"},
                {"date": "2", "lap_number": 11, "message": "VIRTUAL SAFETY CAR ENDING"}]
    assert neutralised_laps(messages, 50) == {10, 11, 12}


def test_safety_car_window():
    messages = [{"date": "1", "lap_number": 10, "message": "SAFETY CAR DEPLOYED"},
                {"date": "2", "lap_number": 13, "message": "SAFETY CAR IN THIS LAP"}]
    assert neutralised_laps(messages, 50) == {10, 11, 12, 13, 14}
