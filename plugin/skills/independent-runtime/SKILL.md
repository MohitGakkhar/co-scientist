---
name: independent-runtime
description: "Use for actual external independent biomedical AI workers, bounded parallel research, persistent SQLite state, runtime setup, resume and execution audits."
---
# Co-Scientist v4 — Independent Multi-Agent System

Apply [biomedical scope and governance](../co-scientist/references/biomedical-scope.md) first. Human principal investigator retains control. Only use public or appropriately authorized de-identified material, never identifiable patient data or secrets in research inputs. Scope, scientific and ethics gates are AI advisory checks, not institutional approvals or actual human specialists.

## Choose the execution mode truthfully
- External API mode: the packaged Python runtime issues separate API requests with distinct role instructions, passes bounded dependency context and actually schedules ready tasks concurrently. Up to eight worker threads (default four). Each worker's API response ID and model usage, when returned, are stored in the SQLite audit. Separate requests do not establish statistically independent findings or replication.
- Host worker mode: if the current host explicitly provides real independent worker tools, use them under its permissions and record actual worker IDs and status.
- Sequential role mode: if neither is available or authorized, use the existing orchestration skill. Never imply that the packaged runtime has been launched just because the plugin is installed. No hidden background execution.

Read [setup and operations](references/runtime-guide.md). The CLI is in [runtime.py](scripts/runtime.py); [offline tests](scripts/test_runtime.py) use deterministic injected workers, not live AI. No automatic server provisioning, billing, external calls, publication, file transfer, or secret handling on behalf of the PI. Explicit authorization for API costs and the runtime owner's configuration are necessary. Do not ask the user to paste API keys into chat, public repositories or project records.

## Lifecycle and gates
1. Define a biomedical question, success criteria and authorized public evidence corpus. Use the existing NCBI skill for actual literature retrieval when available and record provenance; the standalone worker does not itself browse or independently retrieve sources. Supply a JSON corpus of IDs, citation strings and excerpts, or an empty list with explicit missing-evidence limitations. Distinguish supplied from verified evidence. Reject non-biomedical research.
2. Initialize a private SQLite database for each project. Record model, question, source hash, call and per-call output limits. The runner schedules 16 API roles from the existing 17-role registry; research memory is a local persisted operation. A fixed DAG coordinates scope, literature, hypothesis generation, parallel critique and clustering, ranking, refinement, methodology, parallel statistics/simulation planning, verification, both committees and final synthesis. The full existing 20-candidate/5-cycle tournament remains available in host skill mode; the external runtime runs one bounded refinement pass and must not claim additional matches/cycles. No real simulations, calculations or experiments are implied by a planning worker.
3. Check dependencies; scope and ethics/scientific dispositions block downstream work if not ready. Severe safety concerns cannot be outweighed by scientific scores. A failed or interrupted request is recorded, not silently retried. Unresolved critical limitations must appear in the report. No automatic clinical action or institutional submission.
4. Report persisted status, actual attempts, completed tasks, blocked tasks, evidence IDs, provider response metadata, limitations and committee dispositions. Resume uses the same database and skips completed tasks; interrupted tasks are marked failed without automatic retry. If revision or re-execution is required, start a new project with corrected inputs and explicit cost authorization; retain the old audit. Do not equate an API response's existence with correct scientific content.

Commands in conversation: /runtime plan, /runtime setup, /runtime status, /runtime resume. These are instructions to use supported execution tools or explain local commands, not direct tool bindings. Check actual availability. Preserve original host skill commands and research integrity standards.

## Optional v4.1 command center
For a persistent authenticated queue, dashboard, user/project isolation, cooperative control and usage monitoring use [research command center](../research-command-center/SKILL.md). Local mock tests do not prove live backend availability. The original CLI remains supported.
