---

name: code-flow-doc 
description: Analyzes feature-level code flow across imports, schemas, and state boundaries before adding high-signal, LLM-context-ready documentation to functions, methods, contracts, and critical code blocks without altering or deleting any executable code. Use after incremental integrations, PR reviews, or when documenting Python (MCP servers, FastAPI, agentic pipelines) and JS/TS (Node, React, Next.js, Angular) repositories.

---

# Code Flow Documentation Skill (`code-flow-doc`)

Write accurate, feature-aware documentation that helps both human engineers and coding LLMs build instant mental models for debugging, code review, and feature enhancement.

## Purpose

The `code-flow-doc` skill helps developers and coding LLMs maintain clear, accurate, feature-aware documentation across growing repositories. Before writing a single comment, it traces the full feature slice—imports, schemas, policies, and storage/state boundaries—so every docstring and inline comment explains real invariants, side effects, and failure modes instead of narrating syntax. It is strictly documentation-only and never modifies or deletes executable code.

## Discovery & Analysis Workflow

Whenever this skill is invoked, execute the following workflow in order before editing any file:

1. **Discover the Feature Slice:**

   * Read the target file(s) completely.
   * Follow direct imports and sibling boundary files to verify real behavior rather than guessing:
     * **Python / MCP / API:** schemas/models (e.g., `schemas.py`), policy/auth helpers (e.g., `policies.py`), DB/storage layer (e.g., `db.py`), and tool/route registrations.
     * **Agentic / Orchestration:** state models, node functions, tool bindings, checkpointers, retry policies, and untrusted-data boundaries.
     * **JS / TS / React / Next.js / Angular:** DTOs/types, API clients, hooks/services, state stores, route guards, and server/client boundaries.
   * If a referenced dependency is unavailable, note it explicitly instead of inventing behavior.

2. **Build a Feature Flow Packet:**

   * Synthesize a concise internal model covering:
     * **Feature Role & Entrypoints:** Where the file sits in the lifecycle and what calls it.
     * **State & Side Effects:** Tables, stores, caches, files, or external APIs read vs. mutated (including preview/dry-run paths).
     * **Guards & Ordering Invariants:** Auth/RBAC rules, distinct-actor checks, hash/integrity bindings, optimistic locking/versions, idempotency replay keys, fault-injection hooks, and untrusted-input flags.
     * **Error & Retry Contract:** Expected error codes/shapes, short-circuit conditions, and retry safety.
     * **Cross-File Coupling:** Paired schemas, hashes, or callers that must stay in sync on future edits.
     * **Suspected Gaps / Defects:** Any implicit assumption or missing guard found in code (e.g., unchecked `None`/null dereference) to report separately rather than fix or document away.

3. **Map Documentation Scope:**

   * **MUST document:**
     * **Module / file header** (2–4 lines): Feature responsibility, key tables/contracts touched, and primary collaborators.
     * **All functions, methods, hooks, handlers, and data contracts:** Exported/public APIs, internal helpers (concise), Pydantic models, TS interfaces/types, Zod schemas, and state models (focusing on non-obvious fields like trust flags, version formats, fault hooks, and status lifecycles).
     * **Critical inline code blocks:** Auth/RBAC or separation-of-duties checks, idempotency replay checks, hash/integrity bindings, optimistic concurrency/version locking, atomic multi-step commits, cache invalidation, retries, race guards, non-obvious regex/math, and untrusted-data/prompt boundaries.
   * **DO NOT over-document:**
     * Trivial getters/setters, pass-through re-exports, boilerplate UI wrappers, self-explanatory assignments, loop counters, or line-by-line syntax narration.

## Output Modes & Intent Recognition

Adapt your behavior based on the user's request:

### Mode 1: Dry-Run Flow Packet (Chat Only)

* **Trigger:** User asks to analyze/plan documentation first, or asks for a dry run without requesting file edits.
* **Format:**
  * **Flow Packet Summary:** 3–5 concise bullets mapping the feature flow, state/side effects, and key invariants.
  * **Documentation Plan:** List of functions, contracts, and critical inline blocks that will be documented.
  * **Audit & Needs Verification:** Any suspected defects, missing guards, or unverified cross-file assumptions with exact file and function names.
  * **Constraint:** Do **not** create or modify any workspace files.

### Mode 2: Apply Documentation In Place

* **Trigger:** User specifies target file(s) to document or approves a Mode 1 plan.
* **Action:** Insert documentation directly into the target file(s) following the **Execution Guidelines** below, then provide a brief chat summary containing:
  1. **Flow Packet Summary:** 3–5 bullets describing the feature flow traced.
  2. **Files Updated:** Which files were updated and what categories were added (module header, functions, contracts, inline guards).
  3. **Zero-Code-Change Confirmation:** Explicit confirmation that no executable code, signatures, imports, or behavior were modified or deleted.
  4. **Audit & Needs Verification:** Any suspected bugs, missing guards, or unverified cross-file assumptions discovered while reading.

## Execution Guidelines

* **Absolute Zero-Code-Mutation Rule:** Never modify, refactor, rename, reorder, or reformat any executable code, imports, signatures, type annotations, literals, SQL, or control flow. Never delete existing comments, `TODO`s, `FIXME`s, or license headers. Only **insert** documentation.
* **LLM-Context-First Content:** Every function/method docstring should include only verified, applicable details:
  * One-line summary and flow/phase position (e.g., prepare → commit → status).
  * Non-obvious `Args` / `Returns` constraints and formats.
  * Exact `Side Effects` (tables/stores/APIs read vs. mutated, or read-only/preview-only).
  * `Invariants` / guard ordering (e.g., idempotency before mutation, hash before commit).
  * `Errors` (returned error codes/shapes or raised exceptions).
  * Sync/extension note when paired schemas, hashes, or callers must stay aligned.
* **Language & Stack Adapters:**
  * **Python (MCP servers, FastAPI, pipelines):** Use Google-style docstrings (`"""..."""`) beneath `def` / `class` with concise `Args:`, `Returns:`, `Side Effects:`, `Invariants:`, and `Errors:` sections, plus short `#` comments above high-risk blocks.
  * **TypeScript / JavaScript (Node, React, Next.js, Angular):** Use TSDoc/JSDoc (`/** ... */`) with purposeful `@param`, `@returns`, `@throws`, and `@remarks` tags. For React/UI, document state mutations, effect cleanup/triggers, server/client boundaries, and API coupling—not JSX layout.
  * **Agentic / Orchestration:** Explicitly note state keys read/written, tool/MCP side effects, checkpoint/retry safety, and untrusted-content/prompt-injection boundaries.
* **Anti-Hallucination Discipline:** Never claim a function validates a condition or raises an error unless you verified the exact path in the source code. Report suspected bugs separately in **Audit & Needs Verification** instead of fixing or hiding them in docstrings.
* **Repo Style Consistency:** Match existing line length, quote style, and docstring conventions whenever a repository already defines them.

## Recommended Invocation Template

For the most consistent results, invoke this skill with:

```text
Use skill `code-flow-doc`.
- Target files to document: <path1>, <path2>
- Context files to read first: <schemas, policies, db, types, router>
- Mode: <dry-run flow packet | apply docs in place>
- Constraints: Zero code changes or deletions; document every function/method and only high-signal inline blocks.
```