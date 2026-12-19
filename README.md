# DocLens

DocLens is a document intelligence studio for exploring PDFs with cited answers, visual evidence and an inspectable tool trace. It includes a sample document and a 26-question evaluation suite.

![Illustrated DocLens walkthrough](docs/walkthrough.gif)

## Start with Docker

1. Copy `.env.example` to `.env`. Set `GEMINI_API_KEY` to enable Gemini vision and reasoning. Create a key in [Google AI Studio](https://aistudio.google.com/api-keys).
2. Run `docker compose up --build`.
3. Open [DocLens](http://localhost:3000) or [API documentation](http://localhost:8000/docs).
4. Select **Try sample document**, wait for Ready, then open it. Ask a question and select a source chip to highlight the supporting region.
5. Open **Analytics**, select the sample document and run the evaluation.

The stack includes Next.js, FastAPI, PostgreSQL with pgvector, Redis and an RQ ingestion worker. Data persists in Docker volumes.

## Local development

Use Python 3.11+ and Node.js 20+. Install Tesseract and put it on PATH for scanned PDFs.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r backend/requirements.txt
Set-Location backend
..\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
~~~

In a second terminal:

~~~powershell
Set-Location frontend
npm install
npm run dev
~~~

The local backend uses SQLite, disk storage and background threads by default. Environment variables must be set in the backend process for local development; Compose reads `.env` automatically. The frontend proxies API calls to port 8000.

## API

Upload a PDF:

~~~bash
curl -F "file=@report.pdf" http://localhost:8000/v1/documents
~~~

Poll `GET /v1/documents/{id}` until ready, then ask:

~~~bash
curl -X POST http://localhost:8000/v1/documents/ID/ask -H "Content-Type: application/json" -d '{"question":"Which region had the highest revenue?"}'
~~~

Other routes include `GET /v1/documents`, `GET /v1/documents/{id}/pages/{n}`, `GET /v1/documents/{id}/pages/{n}/image`, `POST /v1/documents/{id}/ask/stream`, `GET /v1/queries/{id}/trace`, `GET /v1/metrics`, `POST /v1/eval/run` and `GET /healthz`. Page numbers start at one. Bounding boxes are normalized to the page.

## How it works

The ingestion worker renders pages, extracts text and table cells, runs OCR on scans, records visual regions and indexes elements. The answer service retrieves relevant elements, reads visual crops when a model is configured, performs supported calculations through a restricted arithmetic parser, and checks evidence before returning sources. Repeated uploads and questions use cached results.

Without a model key, local mode supports structured table lookups, labelled bar charts and conservative passage retrieval. General visual reasoning requires a model key. Gemini calls send retrieved document content and visual crops to Google.

The example configuration assumes the Gemini free tier for cost display. Set `GEMINI_FREE_TIER=false` to estimate paid usage using the configured token prices. This setting does not control billing. Check your Google project billing status and [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing) before use. Free tier content may be used to improve Google products.

To use another provider, set `MODEL_PROVIDER=openai`, `OPENAI_API_KEY`, `MODEL_NAME` and the matching token prices in `.env`.

See [architecture](docs/architecture.md), [evaluation](docs/evaluation.md) and [limitations](docs/limitations.md).

## Updated extraction and evaluation

Use **Reprocess** beside an existing document to apply the latest layout and table extraction. The PDF is retained. Reprocessing replaces extracted pages and saved answers.

The isolated evaluation covers 24 questions across three additional PDFs, plus the 26-question demo. Run the commands in [evaluation](docs/evaluation.md) to reproduce the local and optional Gemini visual results.
