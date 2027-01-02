# ConversationGPT

Run the five-prompt React form locally with Docker Compose. FastAPI replies with a deterministic **Local demo** echo so you can test the complete request path without an AI account. Prompts are independent. Shared history, saved rooms and real model replies are future work.

[How requests flow](ARCHITECTURE.md) · [Contributing and review](CONTRIBUTING.md) · [Browser tests](chatgpt-frontend/README.md)

## Start the local demo

Use Docker Engine with a current Compose v2 plugin, Python 3 for the local setup helper, and a free port 3000. The first build downloads images and packages. Start in the repository root on the development branch.

```sh
git clone --branch dev https://github.com/darwin757/ConversationGPT.git
cd ConversationGPT
python3 scripts/init_local_db.py
docker compose config --quiet
docker compose up --build --wait --wait-timeout 120
docker compose ps
```

Open [127.0.0.1:3000](http://127.0.0.1:3000). All three services should be healthy. To use a different local port, set `WEB_PORT` in your shell before starting and adjust the URLs below. On Windows, use `py -3` in place of `python3`.

| Service | Role | Host access |
| --- | --- | --- |
| `web` | Nginx serves the compiled React app and proxies the three API routes on the same origin. | Loopback only |
| `api` | FastAPI validates a prompt, returns an echo and checks the database. | Compose network only |
| `db` | PostgreSQL 17 stores its cluster in the named `pgdata` volume. The demo only queries it for readiness. | Compose network only |

The setup helper generates a random password once in `.secrets/db_password`. Keep that file private and retain it with the local volume. Repeating setup preserves the password. Replacing it does not change the password already in PostgreSQL. Only the API and database mount the file. The two build contexts are restricted to `api/` and `chatgpt-frontend/`. Keep credentials outside them.

If setup rejects an existing file, stop and restore the original password for that volume. Setup rejects empty, whitespace-only, invalid UTF-8 or NUL-containing values and symbolic links. It never rewrites an existing file or changes its permissions. On POSIX the parent directory must be private (mode 0700). Verify that both containers can read the mounted file. An owner-only file bound under a different container user ID may prevent startup. Do not expose the parent directory or paste a credential into logs.

### Verify the stack

```sh
curl -fsS http://127.0.0.1:3000/healthz
curl -fsS http://127.0.0.1:3000/readyz
curl -fsS --json '{"prompt":"Hello"}' http://127.0.0.1:3000/chat
```

Expect `{"status":"ok"}`, `{"status":"ready"}` and `{"response":"Local demo: Hello"}`. The chat route rejects blank or invalid prompts with HTTP 422. It never calls an external provider. To exercise validation, send a blank string.

```sh
curl -i --json '{"prompt":"  "}' http://127.0.0.1:3000/chat
```

Expect HTTP 422 with `{"detail":"Provide a nonblank string prompt."}`. Clients should read `detail` as a string.

To check recovery on a disposable development stack, run the following commands. Liveness stays at HTTP 200 while readiness returns 503. After PostgreSQL restarts, the next successful `SELECT 1` restores readiness to 200 without restarting the API.

```sh
docker compose stop db
curl -i http://127.0.0.1:3000/healthz
curl -i http://127.0.0.1:3000/readyz
docker compose start db
curl -fsS --retry 8 --retry-delay 2 http://127.0.0.1:3000/readyz
```

### Stop the stack

```sh
docker compose down
```

This preserves the database volume. To diagnose a failed startup, inspect `docker compose ps -a` and `docker compose logs --tail=50` before shutting down. Avoid publishing logs or secret files.

## How the form works

Fill in one to five character prompts and select **Start Conversation**. The app skips empty and whitespace-only fields. Each filled slot sends one `POST /chat` request with a single `prompt` string. Two identical prompts count as two separate turns. For example, `A, A, B` produces three requests in that order. An empty submission shows guidance and sends nothing.

The fields and start button stay disabled while the app waits for each reply in turn. A failed request, a missing, non-string or blank reply, or a 60-second request timeout stops the sequence and leaves completed replies visible. There is no automatic retry. Starting a new run clears the previous replies and starts again from the first filled slot.

## Legacy development setup

The Compose stack uses FastAPI in `api/`. The earlier Flask service in `chatgpt_conversation/` remains available for compatibility tests. Both use a single JSON `prompt` and return a single JSON `response`. Both services echo valid prompts locally and return HTTP 422 for a missing, blank or non-string prompt. Neither contacts a provider or requires an API key. Use the same-origin proxy when developing the UI. Flask no longer accepts cross-origin browser requests through a permissive CORS policy. Provider integration is tracked separately in [#4](https://github.com/darwin757/ConversationGPT/issues/4).

For the legacy workflow, stop Compose first. Use Python 3.12 and Node.js 24 with npm 11. Run the services in two terminals, each starting in the repository root. The React development server proxies `/chat` to Flask on port 5000.

### Updating an older checkout

Older revisions tracked a generated Windows environment under `chatgpt_conversation/venv/`. Updating can remove those tracked files. Before pulling or switching branches, save a private dependency list with `python -m pip freeze` using the old interpreter, deactivate the environment and back up any local changes outside the repository. Recreate the environment as `.venv` below. Virtual environments are machine-specific.

### Terminal 1 · Flask

```sh
cd chatgpt_conversation
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m flask --app app run --host 127.0.0.1 --port 5000
```

On Windows PowerShell, use `py -3.12 -m venv .venv` and `.\.venv\Scripts\Activate.ps1` for creation and activation. Keep this development service local. It accepts POST requests at `http://127.0.0.1:5000/chat`.

### Terminal 2 · React

```sh
cd chatgpt-frontend
npm ci
npm start
```

Open [localhost:3000](http://localhost:3000). Stop each process with Ctrl+C.

## Pull request checks

[Dev checks](.github/workflows/dev-checks.yml) runs six jobs on pull requests into `dev`. GitHub checks the proposed merge with the base branch. Installing packages needs network access. The unit tests run offline after installation. The local stack check starts real containers. No job needs provider credentials.

### Python quality

Run the same checks as CI from the repository root in a Python 3.12 virtual environment.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pip check
python -m ruff check .
python -m unittest discover -s scripts/quality -v
python scripts/check_identifiers.py
docker compose config --format json | python scripts/check_identifiers.py --compose
python -m ruff format --check .
python -m mypy
```

In PowerShell, create the environment with `py -3.12 -m venv .venv` and activate it with `.\.venv\Scripts\Activate.ps1`. The development install includes the dependencies of both Python applications. Ruff checks source without editing it. Strict mypy checks the API, Flask app, scripts and their tests. Diagnostics include the path, line, column and error code. See [contribution guidance](CONTRIBUTING.md#check-python-code) for fixing a failure.

The two identifier commands check tracked Python files and inline Python health checks respectively. The second needs Docker Compose and works with the stack stopped. The React job runs the corresponding JavaScript and TypeScript rules with `npm run lint`. See [how to name local values](CONTRIBUTING.md#choose-descriptive-names).

Ruff and ESLint enforce a maximum cyclomatic complexity of **10 per function**, including tests. The Python quality tests and `npm run lint` exercise both sides of the limit. The CI job also lints the inline API health check. See [how to inspect scores and reproduce that check](CONTRIBUTING.md#review-function-complexity).

Ruff and ESLint also check documentation. Run the Python quality tests above and `npm run lint` in `chatgpt-frontend` to exercise missing and documented methods. The in-process FastAPI tests verify that the generated OpenAPI schema includes descriptions for all four public models. See [how to document a contract](CONTRIBUTING.md#document-public-contracts).

### Tracked files

From the repository root, run these checks after staging your changes.

```sh
python3 scripts/check_tracked.py
python3 scripts/check_architecture.py
python3 -m unittest discover -s scripts -v
```

The architecture check reads tracked Python sources from the working tree. It reports the module and line for a forbidden import or direct database call. It needs no running services. See [where dependencies belong](ARCHITECTURE.md#service-boundary).

The tracked-file check compares the Git index against project ignore rules (including virtual environments and generated output) and looks for common provider tokens and private key headers in tracked text. It prints only filenames. It does not scan history or recognize every secret. If a real secret was exposed, revoke it immediately. Remove an accidentally tracked local file with `git rm --cached -- <path>` and verify the staged diff.

A clean scan exits with code 0. Code 1 indicates a finding. Code 2 means the index could not be checked reliably, for example because a staged object is missing. Inspect the checkout and Git installation before proceeding.

### Root guides

After committing, compare your branch with the current development branch.

```sh
git fetch origin dev
python3 scripts/check_documentation.py origin/dev HEAD
```

Each PR must update all three root guides beyond whitespace. The checker also validates common relative links and Markdown heading targets using committed files. A shallow clone needs enough history to identify the merge base. See [contribution guidance](CONTRIBUTING.md) for review steps.

### FastAPI tests

From `api/`, use a fresh Python 3.12 environment. The tests exercise HTTP requests in process, inject fake probes into the readiness service and check the PostgreSQL adapter against a simulated driver. The service cancels a stalled probe after three seconds. The local echo has no database dependency.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-test.txt
python -m pip check
python -m unittest discover -v
```

### Local stack

Follow the Compose startup, verification and shutdown steps above. CI repeats those steps on a disposable runner and removes its test volume.

### Flask tests

From `chatgpt_conversation` with the virtual environment active and dependencies installed, run these checks.

```sh
python -m pip check
python -m unittest discover -v
```

The tests cover the service and `POST /chat` separately. They check exact prompt preservation, malformed input and safe errors. The Flask route tests fail on attempted DNS lookups or outbound connections. Inspect the route table separately with `python -m flask --app app routes`.

### React tests and build

From `chatgpt-frontend`, use Node 24 and run the same checks as CI.

```sh
npm ci --no-audit --no-fund
npm run lint
npm run format:check
CI=true npm run test:coverage
CI=true npm run build
```

Open `chatgpt-frontend/coverage/html/index.html` from the repository root to see missed lines and branches. The React job also uploads a `frontend-coverage-<head SHA>` artifact for 14 days. Download it from the workflow run, extract it and open `html/index.html`. The archive includes summary and detailed JSON for automated checks.

The React job requires more than 90% of executable lines and at least 85% of branch outcomes. The numbers cover the local interface suite, including startup. See the [frontend guide](chatgpt-frontend/README.md#verify-changes) for scope and failure diagnostics.

On PowerShell, set `$env:CI = 'true'` before the two npm commands instead of prefixing them with `CI=true`. The lint and formatting commands check source files without changing them. Any ESLint warning or Prettier difference fails the React job. The older Create React App dependency tree still emits installation notices. The build keeps strict CI mode enabled. After verification, `git status --short` should show only your intended changes.

### Browser tests on the running stack

Start the [local demo](#start-the-local-demo) on its own port. From the repository root, use Node 24 to install the test runner and headless Chromium and Firefox.

```sh
cd chatgpt-frontend
npm ci --no-audit --no-fund
npm exec -- playwright install --only-shell chromium firefox
npm run test:browser
```

On Linux the installation may also need system libraries. Use Playwright's `install --with-deps --only-shell chromium firefox` on a disposable runner. The tests use loopback port 3000 by default. If you changed `WEB_PORT` for Compose, set the same value in the test shell. A successful run confirms that a double click sends exactly three requests for two identical prompts and one different prompt, skipping blank fields.

Both browsers also test the form at 320 pixels wide. After a failed turn, earlier replies remain visible and long replies wrap. If the Start button lost focus while disabled, pressing Enter can restart the run as soon as the error appears. Moving to another control preserves your focus there. Restarting repeats all filled slots from the beginning.

## Contributing

Follow the [contribution guide](CONTRIBUTING.md) for branch, testing and documentation requirements. See the [architecture guide](ARCHITECTURE.md) for the request contract and failure behavior. The maintainer handles releases from `dev` into `master`.

## License

The project is licensed under the MIT License.
