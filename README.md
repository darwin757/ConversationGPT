# ConversationGPT

A React interface sends character prompts to a Flask service and displays replies in order. The current prototype sends prompts independently. Shared conversations are planned.

**Current limits:** You can run both services and test the route without an API key. Live replies are unavailable while the legacy provider code is being replaced in [#4](https://github.com/darwin757/ConversationGPT/issues/4). Do not put credentials in the source. Avoid live requests until repeated and empty prompts are handled in [#2](https://github.com/darwin757/ConversationGPT/issues/2).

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

On Windows PowerShell, use `py -3.12 -m venv .venv` and `.\\.venv\\Scripts\\Activate.ps1` for creation and activation. Keep this development service local. It accepts POST requests at `http://127.0.0.1:5000/chat`.

### Terminal 2 · React

```sh
cd chatgpt-frontend
npm ci
npm start
```

Open [localhost:3000](http://localhost:3000). Stop each process with Ctrl+C.

## Offline checks after installation

From `chatgpt_conversation` with the virtual environment active, verify installed packages, inspect the route table and exercise the real Flask route with a stubbed model reply.

```sh
python -m pip check
python -m flask --app app routes
python -m unittest -v
```

Expect a `POST /chat` route and a passing test for the JSON request and response. No request goes to an AI provider.

From `chatgpt-frontend`, run `npm test -- --watchAll=false --runInBand` to verify the initial form renders without making a network request. Use `npm run build` to compile the browser app. Run `git status --short` from the repository root to check that local dependencies and build output are ignored.

## Contributing

Start with a GitHub issue. Create a feature branch from the latest `dev`, add tests for the change and open a pull request targeting `dev` with the issue number and verification results. The maintainer handles releases from `dev` into `master`.

## License

The project is licensed under the MIT License.
