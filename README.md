# myDoc

[![CI](https://github.com/aawan2805/mydoc/actions/workflows/ci.yml/badge.svg)](https://github.com/aawan2805/mydoc/actions/workflows/ci.yml)

Ask questions about your own documents and get an answer with the passages it came from.

myDoc is a retrieval-augmented generation (RAG) app for personal paperwork such as contracts, insurance policies and warranties. The language models run in a local [Ollama](https://ollama.com) container, so your documents and questions are never sent to an external AI service.

![myDoc answering when a car insurance policy expires, with the source passage below the answer](docs/images/mydoc.png)

*The documents in the screenshot are made up. The interface and the answers are in Spanish.*

## Features

- Upload PDF, TXT and Markdown files of up to 20 MB, and follow their progress while they are processed.
- Ask a question in plain language. Each answer lists the documents and passages used, with a similarity score.
- If no passage is close enough to the question, the app says it can't help and doesn't call the language model.
- Uploading the same file twice is detected by its contents, even if the name has changed.
- Processing resumes where it stopped if the worker crashes. To retry a failed document, upload it again.

## How it works

```mermaid
flowchart LR
    web["Web<br/>React"] -->|/api| api["API<br/>FastAPI"]
    api -->|original files| files[("File storage")]
    api -->|queues a job| redis[("Redis")]
    redis --> worker["Worker<br/>Celery"]
    files --> worker
    worker -->|chunks and vectors| db[("PostgreSQL<br/>pgvector")]
    api -->|vector search| db
    worker -->|embeddings| ollama["Ollama<br/>container"]
    api -->|embeddings and answers| ollama
```

**When you upload a document**, the API validates and stores it, queues a job and replies straight away with `202 Accepted`. The worker extracts the text, splits it into chunks of up to 1,500 characters and saves an embedding for each one.

**When you ask a question**, the API turns it into an embedding and finds the closest chunks by cosine distance. It then passes them to the language model, with instructions to answer only from those passages.

### Tech stack

| Part | Built with |
| --- | --- |
| API | Python 3.13, FastAPI, SQLAlchemy (async), Alembic |
| Background jobs | Celery, Redis |
| Database and vector search | PostgreSQL 17, pgvector (HNSW index) |
| Models | Ollama with `embeddinggemma:300m` and `llama3.2:3b` |
| Web | React, TypeScript, Vite, Tailwind CSS, TanStack Query |
| Tests and CI | pytest, Vitest, GitHub Actions |

## Getting started

You need [Docker](https://docs.docker.com/get-docker/) with Docker Compose and about 3 GB of free disk space for the models. No GPU is needed: the Ollama container runs on the CPU, so an answer can take several seconds.

1. Clone the repository and create your settings file:

   ```bash
   git clone https://github.com/aawan2805/mydoc.git
   cd mydoc
   cp .env.example .env
   ```

2. Start everything. The first time, the `ollama-init` service downloads the two models (about 3 GB) and the API and worker wait until it finishes. Later starts reuse them from a Docker volume. Database migrations are applied automatically.

   ```bash
   docker compose up --build
   ```

3. Open <http://localhost:5173>, upload a document and ask about it once it shows **Listo** (ready).

> [!NOTE]
> Ollama's port isn't published on your computer, because Ollama has no login. Only the API and the worker can reach it, over Docker's internal network. To manage it, run commands inside its container:
>
> ```bash
> docker compose exec ollama ollama list   # downloaded models
> docker compose exec ollama ollama ps     # models loaded in memory
> ```

## API

Interactive documentation is at <http://localhost:8000/docs> while the app is running.

| Method | Path | What it does |
| --- | --- | --- |
| `POST` | `/documents` | Uploads a file and queues it for processing |
| `GET` | `/documents` | Lists the latest documents with their status and progress |
| `GET` | `/documents/{id}` | Returns one document |
| `POST` | `/ask` | Answers a question and returns its sources |
| `GET` | `/health` | Checks the database and the pgvector extension |

```bash
curl -F "file=@contract.pdf" http://localhost:8000/documents

curl http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "¿Cuánto pago de alquiler?"}'
```

## Configuration

Settings are read from `.env`. These are the ones you are most likely to change:

| Variable | Default | Purpose |
| --- | --- | --- |
| `LLM_MODEL` | `llama3.2:3b` | Ollama model that writes the answers. A new one is downloaded on the next start |
| `LLM_TIMEOUT` | `120` | Seconds to wait for an answer |
| `LLM_NUM_PREDICT` | `150` | Maximum length of an answer, in tokens |
| `SEARCH_K` | `4` | Maximum number of chunks given to the model |
| `MAX_DISTANCE` | `0.6` | Cosine distance a chunk must be under to be used. Lower is stricter |
| `MAX_UPLOAD_MB` | `20` | Upload size limit |

The full list is in [`app/config.py`](app/config.py). Changing `EMBEDDING_MODEL` means processing every document again, and a database migration if the new model doesn't produce 768 dimensions.

## Tests

The API tests run against a real PostgreSQL database, separate from your data, and use fakes for Ollama and Celery. You need [uv](https://docs.astral.sh/uv/) and Node.js 22.

```bash
# API
docker compose up -d db
uv run pytest

# Web
cd web
npm ci
npm run lint
npm test
npm run build
```

GitHub Actions runs the same checks on every pull request.

## Project structure

```text
app/
  api/          HTTP endpoints and error responses
  processing/   text extraction, chunking, embeddings and answers
  models.py     database tables
  worker.py     Celery configuration
migrations/     Alembic migrations
tests/          API and chunking tests
web/            React app
```

## Limitations

- There is no login. Run it on your own computer and don't expose it to the internet.
- Scanned PDFs fail to process because they contain images, not text.
- Small models make mistakes. Check important details in the passages shown with the answer.

## Roadmap

- [x] Run Ollama inside Docker Compose, so there is nothing to install separately
- [ ] Measure answer quality with a fixed set of questions
- [ ] Read scanned PDFs with OCR
- [ ] Deploy to AWS
