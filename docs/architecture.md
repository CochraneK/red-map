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

## Frontend module boundaries

Pages remain plain browser scripts with no build step. Two small IIFE modules
load before the page scripts that consume them:

- `js/shared.js` exposes `window.RedMap` — HTML escaping, text setters, safe
  external-URL checks and locale number formatting. `app.js`, `museum.js`,
  `explore.js` and `admin/admin.js` use it instead of keeping private copies.
- `js/map-state.js` exposes `window.RedMapState` — the core-scope predicate,
  the event filter predicate and `relaxFiltersForEvent()`, which is the single
  place where query, hash and place-search entry points relax filters for a
  target event.

`js/shell.js` and `js/scroll.js` remain shell/narrative scripts and do not load
these modules. `museum-immersive.html` stays static and does not load them.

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
