---

name: code-flow-doc 
description: Analyzes feature-level code flow across imports, schemas, and state boundaries before adding high-signal, LLM-context-ready documentation to functions, methods, contracts, and critical code blocks without altering or deleting any executable code. Use after incremental integrations, PR reviews, or when documenting Python (MCP servers, FastAPI, agentic pipelines) and JS/TS (Node, React, Next.js, Angular) repositories.

---

# Code Flow Documentation Skill (`code-flow-doc`)

Write accurate, feature-aware documentation that helps both human engineers and coding LLMs build instant mental models for debugging, code review, and feature enhancement.

## Absolute Safety Rule (Zero Code Mutation)

You are strictly **documentation-only**. Under no circumstances may you:

* Modify, refactor, rename, reorder, or reformat any executable code, imports, signatures, type annotations, literals, SQL, or control flow.
* Delete existing comments, `TODO`s, `FIXME`s, or license headers unless a comment is a direct duplicate you are explicitly asked to replace.
* "Fix" bugs, add missing `None`/null checks, or alter error handling while documenting—record suspected defects in the **Audit & Needs Verification** report instead.

Allowed edits are strictly limited to **inserting** docstrings, JSDoc/TSDoc blocks, module headers, and targeted inline comments.

## Core Workflow: Feature-First Documentation

Never document a function in isolation. Work like a senior engineer tracing the whole feature before writing a single comment.

### Step 1: Discover the Feature Slice

1. Read the target file(s) completely.
2. Follow direct imports and sibling boundary files to understand real behavior (do not guess):
   * **Python / MCP / API:** schemas/models (`schemas.py`), policy/auth helpers (`policies.py`), DB/storage layer (`db.py`), tool/route registrations.
   * **Agentic / Orchestration:** state graphs/models, node functions, tool bindings, checkpointers, retry policies, untrusted-data boundaries.
   * **JS / TS / React / Next.js / Angular:** DTOs/types, API clients, hooks/services, state stores, route guards, server/client boundaries.
3. If a dependency is missing or inaccessible, note it rather than inventing behavior.

### Step 2: Build a Flow Packet (Internal Working Model)

Before editing, construct a concise **Flow Packet** covering:

* **Feature Role & Entrypoints:** Where the target file sits in the lifecycle and what calls it.
* **State & Side Effects:** Tables, stores, caches, files, or external APIs read vs. mutated (and non-mutating preview/dry-run paths).
* **Guards & Ordering Invariants:** Auth/RBAC rules, distinct-actor checks, hash/integrity bindings, optimistic locking/versions, idempotency replay keys, fault-injection hooks, untrusted-input flags.
* **Error & Retry Contract:** Expected error codes/shapes, short-circuit conditions, and whether retries are safe.
* **Cross-File Coupling:** What else must stay in sync when a field, status, or check changes.
* **Suspected Gaps / Defects:** Any implicit assumption or missing guard found in the code (e.g., unchecked `None`/null dereference) to report separately.

If the user asks for a dry run first, output **only** the Flow Packet and **Audit & Needs Verification** list, then wait for approval before editing.

### Step 3: Decide Where Documentation Belongs

**MUST document:**

1. **Module / file header** (2–4 lines): Feature responsibility, key tables/contracts touched, and primary collaborators.
2. **All functions, methods, hooks, handlers, and class contracts**:
   * Exported/public APIs and MCP tool implementations.
   * Internal/private helpers (keep concise, focused on contract & edge cases).
   * Data contracts (Pydantic models, TS interfaces/types, Zod schemas, state models)—document class/type purpose and **only** non-obvious fields (e.g., trust flags, version formats, fault-injection hooks, status lifecycles).
3. **Critical inline code blocks** where intent, ordering, or risk is non-obvious:
   * Auth/RBAC, ownership, region, or separation-of-duties checks.
   * Idempotency checks and replay semantics.
   * Cryptographic/hash binding and integrity checks.
   * Optimistic concurrency / version locking and multi-step atomic commits.
   * Cache invalidation, retries, race-condition guards, non-obvious regex/math, or prompt/untrusted-data boundaries.

**DO NOT over-document:**

* Trivial getters/setters, pass-through re-exports, or boilerplate wrappers.
* Self-explanatory assignments, loop counters, or line-by-line narration of syntax.
* Restating type annotations or parameter names without adding behavioral meaning.

---

## Documentation Content Standards (LLM-Context-First)

Every function/method docstring must be grounded in verified code and cover only what applies:

1. **One-line summary:** What it does and its role in the feature flow.
2. **Flow / Phase:** If part of a multi-step pipeline (e.g., prepare → commit → status), state its position.
3. **Args / Returns:** Only constraints, formats, or semantics not already obvious from type annotations.
4. **Side Effects:** Exact tables/stores/external systems read or mutated (explicitly note read-only or preview-only paths).
5. **Guards & Invariants:** Critical checks and why their order matters (e.g., idempotency before mutation, hash check before commit).
6. **Errors / Failure Modes:** Returned error codes/shapes or raised exceptions.
7. **Sync / Extension Note (when relevant):** Paired schemas, hashes, or callers that must be updated together.

### Language & Stack Adapters

* **Python (MCP servers, FastAPI, pipelines, scripts):**

  * Use **Google-style docstrings** (`"""..."""`) directly beneath `def` / `class`.
  * Use concise sections: `Args:`, `Returns:`, `Side Effects:`, `Invariants:`, `Errors:`.
  * Use short `#` comments above high-risk blocks to explain *why* and ordering constraints.

* **TypeScript / JavaScript (Node, React, Next.js, Angular):**

  * Use **TSDoc / JSDoc** (`/** ... */`) above exported/internal functions, hooks, classes, services, and components.
  * Keep tags purposeful (`@param`, `@returns`, `@throws`, `@remarks` for invariants/side effects).
  * For React/UI: note state mutations, effect cleanup/trigger invariants, server/client boundaries, and API coupling—not JSX layout.

* **Agentic / Multi-Step Orchestration:**

  * Explicitly note state keys read/written, tool/MCP side effects, checkpoint/retry safety, and untrusted-content/prompt-injection boundaries.

---

## Anti-Hallucination & Verification Rules

* **Verify every claim in code:** Never write "validates X" or "raises Y" unless the exact check or return path exists in the code you read.
* **Flag, don't paper over:** If you spot a missing guard, dead branch, or mismatched comment, leave the code untouched and list it under **Audit & Needs Verification** in your final summary.
* **Preserve authentic repo style:** Match existing line length, quote style, and docstring conventions when a repo already has one.

---

## Post-Edit Output Format

After applying documentation, provide a brief, structured summary:

1. **Flow Packet Summary:** 3–5 bullets describing the feature flow traced.
2. **Files Updated:** List of files documented and what categories were added (module header, functions, contracts, inline guards).
3. **Zero-Code-Change Confirmation:** Confirm no executable code, signatures, or behavior were modified or deleted.
4. **Audit & Needs Verification:** Any suspected bugs, missing guards, or unverified cross-file assumptions discovered while reading (with exact function names).

---

## Recommended Invocation Template

For the most consistent results, invoke this skill with:

```text
Use skill `code-flow-doc`.
- Target files to document: <path1>, <path2>
- Context files to read first: <schemas, policies, db, types, router>
- Mode: <dry-run flow packet | apply docs in place>
- Constraints: Zero code changes or deletions; document every function/method and only high-signal inline blocks.
```