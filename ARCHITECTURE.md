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

FastAPI currently performs the database probe in [main.py](api/main.py). It opens a bounded connection and verifies `SELECT 1` on each readiness request. A failed probe leaves liveness and chat available. The next probe can recover without restarting the API. Keep connection details, credentials and raw error text out of responses.

For changes to this boundary, move decisions into independently tested services. Pass database operations in through a narrow interface and keep SQL and driver imports in an adapter. [Contribution guidance](CONTRIBUTING.md) explains verification and review.
