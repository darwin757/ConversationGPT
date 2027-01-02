# Contributing to ConversationGPT

## Start from a known revision

Check existing work first. Pick a small reproducible change and describe its expected behavior. Link an existing issue if there is one. Keep private project notes, archives, prompts and credentials outside Git.

```sh
git fetch origin dev
git switch -c feature/local-reply-tests origin/dev
```

Choose a branch name that describes your change. Keep unrelated refactors separate. Send pull requests to `dev`. The maintainer controls promotion to `master`, releases and deployment.

## Develop and verify

1. Start with a failing case or a concrete reproduction. Exercise both normal behavior and the failure path. Check the user-visible result and side effects such as request order, count, timeout and retry behavior.
2. Follow the [architecture guide](ARCHITECTURE.md). Give variables, parameters, functions and methods descriptive names. Avoid single-letter names and opaque abbreviations. Document public contracts, units, side effects and the reasons for non-obvious choices. Prefer short functions with one responsibility.
3. Use only synthetic input and local test doubles. Never send test prompts to a real model. Avoid external requests, live credentials and billable operations. Test service decisions independently from HTTP and the database. For HTTP changes, compare real in-process responses with the OpenAPI schema. Exercise invalid JSON and check that private input stays out of errors.
4. Follow the [setup and verification commands](README.md#pull-request-checks). Run the repository checks on the staged changes, the Python suites, the [browser interface tests](chatgpt-frontend/README.md#verify-changes) and a strict production build. Use a disposable Compose project for integration checks. Keep existing development data intact.
5. When changing readiness, test the service with a stalled probe, then check adapter cleanup and recovery with a simulated driver. Verify the actual outage and restart through Compose. Exercise password initialization and reruns only in disposable directories. Never rotate a credential to make a test pass.
6. For the local demo, enter two identical prompts, leave one field blank and add a different prompt. Verify three ordered replies. A timeout or invalid reply must preserve earlier replies and stop later requests. Use a mock for the failure.

## Check Python code

Run the [Python quality checks](README.md#python-quality) from the root, including changes to scripts and tests. Fix each diagnostic and rerun both commands. For an import order error, use `python -m ruff check --select I --fix api/main.py` with the affected path. To format that file, run `python -m ruff format api/main.py`. Review the diff before staging. Keep fixes scoped to the files you intended to change.

Run `python -m mypy` from the root with the pinned development dependencies installed. Resolve mismatches at the boundary that owns the type. For example, a chat service returning an integer where the caller expects text should fail with `[return-value]`. Include return types on tests and fixtures. Avoid global ignores for missing imports. If a new dependency lacks annotations, pin compatible stubs in the development requirements.

## Document public contracts

Write a Python docstring or JSDoc block next to the declaration. Describe what the caller can rely on, including accepted inputs, return values, time units, side effects and failure handling. For example, the browser applies 60,000 milliseconds to each request. The readiness service gives one probe three seconds. Explain why retry or cancellation matters. Keep submitted data and connection details out of error examples.

Use `python -m ruff check .` from the root and `npm run lint` in the frontend to catch missing documentation. Review accuracy against the [HTTP contract](ARCHITECTURE.md#http-contract) and its tests. Check uncommon export forms such as arrow functions assigned to class fields by hand. Remove stale comments and replace boilerplate with specific decisions. If the contract changes, update a success case and a failure case alongside the documentation.

## Keep dependencies in their layer

Stage new application modules before running `python3 scripts/check_architecture.py`. Register each production module and its allowed imports in the [boundary check](scripts/check_architecture.py). Explain new dependencies in review. Keep driver calls in the adapter and wire the callable in `api/application/__init__.py`. A route should call `readiness.is_ready()` so it receives the service deadline.

Add a valid path and a rejected shortcut to [the architecture tests](scripts/test_check_architecture.py) when extending a boundary. Run `python3 -m unittest discover -s scripts -v`. Test modules named `test_*.py` can import concrete dependencies to simulate failures.

## Choose descriptive names

Use domain terms for values and verbs for actions, including test helpers and callbacks. For example, write `prompts.map(prompt => prompt.text)` and `from room import send as send_prompt`. Keep external field names intact by binding them to meaningful locals, as in `const { x: horizontal } = point`. Use familiar technical terms such as HTTP and URL. Ask for a rename when an abbreviation or vague label like `tmp` or `data` hides a value's role.

Stage new Python files before running the [identifier checks](README.md#python-quality). Run `npm run lint` in `chatgpt-frontend` to check frontend bindings and exercise the naming fixtures. CI catches single-letter names. Review each name for meaning even when the checks pass.

## Review function complexity

Report the highest Python and frontend scores and the functions they belong to in every PR. Inspect nesting, long conditions and method names even below 10. If a function exceeds 10, identify distinct responsibilities, extract a named operation or replace repetitive cases with a lookup. Test each previous result and the fallback. Keep the check enabled.

For a score inventory, run these reporting commands from the root with the development tools installed. The temporary threshold of zero lists every scored function. Run the normal [checks](README.md#pull-request-checks) to enforce the actual limit.

```sh
python -m ruff check --select C901 --config 'lint.mccabe.max-complexity=0' --output-format concise --exit-zero .
cd chatgpt-frontend
npm exec -- eslint --rule 'complexity: ["warn", 0]' "{src,public,scripts}/**/*.{js,jsx,mjs,cjs,ts,tsx}"
```

The inline command has no Python module of its own. The pipeline skips the module docstring rule D100 for this input alone. Function and method checks still apply.

To lint the inline Python from the repository root, use Bash with Compose and `jq`. A change to the API health command must keep this extraction in sync with CI.

```sh
set -o pipefail
docker compose config --format json |
  jq -er '.services.api.healthcheck.test | select(.[0:3] == ["CMD", "python", "-c"]) | .[3]' |
  python -m ruff check --ignore D100 --stdin-filename api/healthcheck.py -
```

## Check browser code

After `npm ci` in `chatgpt-frontend`, run `npm run lint` and `npm run format:check` before committing. The first fails on warnings and unused disable directives. The second checks formatting, including CSS. Both leave sources untouched. To format one file intentionally, use `npm exec -- prettier --write src/App.js` and inspect the diff. Keep suppressions out of fixes for ordinary warnings.

## Check the production form

Run the [browser suite](README.md#browser-tests-on-the-running-stack) with a fresh Compose build. Keep synthetic prompts and role-based selectors in [the Playwright tests](chatgpt-frontend/scripts/browser). For the successful sequence, let the real API respond. Review the exact requests, status codes and visible replies together. To confirm the test catches a regression, temporarily collapse repeated prompts in a disposable build and check that the sequence assertion fails.

To debug one failure case, run `npm run test:browser -- --project=firefox -g unavailable` from the frontend folder. Use only synthetic examples. Check the visible alert, preserved reply, tab order and exact sequence after pressing Enter. Keep browser output local. Traces are off by default and may include request bodies if enabled.

## Review frontend coverage

Run `CI=true npm run test:coverage` in `chatgpt-frontend`. Open the HTML report and inspect the missed branches even when the job passes. For new behavior, test the visible result and side effects of both success and failure. If a module is absent, check its location and Jest collection settings. Keep executable code in the measurement.

To verify changes to the checker, run `node scripts/check-coverage.test.cjs`. In a disposable checkout add an unimported source file containing an if/else, then confirm the report shows it with zero hits. Keep such fixtures out of shipped code.

## What to include in a pull request

- Explain the problem, what changed, remaining risks and how to roll back. Include the exact revision tested, commands, outcomes and checks that could not run. Keep evidence free of sensitive data.
- Update **all three** root guides in every PR. Explain changed usage or verification in [README.md](README.md), development and review steps here, and affected responsibilities or invariants in [ARCHITECTURE.md](ARCHITECTURE.md). Check linked files and examples against the implementation.
- After committing, run the [guide check](README.md#root-guides) and review the [PR checklist](.github/pull_request_template.md). The checker catches missing updates and broken local links. The reviewer still needs to check whether the examples, design trade-offs and API behavior are accurate.
- Inspect the staged file list and `git diff --cached --check`. Wait for checks on the latest revision. Resolve failures, stale bases and review objections. Never approve your own PR or weaken a check to turn it green.
- Request maintainer review for infrastructure, CI permissions, secrets, authentication, billing, destructive migrations and deployment. Revert faulty changes through a fresh PR, retain existing data and repeat verification.

## Quality targets

[Dev checks](.github/workflows/dev-checks.yml) checks tracked files, documentation, Python quality, Flask and FastAPI tests, and React lint, formatting, tests, coverage and build. The stack job exercises the form in Chromium and Firefox before checking PostgreSQL interruption and recovery. Jest runs the faster interface tests in a simulated DOM.

The following standards guide changes as additional CI checks are introduced. Measure frontend and backend independently. Aim for **more than 90%** of changed and total executable lines, **at least 85%** of branch outcomes and no decreases from the established baseline. Include startup code and scripts. Use full-precision counts. Do not inflate results with untested exclusions.

Keep lint, formatting, typing, naming and complexity checks clean. Review dependency safety and module boundaries. Complement unit and interface tests with integration, real-browser and mutation tests. A deliberately broken timeout or lost duplicate prompt should make a test fail.
