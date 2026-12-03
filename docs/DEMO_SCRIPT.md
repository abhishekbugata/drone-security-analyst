# Recording guide (say it in your own words)
1. Problem and architecture: show docs/ARCHITECTURE.md.
2. Processing and alerts: `python -m drone_agent`; explain frames 1, 4, 10, 14.
3. Context and Q&A: `python -m drone_agent --chat`: "show all truck events", "how many times was the blue truck here?", "What objects were in the video?", "summarize".
4. Tests: `python -m pytest -v`.
5. Scale: `python -m scripts.benchmark`; say that VLM time is excluded.
6. Innovation and limits: visit memory, alert de-duplication, what is not yet real.
