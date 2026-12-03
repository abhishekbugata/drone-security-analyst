# Architecture

```mermaid
flowchart LR
  T[Telemetry] --> F[Frame stream]
  V[Video frame or text] --> F
  F --> P[Perception: VLM caption + parser]
  P --> C[Context memory: visits, dwell]
  C --> R[Rule engine]
  P --> S[(SQLite + FTS5)]
  C --> S
  R --> S
  R --> A[Alerts + actions]
  S --> Q[Q&A: router or LangChain agent]
```

## Alert decision flow
```mermaid
flowchart TD
  D[Detection] --> M{Seen within 5 min?}
  M -- yes --> E[Extend visit, update dwell]
  M -- no --> N[New visit, count + 1]
  E --> R[Evaluate every rule]
  N --> R
  R --> K{Already alerted for this visit and zone?}
  K -- no --> A[Emit alert]
  K -- yes --> X[Suppress]
```
