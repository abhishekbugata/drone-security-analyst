# Testing
Run `python -m pytest -q`.

| Area | Scenarios |
|---|---|
| Logging | F150 logged at garage, 12:00 |
| Alerts | midnight person; daytime walker stays quiet; night window edges 21:59/22:00/04:59/05:00 |
| Context | dwell-based loitering; no duplicate alerts; 5 minute visit gap; repeat vehicle |
| Emergencies | smoke, climbing, water leak |
| Perception | negation, substring traps ("carpet"), colour binding |
| Index | object + time filters, wrap past midnight, stemming, punctuation-only input |
| Q&A | truck events, visit counts, object list, summary |

Scale: `python -m scripts.benchmark` (synthetic frames, text only, so it excludes VLM inference time).

Not tested: BLIP captioning, the LangChain agent, real video.
