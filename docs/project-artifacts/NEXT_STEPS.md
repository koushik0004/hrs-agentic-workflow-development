# Next Steps

## Current objective

Verify the existing governance test suite and Docker Compose stack.

## Next recommended task

1. **Run Governance Test Suite** (`Proposed`)
   - Command: `make smoke-test-governance` (`uv run pytest tests/test_governance.py -v`)
   - Acceptance: All governance and contract tests pass; update `PROJECT_PROGRESS.md` to `DONE — verified`.

## Prioritized backlog

2. **Verify End-to-End Docker Stack** (`Proposed`)
   - Command: `make app-start` and `make smoke-test-mcp`
   - Acceptance: `db-seed`, `mcp` (`/health`), `langfuse`, and `app` containers start cleanly and respond.
