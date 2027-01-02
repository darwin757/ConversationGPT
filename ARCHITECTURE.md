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

The React job runs the ESLint and Prettier versions pinned in the [frontend manifest](chatgpt-frontend/package.json) and lockfile. Both checks inspect JavaScript, JSX, TypeScript and TSX under `src`, `public` and `scripts`, including files the bundler never imports. Prettier also checks CSS. Keeping them independent of the production build catches problems in tests and maintenance scripts. ESLint 8 matches the Create React App configuration. The explicit Babel plugin supplies a dependency the legacy preset loads at runtime during tooling checks.

The Python quality job installs development tools from [requirements-dev.txt](requirements-dev.txt). The API image installs only its own runtime requirements. [Ruff configuration](pyproject.toml) treats `api`, `chatgpt_conversation` and `scripts` as source roots so it groups local imports consistently when run from the repository root. CI checks import order, unused names, exception chaining and formatting across application code and tests without rewriting the checkout.

Strict mypy runs in the same quality job. The root configuration checks all three Python directories together, including service interfaces, adapters and tests. Discovery skips local virtual environments. The [development requirements](requirements-dev.txt) reuse the API test and Flask dependency lists so the checker sees the same library types as the applications. Each runtime keeps its own installation boundary.

The [Python identifier check](scripts/check_identifiers.py) walks syntax trees for tracked Python sources and stubs. It also reads the rendered Compose model to inspect exec-form `python -c` and `python3 -c` health checks without executing the snippets. Extend that input list if a new inline entry point is added. The React job combines ESLint's identifier length rule with syntax selectors for bindings such as import aliases and TypeScript parameters. Both checks distinguish local names from external field reads so wire formats can stay stable.

Ruff C901 and ESLint's complexity rule each start a function at one and add decisions according to their language. Nine independent `if` statements reach the limit of 10. The Python quality job and frontend lint command test that boundary and reject one more decision. ESLint counts short-circuit expressions separately, while Ruff scores named function definitions. Keep Python lambdas simple and review nested conditions directly. The scores are local to each function and tool.

## Contract documentation

FastAPI uses model docstrings as public OpenAPI descriptions. Keep implementation details out of those strings. The [API tests](api/test_main.py) check the descriptions in the generated schema and exercise actual payloads. Service tests distinguish a timeout from caller cancellation. Frontend tests verify the original text of submitted prompts and rendered replies.

Ruff D1 requires docstrings on public Python declarations outside test modules. D419 rejects empty docstrings. ESLint 8 checks JSDoc on declarations, methods and assigned functions in application source, excluding tests, mocks and setup. The rules check presence. Reviewers compare the stated behavior with tests. Preserve the missing-method fixtures when migrating the legacy ESLint rule.

## Frontend coverage

Jest measures the executable browser modules under `src`, including the entry point and files the tests never import. The [coverage check](chatgpt-frontend/scripts/check-coverage.cjs) independently lists the expected files. Tests, mocks, declarations and the test setup are excluded. A JavaScript module under `public` bypasses Jest, so the check flags it as missing. Keep executable browser logic in `src`.

The check uses integer hit counts from Jest. The line threshold is exclusive and the branch threshold inclusive. Rounding the displayed percentages could give the wrong answer at either boundary. The Node checks run separately from the browser tests. Their code is outside the shipped bundle. The CI report includes source excerpts, so use only synthetic fixtures and keep credentials out of the tree.

## Browser integration

The [Playwright configuration](chatgpt-frontend/scripts/playwright.config.cjs) targets the Compose web port and limits each test to 20 seconds. The browser loads the production bundle through Nginx. The [test helper](chatgpt-frontend/scripts/browser/demo.cjs) blocks service workers and allows only local reads and same-origin chat submissions. The sequence test holds the first submission while the user double-clicks, then passes it through to FastAPI. This makes the pending state observable without a fixed sleep. Browser checks run separately from Jest coverage.

