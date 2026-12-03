"""Render the simulated day as a captioned MP4 (a visual aid, not real footage)."""
import cv2
import numpy as np

from drone_agent.agent import SecurityAgent
from drone_agent.simulate import load_frames

agent = SecurityAgent()
out = cv2.VideoWriter("demo.mp4", cv2.VideoWriter_fourcc(*"mp4v"), 1, (1280, 720))
for f in load_frames():
    alerts = agent.process(f)
    img = np.full((720, 1280, 3), 30, np.uint8)
    if f.image_path:
        img[300:700, 40:680] = cv2.imread(f.image_path)
    t = f.telemetry
    lines = [(f"SIMULATED FEED  frame {f.frame_id}  {t.ts:%H:%M}  {t.zone}  {t.altitude_m:.0f} m", (180, 180, 180)),
             (f.description, (255, 255, 255))]
    lines += [(f"[{a.severity}] {a.message}", (60, 60, 255)) for a in alerts]
    for i, (text, color) in enumerate(lines):
        cv2.putText(img, text, (40, 80 + 70 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2)
    for _ in range(3):
        out.write(img)
out.release()
print("wrote demo.mp4")
