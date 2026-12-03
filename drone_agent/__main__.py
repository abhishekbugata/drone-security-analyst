import argparse

from .agent import SecurityAgent
from .simulate import DEFAULT, load_frames
from .store import FrameStore


def main():
    p = argparse.ArgumentParser(prog="drone_agent", description="Drone Security Analyst Agent")
    p.add_argument("--data", default=DEFAULT)
    p.add_argument("--db", default=":memory:", help="SQLite path (must be new)")
    p.add_argument("--ask", action="append", default=[], help="follow-up question")
    p.add_argument("--chat", action="store_true")
    args = p.parse_args()

    agent = SecurityAgent(FrameStore(args.db))
    for frame in load_frames(args.data):
        seen = len(agent.logs)
        alerts = agent.process(frame)
        t = frame.telemetry
        print(f"\nFrame {frame.frame_id} | {t.ts:%H:%M} | {t.zone} | {t.altitude_m:.0f} m | "
              f"batt {t.battery_pct:.0f}%\n  caption: {frame.description}")
        for line in agent.logs[seen:]:
            print(f"  LOG   {line}")
        for a in alerts:
            print(f"  ALERT [{a.severity}] {a.message}  Action: {a.action}")
    agent.store.commit()
    print(f"\nSUMMARY: {agent.summarize()}")
    for q in args.ask:
        print(f"\nQ: {q}\n{agent.ask(q)}")
    while args.chat:
        try:
            q = input("\nask> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if q in ("exit", "quit"):
            break
        if q:
            print(agent.ask(q))


if __name__ == "__main__":
    main()
