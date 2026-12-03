# Drone Security Analyst Agent

Prototype that processes simulated drone telemetry and frames, logs objects, raises alerts, indexes every frame and answers questions.

## Setup and run
Python 3.10+ with SQLite FTS5. The core has no third-party dependencies.

    pip install -r requirements.txt
    python -m drone_agent.web                   # dashboard with images: http://localhost:8000
    python -m scripts.make_images               # redraw the illustrations

    python -m drone_agent                       # process the simulated day
    python -m drone_agent --chat                # then ask questions
    python -m drone_agent --ask "show all truck events"
    python -m drone_agent --db day.db           # persist (use a new file each run)
    python -m pytest -q
    python -m scripts.benchmark
    pip install opencv-python-headless numpy && python -m scripts.render_video

### Optional, not yet run or tested
* BLIP captioning: `pip install transformers torch pillow`, add an `"image"` path to JSONL rows, then `SecurityAgent(vlm=BlipVLM())`.
* LangChain agent: `pip install langchain langchain-anthropic`, set `ANTHROPIC_API_KEY`, then `build_llm_agent(agent).invoke({"messages":[("user","Any intruders last night?")]})`.

The frame images are drawn from the descriptions. They are illustrations, not camera footage or VLM input.

Real video and the local AI assistant (Windows on ARM): see `docs/WINDOWS_ARM_VIDEO.md`.

## Design decisions
* **Pluggable perception:** the simulated caption and a real VLM share one `describe()` method.
* **Deterministic rules:** alerts are repeatable, testable and cheap. The LLM is kept to Q&A.
* **Context memory:** visits give dwell time, repeat counts and alert de-duplication.
* **SQLite + FTS5:** structured and text search in one file with no server.

See `docs/` for the spec, diagrams and testing notes.

## Limitations
* Objects are linked by appearance (colour, make, type), so two identical vehicles merge.
* A "visit" is a sighting after a gap of more than 5 minutes, not a verified gate entry.
* The parser knows a fixed vocabulary and only simple negation.
* Context memory and alert history are in memory and reset on restart.
* The Q&A router is keyword-based.

## AI tools
The code, tests and documents were generated with Claude from the assignment brief. Add your own review and changes here.
