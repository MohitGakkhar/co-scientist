# Deployment and operations — Co-Scientist 4.1.0

## Status and boundaries
Deployment-ready reference implementation for a single trusted operator on Linux or a Linux container. Locally tested ASGI app and mock workers; no internet-hosted service, TLS termination, live API request, penetration test, institutional compliance or browser end-to-end run established. No external service is provisioned by this package. Keep GitHub Pages as public documentation/download hosting only. Do not expose this API directly to the internet. Use an authenticated private network, loopback SSH tunnel or an independently configured TLS reverse proxy with request timeouts and rate limits. Run one process/one worker per dedicated data directory; SQLite with per-run databases is chosen to keep the initial deployment reproducible. Postgres/Redis, distributed nodes, SSO and hardened multitenancy are later work.

## Local setup (Linux, Python 3.10+)
Extract the full plugin ZIP. From its root:

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r skills/research-command-center/scripts/requirements.txt
cd skills/research-command-center/scripts
```

Generate a strong token and its SHA-256 digest privately (do not copy the token to chat or a public repo). Repeat for each user:

```sh
python -c 'import secrets,hashlib; t=secrets.token_urlsafe(32); print("Private token:",t); print("Hash:",hashlib.sha256(t.encode()).hexdigest())'
```

Use the digest in `CS_USER_TOKEN_HASHES` as a JSON mapping from user IDs to distinct 64-character lowercase hashes. Store raw access tokens privately in a password manager. User IDs are stable ownership keys; never reassign an ID to a different person. Remove/revoke a token by replacing config and restarting. Access token is not an OpenAI API key. Configure a dedicated absolute `CS_DATA_DIR` writable only by service user. Never serve that directory as static content, share it with the CLI, or commit it to GitHub. Back it up privately with the service stopped. SQLite data is unencrypted at rest; use encrypted disk, OS access restrictions and explicit retention/backup/delete procedures. No identifiers or confidential patient data. There is no deletion endpoint; operator must stop service and perform carefully scoped retention management.

```sh
export CS_USER_TOKEN_HASHES='{"investigator":"<generated SHA-256 digest>"}'
export CS_DATA_DIR="$HOME/.local/share/co-scientist-41"
export CS_MODE=fixture
uvicorn server:from_env --factory --host 127.0.0.1 --port 8000 --workers 1 --no-access-log
```

Open `http://127.0.0.1:8000` in your browser and enter the private token. Fixture outputs and tokens are synthetic; no API requests are made. Use separate data directory for fixture and live if practical. Do not use a fixture report as research. `CS_MODE=disabled` is the default and prevents submission/dispatch. Dashboard credentials stay in page memory; disconnect clears view. No cookies, CORS wildcard, persistent client tokens or model-generated HTML rendering. Admin provisions users; no public registration. Authentication protects API data, not static dashboard shell.

## Live model mode
Stop the fixture instance. Obtain an authorized API project/key and configure the secret via the host's secret manager or protected environment. Set `CS_MODE=live` and `CS_MODEL` to a model supported by the Responses API and JSON schema structured output, then set `OPENAI_API_KEY` privately. No key is packaged. Optionally set `CS_RATES_USD_PER_MILLION` to `[input_rate,output_rate]` in USD per million tokens from current provider pricing, without cache discounts. Omit rates if unknown. The rates are snapshotted at job creation. Budget cap is API attempts (1–32), output tokens (256–8000 per call), max five active jobs/user; billed dollars can differ. Provider may charge for failed/uncertain requests. API `store:false` does not promise zero provider retention. Review provider terms and data policies. Start using the same loopback command. Choose a small public-evidence biomedical test job, confirm scope/data and API cost in the dashboard, then verify actual provider response IDs, usage and provider billing before increasing limits. Do not conflate separate requests with scientific replication. No live execution is verified by the included fixture tests.

## Container option
From plugin root, build with `docker build -f skills/research-command-center/scripts/Dockerfile -t co-scientist:4.1.0 .` (Docker build not tested in the authoring environment). Create a protected env file outside repository containing the variables above; set permissions 0600. Use a dedicated named volume; container runs nonroot UID 10001. For initial use:

```sh
docker run --rm --name co-scientist --env-file /secure/cs.env \
  --mount source=cs-research,target=/data \
  -p 127.0.0.1:8000:8000 co-scientist:4.1.0
```

Container internal bind is 0.0.0.0; external port is mapped only to loopback. Never publish to all host interfaces without separate TLS, authorization and hardening. Check dependency CVEs and pin base-image digest/transitive packages before a production rollout. No autoscaling or multi-instance claims. Cloud deployment requires a user-owned server/account and authorization; GitHub Pages does not run Python.

## API
All `/api/*` endpoints require `Authorization: Bearer <private access token>`. `GET /health` returns only service status/version. `GET /api/session`; `POST /api/projects` with `title`; `GET /api/projects`; `POST /api/projects/{project_uuid}/jobs` with `question`, optional `sources` (id, citation, excerpt), `max_calls`, `max_output_tokens`, `parallel`, `confirm_biomedical:true`, `public_data_only:true`, `authorize_api_cost:true` for live; `GET /api/projects/{project_uuid}/jobs`; `GET /api/jobs/{job_uuid}`; `POST /api/jobs/{job_uuid}/pause|cancel|resume`. Project isolation returns 404 for another user's resources. Jobs and projects list most recent 100; no pagination/deletion yet. Max body 64 KB; reverse proxy should enforce connection/read limits and request rate limits. Operator may set external cost limits on API provider account. Service does not implement a cumulative per-user daily dollar cap or distributed rate limiter.

## Execution semantics and troubleshooting
Queue runs one research job per instance. Existing DAG uses 16 API roles, memory is local persistence, configured pool is up to eight slots; graph currently reaches three ready workers concurrently. Pause/cancel are cooperative: prevent new dispatch, drain in-flight requests; neither reverses billing. On process restart an exclusive OS lock prevents two owners; any interrupted running tasks are marked failed with possible charge, never retried automatically. Jobs that were running become paused, pending queued jobs of the original mode remain eligible; cancelling becomes cancelled. A paused job can resume in its original mode only. If failed or gates block work, correct inputs and create a new job with explicit authorization. Keep source provenance and verify output independently.

## Tests
From the scripts folder run `pip install -r requirements-test.txt` then `python -m unittest -v test_server.py`. From `skills/independent-runtime/scripts` run `python -m unittest -v test_runtime.py`. From `skills/ncbi-research/scripts` run `python -m unittest -v test_ncbi.py` when full package available. Server tests cover authentication, cross-user denial, pause/resume, cancellation, persisted state, limits, usage, exclusive instance lock, input validation, and basic dashboard security headers. Not an independent security audit. Production readiness additionally requires TLS, secret rotation, backup/restore, provider live smoke test, dependency scanning, load testing, monitoring and privacy review.