The [failure tests](chatgpt-frontend/scripts/browser/failures.spec.cjs) supply a malformed response, a blank response or HTTP 503 at the browser boundary. The [timeout test](chatgpt-frontend/scripts/browser/timeout.spec.cjs) drives a synthetic XHR timeout event from the deadline set by Axios. Playwright controls JavaScript timers, while native network timeouts use a separate clock. This verifies the configured deadline and client recovery without a minute of real waiting.

## Browser behavior

[CharacterInput](chatgpt-frontend/src/CharacterInput.js) collects five fields. [App](chatgpt-frontend/src/App.js) skips blanks and sends each remaining slot once, in order. Equal strings represent different turns. While awaiting replies the form disables edits and starting another run.

[sendPrompt](chatgpt-frontend/src/sendPrompt.js) owns one HTTP request, a 60-second client deadline and response validation. A timeout ends the client wait. It cannot guarantee server cancellation, so the browser never retries automatically. Missing, non-string or blank replies stop the sequence. [ConversationDisplay](chatgpt-frontend/src/ConversationDisplay.js) retains previous replies until a new valid run or page reload. Failures show generic guidance. The reply region announces changes politely and wraps long tokens. When disabling Start left focus on the document body, [CharacterInput](chatgpt-frontend/src/CharacterInput.js) restores it to the re-enabled button on error. If the user moved focus elsewhere, the error leaves it there.

## HTTP contract

| Request | Result |
| --- | --- |
| `POST /chat` with JSON `{"prompt":" Hello "}` | HTTP 200 with `{"response":"Local demo:  Hello "}` |
| Missing, non-string or blank prompt | HTTP 422 with `{"detail":"Provide a nonblank string prompt."}` |
| `GET /healthz` on Compose | HTTP 200 independent of the database |
| `GET /readyz` on Compose | HTTP 200 when the probe succeeds, otherwise HTTP 503 with no backend details |

FastAPI publishes `ChatError` as the 422 response for `POST /chat`. Its required `detail` field is a string. The exception handler serializes the same model and omits the rejected input. Check `/openapi.json` through the in-process API client. The web proxy exposes only the three application routes.

The Flask [route](chatgpt_conversation/app.py) parses JSON and maps validation errors to HTTP. Its [service](chatgpt_conversation/local_chat.py) rejects invalid prompts and preserves the exact text of valid strings. The React proxy keeps requests on the same origin. Do not reintroduce permissive cross-origin access or a provider fallback.

## Service boundary

[FastAPI routes](api/main.py) translate HTTP types. They delegate an accepted prompt to `local_reply` and readiness to `ReadinessService.is_ready`. [Application services](api/application/services.py) do not import the HTTP framework or database driver. The [composition module](api/application/__init__.py) supplies the PostgreSQL probe as an asynchronous callable returning a boolean. A test can supply a stalled or failing probe through that same interface.

The [architecture check](scripts/check_architecture.py) restricts both HTTP modules to their framework, contract types and service exports. Only the composition module imports the concrete probe. Only the PostgreSQL adapter imports the driver. The checker walks nested scopes, resolves import targets before aliases and flags common SQL, database and model client operations even on injected handles. A new application module needs an explicit import policy. This static check cannot infer every dynamically constructed call, so review new wiring and keep the service and adapter tests separate.

The [PostgreSQL adapter](api/application/postgres.py) reads the mounted credential on a worker thread to keep the event loop responsive, bounds connection setup to two seconds and expects `SELECT 1` to return one row containing 1. Its context manager releases the connection on exit. The service limits the wait for the probe to three seconds. A timeout ends the wait, though a file read already in progress may finish later. Connection failure, timeout or an unusable credential leaves the API live but unavailable for database work. The next request probes again. No connection error or credential is returned to clients.

Compose asks the loopback API for readiness with a four-second HTTP timeout. Only HTTP 200 counts as healthy. Local setup creates the password once in a private directory outside both build contexts. The API image copies only the application package files on its allowlist. See [contribution guidance](CONTRIBUTING.md) for failure tests and review.
