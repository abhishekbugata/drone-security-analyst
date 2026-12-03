from datetime import datetime, timedelta

import pytest

from drone_agent.agent import SecurityAgent
from drone_agent.models import Frame, Telemetry
from drone_agent.perception import parse_description
from drone_agent.simulate import load_frames


def frame(i, when, desc, zone="main gate"):
    ts = datetime.fromisoformat(f"2026-12-02T{when}:00")
    return Frame(i, Telemetry(ts, zone, 20, 90), desc)


@pytest.fixture(scope="module")
def day():
    a = SecurityAgent()
    a.run(load_frames())
    return a


def rules(alerts):
    return {a.rule for a in alerts}


def test_truck_logged(day):
    assert "Blue Ford F150 spotted at garage, 12:00." in day.logs


def test_midnight_alert():
    assert {"night_person", "loitering"} <= rules(
        SecurityAgent().run([frame(1, "00:01", "Person loitering")]))


def test_daytime_walker_is_quiet():
    assert SecurityAgent().run([frame(1, "12:00", "Person walking")]) == []


def test_dwell_triggers_loitering_without_the_word():
    a = SecurityAgent()
    assert a.run([frame(1, "12:00", "Person standing")]) == []
    assert "loitering" in rules(a.run([frame(2, "12:02", "Person standing")]))


def test_alerts_not_repeated_within_visit():
    a = SecurityAgent()
    a.run([frame(1, "00:01", "Person loitering")])
    assert a.run([frame(2, "00:02", "Person loitering")]) == []


@pytest.mark.parametrize("when,night", [("21:59", False), ("22:00", True), ("04:59", True), ("05:00", False)])
def test_night_boundaries(when, night):
    assert ("night_person" in rules(SecurityAgent().run([frame(1, when, "Person walking")]))) is night


@pytest.mark.parametrize("text", ["Empty yard, no person or vehicle visible", "A carpet on the porch", ""])
def test_no_false_positives(text):
    assert parse_description(text) == []


def test_colour_binds_to_its_object():
    d = {x.label: x for x in parse_description("Blue truck and a red car")}
    assert (d["truck"].color, d["car"].color) == ("blue", "red")


@pytest.mark.parametrize("desc,rule", [("Smoke near the wall", "fire_smoke"),
                                       ("Person climbing the fence", "climbing"),
                                       ("Water leak by the pump", "water_leak")])
def test_emergencies(desc, rule):
    assert rule in rules(SecurityAgent().run([frame(1, "13:00", desc)]))


def test_repeat_vehicle_counted(day):
    row = next(r for r in day.store.visit_counts() if r["key"] == "blue ford f150 truck")
    assert row["visits"] == 3
    assert "repeat_vehicle" in {a["rule"] for a in day.store.alerts()}


def test_visit_gap():
    a, t0 = SecurityAgent(), datetime(2026, 12, 2, 10)
    for i, s in enumerate((0, 300, 601), 1):
        a.process(Frame(i, Telemetry(t0 + timedelta(seconds=s), "garage", 20, 90), "Red car"))
    assert a.store.visit_counts()[0]["visits"] == 2


def test_query_by_object_and_time(day):
    assert {r["id"] for r in day.store.query(label="truck")} == {7, 8, 10, 13}
    assert [r["id"] for r in day.store.query(start="23:00", end="00:01")] == [1, 16]


def test_fts_stemming_and_hostile_input(day):
    assert day.store.search("climb")
    assert day.store.search('") * -- (') == []


def test_follow_up_questions(day):
    assert day.ask("show all truck events").count("\n") == 3
    assert "3 visit(s)" in day.ask("how many times was the blue truck here?")
    assert "dog" in day.ask("What objects were in the video?")
    assert "16 frames" in day.ask("summarize the video")


def test_queries_return_frames_with_images(day):
    from drone_agent.web import ROOT, answer
    out = answer(day, "show all truck events")
    assert [f["id"] for f in out["frames"]] == [7, 8, 10, 13]
    assert all(f["image"] for f in out["frames"])
    assert all((ROOT / r["image_path"]).is_file() for r in day.store.query())


def test_assistant_is_grounded_and_remembers(day):
    from drone_agent.assistant import Assistant
    sent = []
    bot = Assistant(day, llm=lambda m: sent.append(m) or "ok")
    bot.ask("any truck?")
    bot.ask("when?")
    assert "Blue Ford F150 spotted at garage" in sent[1][0]["content"]
    assert [m["content"] for m in sent[1][1:]] == ["any truck?", "ok", "when?"]
