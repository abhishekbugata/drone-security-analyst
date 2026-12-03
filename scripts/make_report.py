"""Build docs/report.pdf (needs reportlab). Run from the repo root."""
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, Image, Preformatted, SimpleDocTemplate

from drone_agent.agent import SecurityAgent
from drone_agent.simulate import load_frames

st = getSampleStyleSheet()
story = [Paragraph("Drone Security Analyst Agent: Report", st["Title"])]


def h(t):
    story.append(Paragraph(t, st["Heading2"]))


def p(*ts):
    story.extend(Paragraph(t, st["BodyText"]) for t in ts)


agent = SecurityAgent()
alerts = agent.run(load_frames())

h("1. Approach")
p("A streaming pipeline: telemetry and frame, then perception, context memory, rule engine, SQLite index, and question answering. "
  "It gives property owners automated monitoring, actionable alerts and searchable history.")
h("2. Assumptions")
p("The data is a hand-written, simulated 16-frame day. Frames are text descriptions, as the brief allows. "
  "Night is 22:00 to 05:00; loitering is 120 s in one zone or an explicit caption; a gap over 5 minutes starts a new visit. "
  "The server shed and back fence are restricted.")
h("3. Choices and reasoning")
p("<b>Vision model:</b> Qwen2.5-VL 3B served locally by Ollama (design choice, not benchmarked). It follows a prompt and writes captions the parser can index; it is free and keeps footage on the machine. CLIP only scores given labels, and BLIP captions cannot be steered as readily. Video is sampled every few seconds. TODO: add your own caption examples and errors.",
  "<b>Rules rather than an LLM for alerts:</b> repeatable, testable, low latency, and no per-frame cost.",
  "<b>SQLite with FTS5:</b> filters by time, object and zone plus text search, with no server. A vector index would add semantic search.",
  "<b>Assistant:</b> a local Llama 3.2 3B chat grounded in the indexed log, with recent-turn memory, plus a LangChain tool-calling agent over the same index. Neither has been run with a real model by the author of this draft; TODO: record results. Captions are treated as untrusted data.")
h("4. Results on the simulated day")
p(agent.summarize())
story.append(Preformatted("\n".join(f"[{a.severity}] {a.message}" for a in alerts), st["Code"]))
p("Example question: how many times was the blue truck here?")
story.append(Preformatted(agent.ask("how many times was the blue truck here?"), st["Code"]))
p("Recommendations are the fixed action attached to each rule, for example: " + alerts[-1].action + ".")
p("Illustrations drawn from the frame descriptions (not camera footage):")
for n in (1, 7, 14):
    story.append(Image(f"data/images/frame_{n:02d}.png", width=300, height=187))
p("A web dashboard shows the matching images and alerts for each live question.")
h("5. Validation and scale")
p("Automated tests cover logging, alert boundaries, context, emergencies, false positives, indexing and Q&A (see docs/TESTING.md). "
  "They check behaviour on authored text and do not measure vision accuracy. Benchmark on synthetic text frames, excluding VLM inference:")
story.append(Preformatted(open("docs/benchmark.txt").read().replace(" | ", "\n    "), st["Code"]))
h("6. Limitations and future work")
p("Appearance-based identity can merge similar vehicles; the vocabulary is fixed; memory resets on restart; no real footage was evaluated.",
  "With more time: object detector with tracking, licence-plate reading, evaluation of a VLM on labelled aerial footage, "
  "embedding search, per-property rule configuration, persistent state and notification delivery.")
h("7. Use of AI tools")
p("Claude generated the architecture, code, simulated data, tests and this draft report from the assignment brief. "
  "Candidate to add: what you reviewed, changed and learned, and your prior experience with VLMs and LangChain.")
h("8. Videos")
p("To be added: links to voice-over screen recordings.")
SimpleDocTemplate("docs/report.pdf").build(story)
