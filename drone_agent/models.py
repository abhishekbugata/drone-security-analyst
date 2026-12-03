from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Telemetry:
    ts: datetime
    zone: str
    altitude_m: float
    battery_pct: float


@dataclass
class Frame:
    frame_id: int
    telemetry: Telemetry
    description: str = ""
    image_path: str | None = None


@dataclass(frozen=True)
class Detection:
    category: str            # "person" | "vehicle" | "animal" | "hazard"
    label: str               # truck, car, person, fire ...
    color: str | None = None
    make: str | None = None
    actions: tuple = field(default=())

    @property
    def key(self) -> str:
        """Appearance signature used to link sightings across frames."""
        return " ".join(x for x in (self.color, self.make, self.label) if x)


@dataclass(frozen=True)
class Alert:
    ts: datetime
    frame_id: int
    rule: str
    severity: str            # LOW | MEDIUM | HIGH | CRITICAL
    message: str
    action: str
