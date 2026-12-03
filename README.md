# Co-Scientist v4.1.0

Biomedical research assistant by Dr. Mohit Gakkhar. This repository hosts the website, complete GitHub distribution, and public source copy of the 19 research skills.

- [Website](https://mohitgakkhar.github.io/co-scientist/)
- [Download plugin ZIP](https://mohitgakkhar.github.io/co-scientist/downloads/Co-Scientist-v4.1.0.zip)
- [Source](plugin/)
- [Support](https://mohitgakkhar.github.io/co-scientist/support.html)
- [Privacy policy](https://mohitgakkhar.github.io/co-scientist/privacy.html)
- [Terms of service](https://mohitgakkhar.github.io/co-scientist/terms.html)

## Installation and execution

Extract the ZIP into a directory; the package contains both manifests at the archive root and the skills folder. Use a compatible plugin/skills host according to its own documented installation requirements. GitHub Pages is static hosting: it neither supplies an AI model nor executes the Python scripts. The private ChatGPT installation and directory visibility are unchanged. This is not an approved public ChatGPT plugin listing.

## NCBI adapter

The adapter and offline fixture tests are under `plugin/skills/ncbi-research/scripts/`. From that directory run `python -m unittest -v test_ncbi.py`. Live retrieval needs network access and appropriate runtime configuration. Never enter patient identifiers or secret keys in public issues or commits. Offline tests passed locally; live NCBI and full host installation are unverified.

## Distribution notes

The hosted package contains 45 files. All 19 skills are copied from the verified current release; public manifest metadata is sanitized and the PNG logo is a smaller web-optimized derivative of the original artwork. No open-source license has been selected; public availability does not by itself grant unrestricted redistribution rights. Intended research assistance only, not autonomous clinical advice or institutional ethics approval.

## Version 4.1.0 multi-agent update

Three dedicated skills: multi-agent orchestration, scientific committee and ethics committee. The role registry defines 17 roles; at most 12 active perspectives per stage by default. Actual independent workers require host support. All original skills remain. Package structure checked; end-to-end runtime not tested.

## Independent runtime (4.1.0)

See [runtime guide](plugin/skills/independent-runtime/references/runtime-guide.md). Python 3.10+, OpenAI API credentials and a compatible model required; API charges may apply. Up to eight concurrent workers, SQLite persistence, explicit call budget and advisory gates. Run `python -m unittest -v test_runtime.py` in `plugin/skills/independent-runtime/scripts`. Eight mock-worker tests passed. No remote backend is deployed; actual model calls remain unverified. Keep keys, research inputs and databases out of GitHub.

## Research Command Center (4.1.0)

See [deployment guide](plugin/skills/research-command-center/references/deployment.md). The optional FastAPI backend includes token-authenticated user projects, SQLite queue, cooperative pause/cancel/resume, dashboard and recorded usage. One service process and one active job per instance; the existing worker DAG controls concurrency. Live mode needs operator-managed API credentials and explicit cost authorization. Local fixture tests: 14/14 server + 8/8 runtime. Docker build, live API calls and hosted deployment not verified. Keep tokens, credentials and databases private.
