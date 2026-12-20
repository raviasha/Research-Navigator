# Build and run the local canvas

Run all shell commands from the repository root. The application serves the compiled web client and API on one loopback address. Use one server process per workspace.

## Prepare the tools

Use Python 3.12 with uv, Node.js 24 with npm 11, and Chrome. Install the tools and packages while connected. On a clean machine a standard Node.js distribution includes npm. Check the executables before installing packages.

```sh
node --version
npm --version
uv --version
uv sync --frozen
npm ci
npm test
npm run build
```

The build type-checks the TypeScript sources and bundles React, React Flow, icons and styles into `apps/web/dist`. Rebuild after web changes. Start the Python server after that directory exists. The development command `npm run dev` runs Vite with a proxy to the API at port 8765. It is optional for local editing.

## Inspect a preview

For a fresh preview, keep any credentials out of this checkout. Check local `.env` values first. Explicit shell settings take precedence over .env. Use `RN_OFFLINE=1` and `RN_ENABLE_OPENAI=0` for the offline preview.

```sh
RN_OFFLINE=1 RN_ENABLE_OPENAI=0 uv run --frozen uvicorn research_navigator.main:app --app-dir services/api --host 127.0.0.1 --port 8765
```

1. Open [Research Navigator](http://127.0.0.1:8765). The AI memory project starts with two labelled text examples. Confirm **Preview** before running. Preview uses controlled fixtures, and Gate C requires a live candidate.
2. Select **Run workflow**. Open **Gate A** to inspect the corpus. Use a separate browser window or profile for the second researcher. Choose **Sam** in the account menu and open the same project. Alex and Sam are local demo identities. Both can edit, and only Sam can approve.
3. Select a card for its settings or an arrow for its output and notes. Drag cards and connect their handles, or use **Connect**. Graph changes save automatically. Submit forms using their save controls.
4. Use **History** to compare a saved revision with the current project. Enter a reason to restore the earlier setup as a new revision. Recheck approvals after restoration.
5. Stop the process with Control-C. The default application state lives in the ignored `.local` directory. Retain the state for subsequent review. Keep uploads, traces, credentials and private exports out of version control.

## Browser tests

With Chrome installed, run the following after building. Playwright starts a separate server on port 8877 and uses an isolated `.local/e2e-<pid>` directory. It should be the only process using that port and test workspace. Run with no local configuration overriding the isolated test settings.

```sh
npx playwright test tests/e2e/canvas.spec.ts
npx playwright test
```

If Chrome is unavailable, provision Chromium before disconnecting and use the alternate channel.

```sh
npx playwright install chromium
RN_BROWSER=chromium npx playwright test
```

The browser suite records controlled application behavior. Offline configuration alone does not prove absence of outbound traffic, live model quality, or acceptance of any release check.

## Apple Silicon build notes

This development host had a broken Homebrew npm launcher. Its app-bundled Node process also rejected Rollup's native module during loading. Use a normal Node.js installation for the build and keep native optional dependencies enabled. Avoid reusing a `node_modules` directory from another architecture.

This checkout also has a host-specific fallback with Node 24.22.3 and an npm 11.7.0 CLI in ignored local tooling. These paths are optional and are absent from a clean checkout.

```sh
export PATH="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin:$PATH"
node --version
node .local/npm11/bin/npm-cli.js --version
node .local/npm11/bin/npm-cli.js test
node .local/npm11/bin/npm-cli.js run build
node node_modules/@playwright/test/cli.js test tests/e2e/canvas.spec.ts
```

## Rebuild and verify

Run `uv run python ops/contracts.py` after API or workflow template changes and review the generated diff. The HTTP schema defines the revision-checked command envelope. Operation-specific constraints are enforced in the server modules. Follow [preflight](preflight.md) for paper preparation, model settings and opt-in tests.

```sh
uv run --frozen pytest -q
uv run --frozen ruff check services/api tests ops
npm test
npm run build
npx playwright test
```

With approved use of the development subset, also run `node --test packages/h2/parity.test.cjs`. On this prepared Mac the launcher is `./Start\ Navigator.command`. Set `RN_OPEN_BROWSER=0` to run without opening a browser. The launcher uses only the existing environment, client build and runtime. Private project selection and disconnected startup are separate controls.

### Optional VADER experiment

Follow [the VADER setup and review protocol](../docs/vader.md). The self-contained submission/Demo.html works without a checkout of the authors’ repository or API access.

## Check the Seismic workflow

Run `npm run check:seismic` after the locked setup. This uses the installed environment, tests the sponsor register and original 20 probes, runs frontend tests, builds the app and exercises the canvas and evidence views in Chrome. The server runs in a fresh, offline test workspace on port 8877. For the full offline suites, also run the Python and browser commands in [the matrix](../docs/seismic-matrix.md). Keep live and separately provisioned tests opt-in.

Open [Evidence](http://127.0.0.1:8765/#evidence) in a new project and choose **Explore example**. Follow [the review walkthrough](../docs/demo.md#inspect-the-evidence).
