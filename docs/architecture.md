# Architecture

```mermaid
flowchart LR
  T[data_edit CSV tables] --> B[build_json_from_tables.py]
  B --> J[data/long_march_events.json]
  B --> V[data/variant_groups.json]
  J --> M[Route map]
  J --> U[Digital museum]
  J --> A[Local admin / preview]
  A -->|export events.csv / subjects.csv| T
  T --> C[build_cited_details.py]
  C --> R[data/references.json]
  R --> D[build_references_md.py]
  D --> E[REFERENCES.md]
  P[research_private candidate material] --> X[Extraction/import tools]
  X --> T
  S[museum-immersive.html static scroll]
```

`museum-immersive.html` is a static narrative scroll: it is not generated from
the tables and does not read the JSON dataset. The admin page is a preview
editor; its canonical output is CSV rows for `data_edit/`, never a replacement
for the generated `data/long_march_events.json`.

## Evidence boundary

```mermaid
flowchart TB
  RAW[Raw third-party extraction] -->|private only| C[Candidate clues]
  C -->|rewrite + source ids + certainty| TABLE[Canonical tables]
  TABLE --> PUB[Public generated JSON]
  AUTH[Independent source review] --> TABLE

  IMG[External image] --> PROV[image page + credit + license]
  PROV --> PUB
```

The compiler guarantees reproducibility and reference integrity. It does not itself establish historical truth, copyright clearance, or exact geographic precision.
