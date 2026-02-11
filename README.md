# devx-pert

**Ask your codebase anything** — A RAG-powered agent that can search and reason about your codebase using natural language.

## Overview

devx-pert indexes Python repositories into a vector database (ChromaDB), then exposes an LLM agent that can query that index via a `search_code` tool. The agent uses LangGraph to orchestrate tool calls and maintain conversation context.

## What's Built

### Indexer (`indexer.py`)

- **Crawls** a directory (default: `/devx/repos`) for Python files using manual pre-filtering
- **Excludes** `.venv`, `venv`, `site-packages`, `.git`, `__pycache__`, `node_modules`
- **Parses** files with `LanguageParser` to extract structural chunks (classes, functions)
- **Splits** with `RecursiveCharacterTextSplitter` (chunk_size=2000, chunk_overlap=200)
- **Stores** embeddings in ChromaDB via `HttpClient` (for sidecar/remote Chroma)
- **Preserves metadata** for precise retrieval: `source` (absolute path), `start_line`, `content_type`
- **Statistics helper** prints chunk distribution (total, avg size, std dev, chunks at max limit) before upload

### Agent (`agent.py`)

- **LangGraph** workflow with `agent` and `tools` nodes
- **`search_code` tool** — embeds a query, retrieves top-k chunks from ChromaDB, returns formatted snippets with file path and line info
- **ToolNode** handles the tool-call loop (agent → tools → agent) until the model is satisfied
- **MemorySaver** checkpointer for conversation persistence across turns
- **MessagesState** for correct message ordering (avoids OpenAI 400 on tool message sequencing)

## Architecture

```
  ┌─────────────────┐                   ┌─────────────────┐
  │   indexer.py    │                   │   agent.py      │
  │  (crawl, parse, │     indexes       │  (LLM + search  │
  │   split, embed) │───────────┐       │   tool)         │
  └─────────────────┘           │       └────────┬────────┘
                                │                │ queries
                                │                │
                                ▼                ▼
                    ┌──────────────────────────────┐
                    │         ChromaDB             │
                    │  (vectors + metadata)        │
                    └──────────────────────────────┘
```

Indexer writes embeddings to ChromaDB. Agent reads from ChromaDB via the `search_code` tool.

## Setup

1. **Install dependencies** (uv):
   ```bash
   uv sync
   ```

2. **Configure `.env`**:
   ```
   OPENAI_API_KEY=your_key_here
   CHROMA_HOST=chroma
   CHROMA_PORT=8000
   ```

3. **Ensure ChromaDB is running** (e.g. sidecar container at `CHROMA_HOST`).

## Usage

**Index repositories:**
```bash
uv run python indexer.py /devx/repos
# or a specific repo:
uv run python indexer.py /devx/repos/devx-pert
```

**Run the agent:**
```bash
uv run python agent.py
```

Example queries:
- "Explain the logic inside the index_repositories function"
- "How does the indexer handle file exclusions?"
- "Where is the statistics helper defined?"

## Planned

- [ ] **Write Tool** — Allow the agent to propose or apply code changes to files it finds
- [ ] **Multi-agent** — Separate search agent and review agent for more complex workflows
