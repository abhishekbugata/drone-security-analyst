"""Short-term memory: groups sightings into visits so rules can reason over time."""
from dataclasses import dataclass
from datetime import datetime

from .models import Detection, Telemetry

VISIT_GAP_S = 300  # unseen for longer than this => a new visit


@dataclass
class Visit:
    key: str
    category: str
    zone: str
    first_seen: datetime
    last_seen: datetime
    zone_since: datetime
    number: int            # nth visit of this appearance today
    frames: int = 1

    @property
    def dwell_s(self) -> float:
        """Continuous time observed in the current zone."""
        return (self.last_seen - self.zone_since).total_seconds()


class ContextMemory:
    def __init__(self, gap_s: int = VISIT_GAP_S):
        self.gap_s = gap_s
        self.active: dict[str, Visit] = {}
        self.counts: dict[tuple, int] = {}   # (date, key) -> visits

    def update(self, det: Detection, tel: Telemetry) -> Visit:
        v = self.active.get(det.key)
        if v and (tel.ts - v.last_seen).total_seconds() <= self.gap_s:
            if v.zone != tel.zone:
                v.zone, v.zone_since = tel.zone, tel.ts
            v.last_seen = tel.ts
            v.frames += 1
            return v
        day_key = (tel.ts.date(), det.key)
        self.counts[day_key] = self.counts.get(day_key, 0) + 1
        v = Visit(det.key, det.category, tel.zone, tel.ts, tel.ts, tel.ts, self.counts[day_key])
        self.active[det.key] = v
        return v
