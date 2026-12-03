"""Declarative security rules. Add a Rule to RULES to extend the agent."""
from dataclasses import dataclass
from typing import Callable

from .context import Visit
from .models import Detection, Telemetry

NIGHT_START, NIGHT_END = 22, 5
LOITER_S = 120
RESTRICTED = {"server shed", "back fence"}


def is_night(tel: Telemetry) -> bool:
    return tel.ts.hour >= NIGHT_START or tel.ts.hour < NIGHT_END


@dataclass(frozen=True)
class Rule:
    name: str
    severity: str
    when: Callable[[Detection, Telemetry, Visit], bool]
    message: str
    action: str


RULES = [
    Rule("fire_smoke", "CRITICAL", lambda d, t, v: d.label in ("fire", "smoke"),
         "{label} detected at {zone}", "Call emergency services and notify owner"),
    Rule("climbing", "CRITICAL", lambda d, t, v: d.category == "person" and "climbing" in d.actions,
         "Person climbing at {zone}", "Sound siren, dispatch guard, keep drone on target"),
    Rule("night_person", "HIGH", lambda d, t, v: d.category == "person" and is_night(t),
         "Person at {zone} during night hours", "Turn on lights and review live feed"),
    Rule("loitering", "HIGH",
         lambda d, t, v: d.category == "person" and (v.dwell_s >= LOITER_S or "loitering" in d.actions),
         "Person loitering at {zone}", "Hover and record; notify guard"),
    Rule("restricted_zone", "HIGH", lambda d, t, v: d.category == "person" and t.zone in RESTRICTED,
         "Person in restricted area: {zone}", "Verify identity"),
    Rule("night_vehicle", "MEDIUM", lambda d, t, v: d.category == "vehicle" and is_night(t),
         "{key} at {zone} during night hours", "Capture licence plate"),
    Rule("repeat_vehicle", "LOW", lambda d, t, v: d.category == "vehicle" and v.number >= 2,
         "{key} seen again (visit {number} today)", "Check against known-vehicle list"),
    Rule("perimeter_damage", "HIGH", lambda d, t, v: d.label in ("broken fence", "open gate"),
         "{label} at {zone}", "Send maintenance or guard to secure"),
    Rule("water_leak", "MEDIUM", lambda d, t, v: d.label == "water leak",
         "Water leak at {zone}", "Notify maintenance"),
]
