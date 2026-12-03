# Step-by-step guide

## A. Run it (Windows, Mac or Linux)
1. Install Python 3.10 or newer and Git. On Windows tick "Add Python to PATH".
2. Unzip `drone-analyst.zip` and open a terminal inside the `drone-analyst` folder.
3. Create an environment: `python -m venv .venv`
   * Windows: `.venv\Scripts\activate`
   * Mac/Linux: `source .venv/bin/activate` (use `python3` if `python` is missing)
4. `pip install -r requirements.txt`
5. `python -m pytest -q` (all tests should pass)
6. `python -m drone_agent.web`, then open http://localhost:8000

## B. Live queries to try
show all truck events / how many times was the blue truck here? / person at midnight / show alerts /
red car / smoke / what objects were in the video? / summarize the video

The matcher is keyword-based, so stick to objects, colours, zones and times such as "after 17:00".

## C. Add your own images
1. Use photos you took yourself or whose licence allows reuse. Save as `data/images/gate1.jpg`.
2. Add one line to `data/day.jsonl` with a new frame number:
   `{"frame": 17, "time": "2026-12-02T23:50:00", "zone": "main gate", "description": "Person walking at the main gate", "image": "data/images/gate1.jpg"}`
3. Restart the web server.

Do not run `make_images` afterwards: it repoints every row to a drawing.
Tests that count frames are written for the 16-frame day and will fail if you edit it. Keep a copy of the original.

## D. Real vision model and LangChain (do this: it matters for the score)
1. `pip install -r requirements-optional.txt` (large download)
2. Create `try_blip.py` in the project folder, then run `python try_blip.py`:

       from drone_agent.perception import BlipVLM
       from drone_agent.simulate import load_frames
       vlm = BlipVLM()
       for f in load_frames():
           print(f.frame_id, "| written:", f.description, "| BLIP:", vlm.describe(f))

   Use real photos. Put the comparison, including mistakes, in your report.
3. For LangChain, set `ANTHROPIC_API_KEY` (paid API), then create and run `try_agent.py`:

       from drone_agent.agent import SecurityAgent
       from drone_agent.llm_agent import build_llm_agent
       from drone_agent.simulate import load_frames
       a = SecurityAgent(); a.run(load_frames())
       r = build_llm_agent(a).invoke({"messages": [("user", "Any intruders last night?")]})
       print(r["messages"][-1].content)

   Never commit the key.

## E. GitHub (required)
1. On github.com: New repository, name `drone-security-analyst`, choose **Private**, add no files.
2. In the project folder:

       git init
       git add .
       git commit -m "Drone security analyst prototype"
       git branch -M main
       git remote add origin https://github.com/YOUR_USERNAME/drone-security-analyst.git
       git push -u origin main

3. Repository Settings > Collaborators > Add people > `assignments@flytbase.com`.
4. Do not add the assignment PDF (it is confidential).

## F. Deploy online (optional: the brief does not ask for it)
On a Python host such as Render, create a web service from your repo with
build command `pip install -r requirements.txt` and start command
`python -m drone_agent.web --host 0.0.0.0 --port $PORT`.
The page has no login, so anyone with the link can see it. Check the host's current free-tier terms. Not tested here.

## G. Videos (voice-over is mandatory)
Record with OBS Studio (any system), or Cmd+Shift+5 on Mac (turn the microphone on). Do a 10 second sound test first.

| Video | Show | Explain |
|---|---|---|
| 1. Processing (2 min) | `python -m drone_agent` | frames, telemetry, logs, alerts |
| 2. Dashboard (2 min) | live queries with images | indexing and follow-ups |
| 3. Context (2 min) | blue truck visits, summary, recommended actions | memory, loitering, de-duplication |
| 4. Scale and tests (1 min) | `python -m scripts.benchmark`, `python -m pytest -v` | numbers exclude VLM time |
| 5. Innovation and limits (1 min) | architecture diagram, BLIP results if run | what is simulated, what is next |

Upload to Google Drive, share as "Anyone with the link: Viewer", and test the links in a private window.

## H. Bonus points
* Video summary: ask "summarize the video". It is a template sentence, so describe it that way.
* Follow-up questions: ask "what objects were in the video?". Each question is independent; it does not remember the previous one.

## I. Report and sending
1. Edit sections 7 and 8 in `scripts/make_report.py`; add BLIP/LangChain results only if you ran them.
2. `pip install reportlab`, then `python -m scripts.make_report`
3. Email the PDF, repo link and video links as the assignment invitation instructs.

## J. Improving your chances
No guide can guarantee an offer. What helps: run the real model, be open about what is simulated,
make one change yourself (for example a new rule plus its test), and be ready to explain
why BLIP over CLIP, why rules over an LLM for alerts, why SQLite, and how it would scale.
