# Independent runtime — setup and operation

## Requirements
Python 3.10+, a computer or server running the script, internet access, an OpenAI API project with billing configured and access to a Responses API model supporting structured JSON outputs. No third-party Python libraries. Choose the actual model ID from your API account. The plugin subscription and API billing are separate. GitHub Pages serves files; it cannot execute this Python program. A persistent server/container is optional and must be separately deployed by its owner. No hosted endpoint or worker is provisioned by this release.

Set the OPENAI_API_KEY environment variable securely in your operating system or secret manager; do not commit or paste it. The runtime uses HTTPS to the fixed OpenAI Responses endpoint with store=false; API provider retention and other data handling rules may still apply. Never include patient identifiers, secrets or confidential material in input; the local database is not encrypted, and files may be backed up. Run in a private folder with restricted permissions; delete the database and its WAL/SHM files and exports when no longer required, only when the runner is stopped. Do not upload them to the public repository.

## Example (from skills/independent-runtime/scripts)

```bash
python -m unittest -v test_runtime.py
python runtime.py init --db private/aki.db --question "Which feasible biomarkers predict AKI recovery?" --model YOUR_ACCESSIBLE_MODEL_ID --confirm-biomedical --public-data-only --max-calls 16 --max-output-tokens 1600
python runtime.py run --db private/aki.db --parallel 4 --authorize-api-cost
python runtime.py status --db private/aki.db
```

The model placeholder must be replaced with a real model ID available to the account. `init` makes no external calls; `run` requires explicit cost consent. Default 16 attempts, parallelism 4 (1–8), max output tokens 1600 per call. Input context is capped at 160,000 UTF-8 bytes per worker, and the source corpus at 32 KB. These are operational limits, not a guaranteed currency spend cap; input tokens and provider pricing also matter. Set project spending limits separately. No automatic retry. Timeout/error may still incur a charge. Running again does not repeat completed/failed tasks; interrupted tasks are marked failed. The exclusive lock prevents simultaneous runs; after a crash, remove the .lock only after verifying the previous process is stopped.

Optional `--sources corpus.json` with:
```json
[{"id":"S1","citation":"A real verified bibliographic citation","excerpt":"A relevant authorized excerpt"}]
```
Replace placeholders with real sources. IDs must be unique. The model may cite only supplied IDs in the structured evidence list; textual claims still require human verification. The runtime has no built-in web search, NCBI integration is the existing separate adapter; retrieve sources first with the NCBI research skill/script or other authorized tools. No study data analysis, simulation execution, scientific tournament scoring or actual committee approval is claimed by the standalone planning workflow.

The DB persists task records, attempts, source hash, results, model and response IDs, usage when available, and failures. `status` prints JSON; redirect to a private file if desired. No report is automatically uploaded or shared. Advisory committee readiness is not approval. Publication worker only drafts an outline when both review gates return ready; no publication is submitted. Human review remains mandatory. For changes, create a new database with revised inputs. The standalone runtime is a single-process thread-pool scheduler, not a distributed cluster, message queue, web API, or always-on service.

## Validation
Eight offline unit tests exercise parallel overlap, completed-run idempotence, ethics gate, scope gate, budget, invalid source IDs, interrupted recovery, lock protection and worker failure (parallel and resume share a test). These use mock workers. No live provider call, model-specific behavior, remote deployment or full ChatGPT execution test is asserted.
