# Roadmap

Features ordered by practicality—foundational and high-impact first.

---

## Phase 1: Foundation

| Feature | Description |
|---------|-------------|
| **Incremental indexing** | Re-index only changed files (e.g. via git diff). Avoids full re-runs on every index. |
| **Configurable exclude patterns** | User-defined include/exclude rules. Move hardcoded `.venv`, etc. into config. |
| **Filter by path** | "Search only in `src/auth/`". Narrow results by directory. |
| **Filter by type** | "Functions only" or "Classes only". Filter by `content_type` metadata. |

---

## Phase 2: Broader Utility

| Feature | Description |
|---------|-------------|
| **Multi-language indexing** | TypeScript, Go, Rust, etc.—not just Python. |
| **Doc/README indexing** | Index README, architecture docs, RFCs. |
| **Symbol search** | "Where is `AuthService` defined?" / "Who calls `validate_user`?" |

---

## Phase 3: UX (VS Code / Cursor Extension)

| Feature | Description |
|---------|-------------|
| **Chat panel** | Sidebar or chat view to ask questions about the codebase. |
| **Codebase navigation** | Browse repo structure—file tree, symbol outline, or search-driven navigation. |
| **View files** | Open files from search results or agent responses. Preview before opening. |
| **Clickable citations** | Click a snippet → jump to file:line in editor. |
| **Streaming responses** | Stream agent answers token-by-token. |
| **Index status** | Status bar or indicator: "Indexed" / "Indexing…" / "Not indexed". |
| **Architecture overview** | "Summarize the high-level structure of this repo." |
| **Onboarding mode** | "Explain this codebase to a new developer." |

---

## Phase 4: Agent Capabilities

| Feature | Description |
|---------|-------------|
| **Write Tool** | Propose or apply code changes. Agent can edit files. |
| **Refactor suggestions** | "Suggest a refactor for this function." |
| **Documentation generation** | "Generate docstrings for this module." |
| **Test suggestions** | "Suggest unit tests for this." |
| **Bug detection** | "Find potential bugs in this area." |
| **Migration help** | "How do I migrate from library X to Y?" |

---

## Phase 5: Deeper Understanding

| Feature | Description |
|---------|-------------|
| **Dependency graph** | "What depends on this module?" |
| **Call graph** | "What calls this function?" |
| **Watch mode** | Re-index on file save. |
| **"Related code" sidebar** | Show related snippets when viewing a file. |

---

## Phase 6: Collaboration

| Feature | Description |
|---------|-------------|
| **PR-aware** | "Explain the changes in this PR." Index diff. |
| **Multi-agent** | Separate search agent and review agent. |
| **Shared indices** | Team-wide index for a repo. |
| **Code review support** | "Review this PR" / "Suggestions for this diff." |
