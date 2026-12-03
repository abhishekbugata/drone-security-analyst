# Drone Security Analyst Agent

Analyses drone video and telemetry, logs objects, raises alerts, indexes every frame and answers questions.

## Setup (Windows)
Install Ollama and Python 3.12 (x64, also on Windows on ARM), then in the project folder:

    ollama pull qwen2.5vl:3b
    ollama pull llama3.2:3b
    py -3.12 -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    pip install -r requirements-optional.txt

## Run
    python -m scripts.process_video video.mp4 --start 19:02 --every 5 --max-frames 12
    python -m drone_agent.web --data data/video.jsonl     # http://127.0.0.1:8000
    python -m drone_agent.llm_agent data/video.jsonl      # LangChain agent
    python -m drone_agent                                 # simulated day, no model needed
    python -m pytest -q
    python -m scripts.benchmark
    python -m scripts.make_report                         # needs: pip install reportlab

## Design
* Vision model captions sampled frames; zone, time, altitude and battery are simulated.
* Context memory tracks visits for loitering, repeat vehicles and alert de-duplication.
* Fixed rules raise alerts, so behaviour is testable.
* SQLite + FTS5 indexes every frame.
* A local LLM answers follow-ups from the log; a LangChain agent offers tool calling.

Diagrams, feature spec and testing notes are in `docs/`.

## Limitations
Frames are sampled; alerts depend on caption accuracy; similar objects can merge; state resets on restart;
dashboard search is keyword-based; captioning is far slower than real time on CPU.
The images in `data/images` are drawn illustrations for the simulated day.

## AI tools
Claude generated the code, tests and documentation drafts from the assignment brief and guided setup and troubleshooting.
Environment setup, video input, execution and demonstration were done by the author.
