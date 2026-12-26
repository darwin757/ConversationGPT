# ConversationGPT

A React interface sends character prompts to a Flask service and displays replies in order. The current prototype sends prompts independently. Shared conversations are planned.

**Current limits:** You can run both services and test the route without an API key. Live replies are unavailable while the legacy provider code is being replaced in [#4](https://github.com/darwin757/ConversationGPT/issues/4). Do not put credentials in the source.

## How the form works

Fill in one to five character prompts and select **Start Conversation**. The app skips empty and whitespace-only fields. Each filled slot sends one `POST /chat` request with a single `prompt` string. Two identical prompts count as two separate turns. For example, `A, A, B` produces three requests in that order. An empty submission shows guidance and sends nothing.

The fields and start button stay disabled while the app waits for each reply in turn. A failed request, a missing reply or a 60-second request timeout stops the sequence and leaves completed replies visible. There is no automatic retry. Starting a new run clears the previous replies and starts again from the first filled slot.

## Local setup

Use Python 3.12 and Node.js 24 with npm 11. Run the services in two terminals, each starting in the repository root.

### New checkout

```sh
git clone --branch dev https://github.com/darwin757/ConversationGPT.git
cd ConversationGPT
```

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

[Dev checks](.github/workflows/dev-checks.yml) runs three jobs on pull requests into `dev`. GitHub checks the proposed merge with the base branch. Installing packages needs network access. The tests use stubs and need no provider credentials.

### Tracked files

From the repository root, run these checks after staging your changes.

```sh
python3 scripts/check_tracked.py
python3 -m unittest discover -s scripts -v
```

This checks the Git index against project ignore rules (including virtual environments and generated output) and looks for common provider tokens and private key headers in tracked text. It prints only filenames. It does not scan history or recognize every secret. If a real secret was exposed, revoke it immediately. Remove an accidentally tracked local file with `git rm --cached -- <path>` and verify the staged diff.

### Flask tests

From `chatgpt_conversation` with the virtual environment active and dependencies installed, run these checks.

```sh
python -m pip check
python -m unittest discover -v
```

The smoke test exercises `POST /chat` and verifies the JSON response. Inspect the route table separately with `python -m flask --app app routes`.

### React tests and build

From `chatgpt-frontend`, use Node 24 and run the same checks as CI.

```sh
npm ci --no-audit --no-fund
CI=true npm test -- --watchAll=false --runInBand
CI=true npm run build
```

On PowerShell, set `$env:CI = 'true'` before the two npm commands instead of prefixing them with `CI=true`. The current Create React App dependencies can emit deprecation, Babel and Browserslist warnings. The build keeps strict CI mode enabled. After verification, `git status --short` should show only your intended changes.

## Contributing

Start with a GitHub issue. Create a feature branch from the latest `dev`, add tests for the change and open a pull request targeting `dev` with the issue number and verification results. The maintainer handles releases from `dev` into `master`.

## License

The project is licensed under the MIT License.
