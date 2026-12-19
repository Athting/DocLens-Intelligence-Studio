# Architecture

~~~mermaid
flowchart LR
  UI[Next.js studio] --> API[FastAPI]
  API --> Q[Redis and RQ]
  Q --> W[Ingestion worker]
  W --> FS[PDF and page images]
  W --> DB[Postgres and pgvector]
  API --> QA[Answer service]
  QA --> DB
  QA --> FS
  QA --> LLM[Optional vision model]
  QA --> V[Evidence verification]
  V --> API
~~~

## Data flow

Uploads are hashed and stored once. The worker renders pages, extracts text and tables, and identifies visual regions. OCR handles pages with little embedded text. Whitespace gutters and spanning regions determine text reading order. Table grids retain cell spans, combined headers and links between compatible tables near page boundaries.

Retrieval combines lexical scoring with local hashed vectors. PostgreSQL stores vectors through pgvector and SQLite uses JSON. The application ranks candidates in memory. Linked table continuations are included in the evidence.

The answer service selects evidence, reads visual crops, produces structured drafts, calculates supported arithmetic and checks support. Summaries draw from multiple pages. Question sets are extracted, answered and checked individually. Source boxes and page numbers let readers inspect evidence in the studio.

## Trade-offs

- Page images and bounding boxes enable direct navigation and require disk space.
- Visual transcription is performed on demand and cached where applicable.
- Model verification adds latency and provider cost.
- Local mode works without credentials and has narrower reasoning capabilities.
- SQLite and threads simplify development. Compose uses a shared database and worker queue.

## Persistence

Documents store status and file hashes. Pages store text and types. Elements store boxes, table data and vectors. Queries store answers, tool events, latency and estimated token costs. Configured token prices determine cost estimates.
