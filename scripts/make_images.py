"""Draw one illustration per simulated frame into data/images/. Needs pillow."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from drone_agent.perception import parse_description

ROOT = Path(__file__).resolve().parent.parent
RGB = {"blue": (40, 100, 220), "red": (210, 50, 50), "white": (235, 235, 235), "black": (25, 25, 30)}


def vehicle(d, x, y, det):
    c = RGB.get(det.color, (140, 140, 150))
    d.rounded_rectangle((x, y + 40, x + 220, y + 100), 12, fill=c, outline="black", width=3)
    cab = (x + 130, y, x + 205, y + 45) if det.label == "truck" else (x + 45, y + 5, x + 175, y + 45)
    d.rounded_rectangle(cab, 10, fill=c, outline="black", width=3)
    d.rectangle((cab[0] + 12, cab[1] + 8, cab[2] - 12, cab[3] - 8), fill=(170, 215, 240))
    for wx in (x + 25, x + 155):
        d.ellipse((wx, y + 80, wx + 42, y + 122), fill=(20, 20, 20), outline=(190, 190, 190), width=5)


def person(d, x, y):
    k = (255, 190, 60)
    d.ellipse((x + 15, y, x + 55, y + 40), fill=k)
    for line in ((35, 40, 35, 110), (35, 55, 5, 85), (35, 55, 65, 85), (35, 110, 12, 165), (35, 110, 58, 165)):
        d.line((x + line[0], y + line[1], x + line[2], y + line[3]), fill=k, width=11)


def draw(row):
    hour = int(row["time"][11:13])
    night = hour >= 19 or hour < 6
    img = Image.new("RGB", (640, 400), (18, 24, 52) if night else (150, 200, 240))
    d = ImageDraw.Draw(img)
    d.ellipse((560, 30, 600, 70), fill=(225, 225, 200) if night else (255, 220, 60))
    d.rectangle((0, 230, 640, 400), fill=(45, 55, 50) if night else (120, 150, 100))
    zone = row["zone"]
    if "gate" in zone:
        for x in range(420, 621, 25):
            d.line((x, 120, x, 260), fill=(70, 70, 75), width=6)
        d.line((420, 140, 620, 140), fill=(70, 70, 75), width=8)
    elif zone in ("garage", "server shed"):
        d.rectangle((400, 110, 620, 260), fill=(125, 105, 95))
        d.polygon([(390, 110), (510, 60), (630, 110)], fill=(90, 60, 55))
        d.rectangle((440, 160, 580, 260), fill=(80, 80, 85))
    elif "fence" in zone:
        for x in range(10, 640, 40):
            d.rectangle((x, 160, x + 14, 260), fill=(130, 95, 60))
        d.line((0, 190, 640, 190), fill=(130, 95, 60), width=10)
    x = 40
    for det in parse_description(row["description"]):
        if det.category == "vehicle":
            vehicle(d, x, 210, det)
            x += 240
        elif det.category == "person":
            person(d, x + 40, 90 if "climbing" in det.actions else 180)
            x += 130
        elif det.category == "animal":
            d.ellipse((x, 270, x + 100, 320), fill=(165, 110, 60))
            d.ellipse((x + 80, 245, x + 125, 290), fill=(165, 110, 60))
            for leg in (10, 30, 65, 85):
                d.line((x + leg, 310, x + leg, 350), fill=(165, 110, 60), width=10)
            x += 150
        elif det.label == "smoke":
            for i in range(6):
                d.ellipse((430 + i * 12, 110 - i * 20, 500 + i * 18, 170 - i * 18), fill=(150 + i * 10,) * 3)
        elif det.label == "broken fence":
            d.rectangle((250, 155, 390, 262), fill=(45, 55, 50))
            d.line((260, 240, 380, 285), fill=(160, 115, 70), width=16)
    d.rectangle((0, 0, 640, 26), fill="black")
    d.rectangle((0, 368, 640, 400), fill="black")
    font = ImageFont.load_default(16)
    d.text((8, 4), f"SIMULATED  |  {row['time'][11:16]}  |  {zone.upper()}", fill="white", font=font)
    d.text((8, 374), row["description"], fill="white", font=font)
    return img


def main():
    data = ROOT / "data" / "day.jsonl"
    (ROOT / "data" / "images").mkdir(exist_ok=True)
    rows = [json.loads(s) for s in data.read_text().splitlines() if s.strip()]
    for row in rows:
        row["image"] = f"data/images/frame_{row['frame']:02d}.png"
        draw(row).save(ROOT / row["image"])
    data.write_text("".join(json.dumps(r) + "\n" for r in rows))
    print(f"drew {len(rows)} images")


if __name__ == "__main__":
    main()
