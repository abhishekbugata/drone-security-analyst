"""Frame-by-frame index: SQLite tables plus an FTS5 full-text index."""
import json
import sqlite3

from .models import Alert, Detection, Frame

SCHEMA = """
CREATE TABLE IF NOT EXISTS frames(
  id INTEGER PRIMARY KEY, ts TEXT, zone TEXT, altitude_m REAL, battery_pct REAL,
  description TEXT, image_path TEXT);
CREATE TABLE IF NOT EXISTS detections(
  frame_id INTEGER REFERENCES frames(id), category TEXT, label TEXT, color TEXT,
  make TEXT, key TEXT, actions TEXT, visit INTEGER);
CREATE TABLE IF NOT EXISTS alerts(
  frame_id INTEGER, ts TEXT, rule TEXT, severity TEXT, message TEXT, action TEXT);
CREATE INDEX IF NOT EXISTS ix_ts ON frames(ts);
CREATE INDEX IF NOT EXISTS ix_det ON detections(label, color);
CREATE INDEX IF NOT EXISTS ix_det_frame ON detections(frame_id);
CREATE VIRTUAL TABLE IF NOT EXISTS frames_fts USING fts5(description, tokenize='porter');
"""


class FrameStore:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def add(self, frame: Frame, detections: list[tuple[Detection, int]], alerts: list[Alert]):
        t = frame.telemetry
        self.db.execute("INSERT INTO frames VALUES(?,?,?,?,?,?,?)",
                        (frame.frame_id, t.ts.isoformat(), t.zone, t.altitude_m,
                         t.battery_pct, frame.description, frame.image_path))
        self.db.execute("INSERT INTO frames_fts(rowid, description) VALUES(?,?)",
                        (frame.frame_id, frame.description))
        self.db.executemany("INSERT INTO detections VALUES(?,?,?,?,?,?,?,?)",
                            [(frame.frame_id, d.category, d.label, d.color, d.make, d.key,
                              json.dumps(d.actions), n) for d, n in detections])
        self.db.executemany("INSERT INTO alerts VALUES(?,?,?,?,?,?)",
                            [(a.frame_id, a.ts.isoformat(), a.rule, a.severity, a.message,
                              a.action) for a in alerts])

    def commit(self):
        self.db.commit()

    def query(self, label=None, category=None, color=None, zone=None, start=None, end=None):
        """Frames filtered by object, place and time of day ('HH:MM', may wrap midnight)."""
        sql, args = ["SELECT DISTINCT f.* FROM frames f LEFT JOIN detections d ON d.frame_id=f.id WHERE 1=1"], []
        for col, val in (("d.label", label), ("d.category", category), ("d.color", color), ("f.zone", zone)):
            if val:
                sql.append(f"AND {col}=?")
                args.append(val)
        tod = "substr(f.ts,12,5)"
        if start and end and start > end:
            sql.append(f"AND ({tod}>=? OR {tod}<=?)")
            args += [start, end]
        else:
            if start:
                sql.append(f"AND {tod}>=?")
                args.append(start)
            if end:
                sql.append(f"AND {tod}<=?")
                args.append(end)
        sql.append("ORDER BY f.ts")
        return self.db.execute(" ".join(sql), args).fetchall()

    def search(self, text: str, limit=20):
        words = [w for w in "".join(c if c.isalnum() else " " for c in text).split()]
        if not words:
            return []
        return self.db.execute(
            "SELECT f.* FROM frames_fts JOIN frames f ON f.id=frames_fts.rowid "
            "WHERE frames_fts MATCH ? ORDER BY rank LIMIT ?",
            (" ".join(f'"{w}"' for w in words), limit)).fetchall()

    def visit_counts(self, category="vehicle"):
        return self.db.execute(
            "SELECT key, substr(f.ts,1,10) day, COUNT(DISTINCT visit) visits, COUNT(*) frames "
            "FROM detections d JOIN frames f ON f.id=d.frame_id WHERE category=? "
            "GROUP BY key, day ORDER BY day, key", (category,)).fetchall()

    def alerts(self):
        return self.db.execute("SELECT * FROM alerts ORDER BY ts").fetchall()
