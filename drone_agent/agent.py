"""Orchestrates perception -> context -> rules -> index, and answers questions."""
import re
from collections import Counter

from .context import ContextMemory
from .models import Alert, Frame
from .perception import COLORS, LABELS, SimulatedVLM, parse_description
from .rules import RULES
from .store import FrameStore

SEVERITY = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]


def hhmm(ts: str) -> str:
    return ts[11:16]


class SecurityAgent:
    def __init__(self, store=None, vlm=None, rules=RULES):
        self.store = store or FrameStore()
        self.vlm = vlm or SimulatedVLM()
        self.rules = rules
        self.memory = ContextMemory()
        self._alerted = set()
        self.logs: list[str] = []

    def process(self, frame: Frame) -> list[Alert]:
        frame.description = self.vlm.describe(frame)
        tel = frame.telemetry
        detections, alerts = [], []
        for det in parse_description(frame.description):
            visit = self.memory.update(det, tel)
            detections.append((det, visit.number))
            name = (det.key.removesuffix(" truck") if det.make == "ford f150" else det.key).title()
            self.logs.append(f"{name} spotted at {tel.zone}, {tel.ts:%H:%M}.")
            for rule in self.rules:
                if not rule.when(det, tel, visit):
                    continue
                # one alert per rule, per visit, per zone: avoids alert fatigue
                dedup = (rule.name, det.key, visit.first_seen, tel.zone)
                if dedup in self._alerted:
                    continue
                self._alerted.add(dedup)
                msg = rule.message.format(label=det.label.capitalize(), key=det.key.title(),
                                          zone=tel.zone, number=visit.number)
                alerts.append(Alert(tel.ts, frame.frame_id, rule.name, rule.severity,
                                    f"{msg}, {tel.ts:%H:%M}.", rule.action))
        self.store.add(frame, detections, alerts)
        return alerts

    def run(self, frames) -> list[Alert]:
        out = [a for f in frames for a in self.process(f)]
        self.store.commit()
        return out

    # ---- context summary -------------------------------------------------
    def summarize(self) -> str:
        frames = self.store.query()
        if not frames:
            return "No frames processed."
        vehicles = self.store.visit_counts("vehicle")
        alerts = self.store.alerts()
        v = ", ".join(f"{r['key']} ({r['visits']}x)" for r in vehicles) or "no vehicles"
        sev = Counter(a["severity"] for a in alerts)
        s = ", ".join(f"{sev[k]} {k.lower()}" for k in reversed(SEVERITY) if sev[k]) or "none"
        return (f"{len(frames)} frames from {frames[0]['ts'][:16]} to {frames[-1]['ts'][:16]}: "
                f"vehicles seen: {v}; alerts: {s}.")

    # ---- follow-up questions ---------------------------------------------
    def ask(self, question: str) -> str:
        q = question.lower()
        if "summar" in q:
            return self.summarize()
        if "alert" in q:
            rows = self.store.alerts()
            return "\n".join(f"[{a['severity']}] {a['message']} -> {a['action']}" for a in rows) or "No alerts."
        if "what objects" in q or "what was" in q:
            rows = self.store.db.execute(
                "SELECT key, COUNT(*) n FROM detections GROUP BY key ORDER BY n DESC").fetchall()
            return "Objects seen: " + (", ".join(f"{r['key']} ({r['n']} frames)" for r in rows) or "none")
        words, label, color, rows = self._match(q)
        category = "vehicle" if words & {"vehicle", "vehicles"} else None
        if "how many" in q and (category or label in LABELS["vehicle"]):
            counts = [r for r in self.store.visit_counts("vehicle")
                      if (not label or r["key"].endswith(label))
                      and (not color or r["key"].startswith(color))]
            return "; ".join(f"{r['key']}: {r['visits']} visit(s) on {r['day']}"
                             for r in counts) or "None seen."
        return "\n".join(f"#{r['id']} {hhmm(r['ts'])} {r['zone']}: {r['description']}"
                         for r in rows) or "No matching frames."

    def _match(self, q):
        words = set(re.findall(r"[a-z0-9]+", q))
        label = next((w for ws in LABELS.values() for w in ws
                      if w in words or w + "s" in words), None)
        label = {"pickup": "truck", "sedan": "car", "man": "person", "woman": "person",
                 "people": "person"}.get(label, label)
        category = "vehicle" if words & {"vehicle", "vehicles"} else None
        color = next((c for c in COLORS if c in words), None)
        zones = [r["zone"] for r in self.store.db.execute("SELECT DISTINCT zone FROM frames")]
        zone = next((z for z in zones if z in q), "main gate" if "gate" in words else None)
        times = [t.zfill(5) for t in re.findall(r"\b\d{1,2}:\d{2}\b", q)]
        start = end = None
        if len(times) >= 2:
            start, end = times[:2]
        elif times:
            if "after" in words:
                start = times[0]
            elif "before" in words:
                end = times[0]
            else:
                start = end = times[0]
        elif "midnight" in words:
            start, end = "23:00", "01:00"
        elif "night" in words:
            start, end = "22:00", "04:59"
        if label or category or color or zone or start or end:
            rows = self.store.query(label, category, color, zone, start, end)
        else:
            rows = self.store.search(q)
        return words, label, color, rows

    def frames_for(self, question: str):
        """Frames that illustrate the answer, so the UI can show pictures."""
        q = question.lower()
        if "alert" in q or "summar" in q:
            ids = {a["frame_id"] for a in self.store.alerts()}
            return [r for r in self.store.query() if r["id"] in ids]
        if "what objects" in q or "what was" in q:
            return [r for r in self.store.query() if self.store.db.execute(
                "SELECT 1 FROM detections WHERE frame_id=?", (r["id"],)).fetchone()]
        return self._match(q)[3]
