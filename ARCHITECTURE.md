# Local demo architecture

The browser collects up to five independent prompts. The demo preserves input order and returns a local echo. It has no shared conversation state, model account, billing or saved transcript. Use synthetic examples when testing.

## Two local entry points

| Mode | Browser request path | Storage |
| --- | --- | --- |
| Docker Compose | React production bundle → Nginx on loopback → FastAPI | PostgreSQL is used only for readiness |
| React development server | React → same-origin development proxy → Flask on loopback port 5000 | None |

Choose one mode at a time. [Run instructions](README.md) describe both. Keep provider and funding choices separate in any future adapter. A local demo must work without model credentials or outbound provider calls.

## Repository checks

The [index scanner](scripts/check_tracked.py) reads staged objects so an unstaged edit cannot conceal a staged credential. A Git failure or incomplete search blocks the change with a generic diagnostic. Findings identify paths without printing matching contents.

The [guide checker](scripts/check_documentation.py) compares the PR head with its merge base. Changes made only on the target branch do not count. The repository job fetches full history with read-only permissions for this comparison. It reads committed files without following local symlinks or contacting linked sites. It recognizes common Markdown links and hash-style headings. Human review covers meaning and other Markdown conventions.

## Browser behavior

[CharacterInput](chatgpt-frontend/src/CharacterInput.js) collects five fields. [App](chatgpt-frontend/src/App.js) skips blanks and sends each remaining slot once, in order. Equal strings represent different turns. While awaiting replies the form disables edits and starting another run.

[sendPrompt](chatgpt-frontend/src/sendPrompt.js) owns one HTTP request, a 60-second client deadline and response validation. A timeout ends the client wait. It cannot guarantee server cancellation, so the browser never retries automatically. Missing, non-string or blank replies stop the sequence. [ConversationDisplay](chatgpt-frontend/src/ConversationDisplay.js) retains previous replies until a new valid run or page reload. Failures show generic guidance.

## HTTP contract

| Request | Result |
| --- | --- |
| `POST /chat` with JSON `{"prompt":" Hello "}` | HTTP 200 with `{"response":"Local demo:  Hello "}` |
| Missing, non-string or blank prompt | HTTP 422 with `{"detail":"Provide a nonblank string prompt."}` |
| `GET /healthz` on Compose | HTTP 200 independent of the database |
| `GET /readyz` on Compose | HTTP 200 when the probe succeeds, otherwise HTTP 503 with no backend details |

The Flask [route](chatgpt_conversation/app.py) parses JSON and maps validation errors to HTTP. Its [service](chatgpt_conversation/local_chat.py) rejects invalid prompts and preserves the exact text of valid strings. The React proxy keeps requests on the same origin. Do not reintroduce permissive cross-origin access or a provider fallback.

## Service boundary

[FastAPI routes](api/main.py) translate HTTP types. They delegate an accepted prompt to `local_reply` and readiness to `ReadinessService.is_ready`. [Application services](api/application/services.py) do not import the HTTP framework or database driver. The [composition module](api/application/__init__.py) supplies the PostgreSQL probe as an asynchronous callable returning a boolean. A test can supply a stalled or failing probe through that same interface.

The [PostgreSQL adapter](api/application/postgres.py) loads the mounted credential, bounds connection setup to two seconds and expects `SELECT 1` to return one row containing 1. Its context manager releases the connection on exit. The service sets a three-second deadline around the probe. Connection failure, timeout or an unusable credential leaves the API live but unavailable for database work. The next request probes again. No connection error or credential is returned to clients.

Compose asks the loopback API for readiness with a four-second HTTP timeout. Only HTTP 200 counts as healthy. Local setup creates the password once in a private directory outside both build contexts. The API image copies only the application package files on its allowlist. See [contribution guidance](CONTRIBUTING.md) for failure tests and review.
