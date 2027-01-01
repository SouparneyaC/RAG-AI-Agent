# RAG AI Agent

Upload a text PDF or Markdown file and ask a question. Each retrieved passage has a number and a source location. The app runs on your computer and uses the OpenAI API for embeddings and answers.

**Try it with lecture notes.** Upload a PDF about Python and ask “What does `int(-2.8)` return, and why?” The app searches the indexed passages for related explanations, then sends the closest matches to the language model. This is **retrieval-augmented generation (RAG)**.

[Quick start](#quick-start) · [How it works](#how-it-works) · [Troubleshooting](#troubleshooting) · [Tests](#tests) · [License](#credits-and-license)

> **Before uploading** — Use documents you have permission to process. Extracted text and questions go to OpenAI. Local files, database records and workflow history can contain sensitive content. This is a single-user development app with no authentication. Keep its services on a trusted machine.

## How it works

```mermaid
flowchart LR
    UI[Streamlit] -->|Upload or ask| IN[Inngest]
    IN -->|Run workflow| API[FastAPI]
    API -->|PDF or Markdown| L[Document readers and splitter]
    L -->|Passages| E[OpenAI embeddings]
    API -->|Question| E
    E -->|Store or search vectors| Q[(Qdrant)]
    Q -->|Matching passages| API
    API -->|Question and passages| GPT[GPT-4o-mini via Inngest]
    GPT -->|Answer| IN
    IN -->|Run result| UI
```

**Indexing** starts when you click **Index document**. The [readers](document_readers.py) extract PDF pages or UTF-8 Markdown sections. LlamaIndex splits long blocks into passages of up to 1,000 tokens with a target overlap of 200 tokens. Each passage inherits its block’s [typed location](custom_type.py). OpenAI's `text-embedding-3-large` represents each passage as 3,072 numbers. Qdrant stores those vectors with the passage text, source identifier and location in the `docs` collection.

**Answering** happens when you click **Ask**. The app embeds the question, searches by cosine similarity and sends the best matching passages to `gpt-4o-mini`. The model is instructed to say when the passages lack an answer. Check important claims against the original document. The model is asked to cite passages by number. These references are not automatically verified.

| Tool | Role in this project | Where to look |
| --- | --- | --- |
| [Streamlit](https://streamlit.io/) | Displays the upload form, collects questions and polls for results | [front_end.py](front_end.py) |
| [Inngest](https://www.inngest.com/) | Routes events, tracks steps and retries failed work | [main.py](main.py) |
| [FastAPI](https://fastapi.tiangolo.com/) and Uvicorn | Serve the endpoint Inngest calls to execute Python workflows | [main.py](main.py) |
| [LlamaIndex](https://www.llamaindex.ai/) | Reads PDFs and splits text into searchable passages | [data_loader.py](data_loader.py) |
| [OpenAI](https://platform.openai.com/) | Creates embeddings and generates answers from retrieved text | [data_loader.py](data_loader.py) and [main.py](main.py) |
| [Qdrant](https://qdrant.tech/) | Persists vectors and finds semantically similar passages | [vector_db.py](vector_db.py) |
| [Pydantic](https://docs.pydantic.dev/) | Validates the data passed between the workflows and UI | [custom_type.py](custom_type.py) |
| [uv](https://docs.astral.sh/uv/) and [Docker](https://docs.docker.com/get-started/) | Install locked Python dependencies and run the database locally | [pyproject.toml](pyproject.toml) and [uv.lock](uv.lock) |

## Quick start

These commands use a macOS or Linux shell. Install Git, uv, Docker and Node.js with npm and npx. Start Docker and have an [OpenAI API key](https://platform.openai.com/api-keys) with available API credit. Uploads and questions can incur charges.

### 1. Get the project

```bash
git clone https://github.com/SouparneyaC/RAG-AI-Agent.git
cd RAG-AI-Agent
uv sync --locked --python 3.13
```

Create a file named `.env` beside `main.py`. Replace the placeholder with your own key. Keep this file out of Git.

```dotenv
OPENAI_API_KEY=replace_with_your_key
```

### Preview locations offline

After installing dependencies, run this from the repository root. It needs no API key, database or Inngest server and never uploads your file.

```bash
uv run --locked python document_readers.py README.md
```

You should see a line containing `RAG AI Agent > Quick start > Preview locations offline`. Try your own PDF or Markdown file in place of `README.md`. Blank PDF pages count toward page numbering but produce no searchable text. Scans still need OCR.

### 2. Start Qdrant

Run this once in the project directory. The local folder keeps the index across container restarts.

```bash
mkdir -p qdrant_storage
docker run -d --name rag-qdrant \
  -p 127.0.0.1:6333:6333 \
  -v "$PWD/qdrant_storage:/qdrant/storage" \
  qdrant/qdrant:v1.21.0
```

On later starts, use `docker start rag-qdrant`. If a compatible Qdrant instance is already listening on port 6333, you can use it instead. The app shares its `docs` collection.

### 3. Start the app

Open three terminals in the project directory. Keep all three running.

**Terminal 1 — FastAPI**

```bash
uv run --locked uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

**Terminal 2 — Inngest development server**

```bash
npx --yes inngest-cli@1.60.0 dev -u http://127.0.0.1:8000/api/inngest --no-discovery
```

Check [Inngest Functions](http://127.0.0.1:8288/functions) for **RAG: Ingest PDF** and **RAG: Query PDF**.

**Terminal 3 — Streamlit**

```bash
uv run --locked streamlit run front_end.py --server.address=127.0.0.1
```

### 4. Ask your first question

1. Open [Streamlit](http://127.0.0.1:8501) and choose a short PDF with selectable text.
2. Click **Index document** and wait for the indexed passage count.
3. Ask a specific question about the text. Start with 3 chunks and click **Ask**.
4. Check the sources below the answer. You can ask another question without uploading the file again.

To stop the app, press Ctrl+C in each terminal and run `docker stop rag-qdrant`.

## Understanding the results

- **How many chunks to retrieve** sets `top_k`, the maximum number of matching passages sent to the model. The default is 5. More passages can add context and cost. Even 20 passages may miss parts of a long paper.
- **Search covers all indexed documents.** Selecting a file does not narrow a query to that file. A general question like “What is this paper about?” can retrieve passages from another document. Include the title and a specific concept to improve relevance.
- **Retrieved passages** lists each passage sent to the model, in order. PDF pages are one-based physical pages, with printed labels when available. Markdown locations show the heading path and the start line of the section, which can contain multiple passages. Older records show only a filename until you re-index the original unchanged file.
- **Storage** is separate from the browser session. The UI saves files in `uploads/` and uses the filename as the source ID. Choose unique filenames to avoid overwriting uploads or mixing versions. Removing an uploaded file does not remove its indexed passages.

## Inspect a workflow

Open [Inngest Runs](http://127.0.0.1:8288/runs) and select a query. Inspect **search** to see the passages the model received, then **generate-answer** to see its response. This helps distinguish a poor search match from an inaccurate answer.

To test retrieval without Streamlit, select **RAG: Query PDF** in Inngest, click **Invoke** and paste this into the data field after indexing a relevant PDF.

```json
{
  "question": "How does Python convert a float to an integer?",
  "top_k": 3
}
```

The existing event names support both formats. `rag/query_pdf_ai` returns `answers`, `sources` (distinct documents), `num_contexts` and `locations` (in passage order). `rag/ingest_pdf` accepts a `document_path` accessible to the backend or the original `pdf_path` and an optional `source_id`. It returns `ingested`, the number of indexed chunks.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| No functions in Inngest | Check the [FastAPI registration endpoint](http://127.0.0.1:8000/api/inngest) and the URL in Terminal 2. |
| Upload indexed zero passages | Try selecting text in the PDF. Image-only scans need OCR before upload. |
| A run takes a long time | Open Inngest Runs and check failed attempts before submitting again. The UI stops waiting after about two minutes. The workflow may still be running. |
| OpenAI returns 429 | Read the error details to distinguish exhausted credit from a temporary rate limit. |
| Database connection fails | Check `docker ps` and the [Qdrant dashboard](http://127.0.0.1:6333/dashboard). Look for `docs` after the first successful ingestion. |

## Tests

Run the [workflow tests](benchmarks/application_tests/test_rag.py) and [location tests](benchmarks/application_tests/test_locations.py) from the project directory. It uses temporary PDFs, in-memory Qdrant and simulated external calls. No API key or running server is required.

```bash
uv run --locked python -m unittest -v
```

Contributions are welcome. Open a pull request describing the change and how you tested it. Keep API keys, uploaded files and local database files out of commits.

## Credits and license

Developed by Souparneya Chakrabarti following [Tech With Tim's RAG tutorial](https://www.youtube.com/watch?v=AUQJ9eeP-Ls). Portions are adapted from the [tutorial repository](https://github.com/techwithtim/ProductionGradeRAGPythonApp) and redistributed with permission.

The author's original contributions are available under the [MIT License](LICENSE). This permission does not extend to third-party code, dependencies or uploaded documents. Their respective terms apply.

## Parsing benchmarks

The [benchmarks folder](benchmarks/README.md) contains the application tests, parsing experiments, public-safe aggregate results and reproduction instructions.
