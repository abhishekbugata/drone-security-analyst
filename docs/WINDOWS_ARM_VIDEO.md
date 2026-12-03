# Windows on ARM: real video + AI assistant

## Install (once)
1. Ollama for Windows from https://ollama.com/download
2. Python 3.12, **Windows installer (64-bit)**, i.e. x64, not ARM64, from python.org. It runs under emulation and has ready-made packages. Tick "Add to PATH".
3. In a new Command Prompt: `ollama pull qwen2.5vl:3b` and `ollama pull llama3.2:3b` (several GB).
4. In the project folder:

       py -3.12 -m venv .venv
       .venv\Scripts\activate
       pip install -r requirements.txt

   If `py -3.12` picks an ARM64 Python, use the full path of the x64 python.exe instead.

Low on memory or too slow? `ollama pull moondream`, then `set DRONE_VLM=moondream`.

## Run
1. Put a 30-90 second video you are allowed to use in the project folder as `video.mp4`
   (film your own gate or driveway with a person and a vehicle, with their permission).
2. `python -m scripts.process_video video.mp4 --zone "main gate" --start 00:01 --every 3`
3. `python -m drone_agent.web --data data/video.jsonl` and open http://localhost:8000
4. LangChain agent: `pip install -r requirements-optional.txt`, then `python -m drone_agent.llm_agent data/video.jsonl`

## Demo video, about 5 minutes
Win+Alt+R (Game Bar) records one window only, so use Clipchamp's screen recorder or OBS to capture
the whole screen with your microphone. Process the video once before recording as a backup.

| Scene | Show | Say |
|---|---|---|
| 1 | your input video | the problem and who it helps |
| 2 | docs/ARCHITECTURE.md | video, VLM, context, rules, index, assistant |
| 3 | process_video running | captions, telemetry (simulated), alerts and actions |
| 4 | dashboard | frame images, "show all truck events", "show alerts" |
| 5 | assistant box | "what happened?", "when was that?", "what should I do?" |
| 6 | LangChain terminal | which tool the agent chose |
| 7 | `python -m scripts.benchmark`, `python -m pytest -v` | scale (text only, no VLM time), tests |
| 8 | one wrong caption | limits and next steps |

Pause the recording during long waits and say that you did. Check every caption against the video;
report mistakes honestly.

## Known limits
Frames are sampled, so brief events can be missed. The keyword rules read the model's caption,
so a wrong caption gives a wrong or missing alert. The model may rephrase colours or objects.
