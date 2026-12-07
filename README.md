# agentic-qa-swarm

A Claude Code skill in which three independent QA agents with different strategies explore a web app across an emulated device matrix. Findings are deduplicated, and only findings confirmed by consensus or by deterministic reproduction are reported as bugs. Each confirmed bug becomes a Playwright regression test.

## Problem

Single-agent LLM testing has two failure modes. It is shallow: one agent follows one strategy and keeps re-finding the same class of bug. And it is noisy: one agent's run mixes real defects with mistakes in its own test script, flaky timing and hallucinated expectations, and nothing tells you which is which. Manual QA across phones, tablets and desktops is slow, so responsive bugs ship.

## Idea

1. Independence. Three agents (happy-path, adversarial, accessibility and visual) get the same URL and nothing else. They are black-box, cannot see each other's plans or results, and each writes its own scenario plans.
2. Consensus or proof. A finding is reduced to a signature (type, normalized URL path, normalized message with numbers, ids and quotes removed). It is CONFIRMED only if two or more distinct agents reported it, or if its recorded repro steps reproduce it on two fresh deterministic re-runs. Otherwise it stays UNCONFIRMED and is shown as a lead.
3. Regression tests. Every confirmed finding is turned into a standalone pytest test that replays the repro steps with Playwright and asserts the bug is absent.

The agents only generate plans. Execution, evidence collection, deduplication, confirmation, test generation and scoring are plain deterministic Python, so a run can be re-checked and the pipeline can be benchmarked without any LLM (see Results).

```mermaid
flowchart LR
    U[User: URL + scope] --> E[qaswarm estimate]
    E -->|explicit approval| S[qa-swarm skill]
    S --> A1[qa-happy-path]
    S --> A2[qa-adversarial]
    S --> A3[qa-a11y-visual]
    A1 -->|plans YAML| R1[qaswarm run]
    A2 -->|plans YAML| R2[qaswarm run]
    A3 -->|plans YAML| R3[qaswarm run]
    R1 & R2 & R3 --> M[(Device matrix: 5 emulated devices)]
    R1 & R2 & R3 --> C[consensus]
    C -->|>= 2 agents| OK[CONFIRMED]
    C -->|1 agent| RR[deterministic re-run x2]
    RR -->|reproduced| OK
    RR -->|not reproduced| UN[UNCONFIRMED lead]
    C -->|1 agent, target not found| PE[LIKELY_PLAN_ERROR]
    OK --> T[testgen: pytest regression tests]
    OK --> P[report.md / report.json]
```

## Device matrix

Built from Playwright's built-in device descriptors, run on Chromium. It is configurable: `--devices "iPhone 15,Pixel 7"` or any other descriptor name or `"Desktop 1920x1080"`.

| Device | Kind | Viewport | Touch |
|---|---|---|---|
| iPhone 15 | mobile | 393x659 | yes |
| Pixel 7 | mobile | 412x839 | yes |
| iPad Pro 11 | tablet | 834x1194 | yes |
| Desktop 1440x900 | desktop | 1440x900 | no |
| Desktop 1280x720 | desktop | 1280x720 | no |

These are emulations (viewport, user agent, pixel ratio, touch events). They are not real devices: no Safari rendering, no real touch hardware, no OS quirks.

Automatic checks on every page a plan reaches: console errors, uncaught page errors, failed requests, HTTP >= 400, images without alt, form fields without an accessible label, buttons without an accessible name, horizontal overflow wider than the viewport, and tap targets under 24px on touch devices. Plans add assertions with `expect_text`, `expect_no_text`, `expect_visible` and `expect_url`.

## Results

### Pipeline benchmark (deterministic baseline, no LLM)

> Caveat: the scripted baseline plans were written by the same author who planted the bugs. This result is an upper bound and a harness sanity check (does the pipeline find a bug when a plan exercises it?). It is not an independent measurement of detection ability. See the live agent run below for that.

`demo-app/` is a small shop with exactly 10 planted bugs (functional, validation, console error, broken link, server 500, mobile-only overflow, missing alt, unlabeled input, unnamed button, state bug). The answer key lives in `benchmark/answer_key.json`; `qaswarm score` matches confirmed findings to it by finding type, URL pattern and message regex.

`baseline/plans/` holds three scripted plan files (one per strategy) written the way a generic tester would from the visible UI, not tailored to the key. Run on the full 5-device matrix with 3 repeats: 180 page runs, 25 distinct findings, all confirmed.

Detection rate: **10/10 (100%)**  
Confirmed groups: 25, false positives: 0, precision: 100%

| Bug | Category | Detected | Description |
|---|---|---|---|
| B01 | state | yes | Cart count in the header is not decremented after removing an item (stale badge, still shows the old count after the cart is emptied). |
| B02 | functional | yes | Product search is case-sensitive: searching 'mug' finds nothing while 'Mug' finds the Ceramic Mug. |
| B03 | validation | yes | Checkout accepts a malformed email address (for example 'not-an-email') and places the order. |
| B04 | console_error | yes | Opening the Wireless Mouse product page throws an uncaught TypeError from the rating script (no review data for that product). |
| B05 | broken_link | yes | The footer 'Shipping info' link points to /shipping, which returns 404. |
| B06 | server_error | yes | Searching for a term containing an apostrophe (for example O'Brien) returns HTTP 500. |
| B07 | layout_mobile | yes | The product list page overflows horizontally on phone-width viewports because of a fixed-width comparison table. |
| B08 | a11y_alt | yes | The main image on each product page has no alt attribute. |
| B09 | a11y_label | yes | The email field on the login form has only a placeholder and no accessible label. |
| B10 | a11y_button_name | yes | The icon-only navigation toggle button (visible on narrow viewports) has no accessible name. |

Reading the table: the baseline measures the pipeline (runner, heuristics, consensus, scoring), not agent intelligence. Scripted plans are cheap and repeatable, which makes them a regression benchmark for the tooling itself. One caveat in the matching rules: the Werkzeug 500 page returned for B06 has no viewport meta tag and overflows on phones, so the key counts that overflow and the follow-on failed assertions on that URL as symptoms of B06 rather than as false positives.

### Live agent run

Setup: 3 independent black-box agents (Claude Sonnet; strategies happy-path, adversarial, a11y-visual), 6 plans each, 5 emulated devices, repeat 2: 180 page runs. Run date 2026-12-06 against `demo-app/`. The agents saw only the app URL and the `qaswarm` CLI, not the app source, `benchmark/` or each other's output. Findings were deduplicated, then confirmed by 2+ agents or by 2 deterministic re-runs, with the `LIKELY_PLAN_ERROR` rule described below. 27 distinct findings: 26 confirmed, 1 likely plan error.

Detection rate: **8/10 (80%)**  
Confirmed groups: 26, false positives: 3, precision: 88% (23 of 26)

| Bug | Category | Detected | Found by | Description |
|---|---|---|---|---|
| B01 | state | no | none | Stale cart badge after removing an item. |
| B02 | functional | yes | adversarial, happy-path | Product search is case-sensitive. |
| B03 | validation | no | none | Checkout accepts a malformed email address. |
| B04 | console_error | yes | a11y-visual, happy-path | Wireless Mouse page throws a TypeError. |
| B05 | broken_link | yes | a11y-visual, happy-path | Footer 'Shipping info' link returns 404. |
| B06 | server_error | yes | adversarial only | Apostrophe in search returns HTTP 500. |
| B07 | layout_mobile | yes | all three | Product list overflows on phone width. |
| B08 | a11y_alt | yes | all three | Product image has no alt attribute. |
| B09 | a11y_label | yes | all three | Login email field has no accessible label. |
| B10 | a11y_button_name | yes | all three | Nav toggle button has no accessible name. |

False positives (confirmed, matching no planted bug), all found by the adversarial agent only:

- `GET /cart/`, `/login/`, `/products/` return HTTP 404 (three findings). Real routing inconsistency (the trailing-slash variants of working pages 404), but not planted bugs, so scored as false positives. They are arguably legitimate findings the answer key does not know about.

Missed:

- B03 (checkout accepts a malformed email): none of the three agents submitted an invalid email at checkout. The pipeline cannot find a bug no plan exercises. Validation bugs sit behind the form submissions that agents tend to skip, so this is the typical blind spot of plan-generating agents.
- B01 (stale cart badge): not credited. The only candidate was `QS-ada3852c` from the adversarial plan `cart-seq`, a `click failed: button 'Add to cart' not clickable or not found` step failure that the agent itself judged to be its own plan error. An earlier, looser answer-key rule credited it; the rule now requires an `expect_text` failure on the header cart count, and the pipeline labels the finding `LIKELY_PLAN_ERROR`.

Lessons:

- Deterministic re-run also confirms plan errors. A wrong plan replays the same way every time, so reproduction proves determinism, not that the app is at fault. A single-agent step failure on a click, fill, select, check or wait_for whose target was not found is now labelled `LIKELY_PLAN_ERROR` and is not reported as a confirmed bug.
- Independent strategies found different bugs. B06 (HTTP 500 on special characters) and the trailing-slash 404s came only from the adversarial agent. B04 and B05 were found by the happy-path and a11y-visual agents but not by the adversarial agent. B07 to B10 were found by all three. Of the confirmed groups, the adversarial agent had 9 unique ones, a11y-visual 2 and happy-path 1.
- Loose answer-key rules can over-credit. The original B01 rule matched any step failure on `/cart` mentioning "cart" and credited a plan error as a detection, which inflated the live score to 9/10. Match rules must describe the symptom, not only the page.
- The baseline score (10/10) says the harness works; the live score (8/10) says what independent agents actually covered.

## Cost control

Nothing runs until you have seen and approved the estimate:

```
python -m qaswarm estimate --agents 3 --plans 6 --devices all --repeat 2 --tokens-per-plan 3500
```

It prints agents x plans x devices x repeats as page runs, estimated LLM tokens for plan generation (per-plan estimate and per-agent overhead are configurable), and estimated browser wall time. Add `--usd-per-mtok` with your own rate to price it. Browser runs cost no tokens. The skill shows this table and waits for an explicit yes before it spawns any agent. Levers: fewer plans per agent, fewer devices, fewer repeats, a lower `--workers` count for shared environments.

## Safety rules

- Never test production without explicit permission naming that system.
- Never enter real credentials, personal data or payment details; agents use fake data and only credentials a demo page itself publishes.
- Read-only by default on third-party sites: navigation only, no submissions.
- Stop and ask before any destructive action.
- Agents are black-box: they may touch the app only through the `qaswarm` runner and its URL, never read the app source or `benchmark/`, and never see other agents' output.

## Install the skill

```bash
git clone https://github.com/mansur1634/agentic-qa-swarm
cd agentic-qa-swarm
python -m pip install -e ".[dev]"
python -m playwright install chromium
```

Project-level (Claude Code picks up `.claude/` from this repo as is), or copy for use in any project:

```bash
mkdir -p ~/.claude/skills ~/.claude/agents
cp -r .claude/skills/qa-swarm ~/.claude/skills/
cp .claude/agents/qa-*.md ~/.claude/agents/
```

Then in Claude Code: "QA swarm: test my app at http://localhost:3000". The skill triggers on phrases such as "test my app with agents", "QA swarm", "explore my app on all devices" and "find bugs before release". The agents call `python -m qaswarm`, so run Claude Code from a checkout (or an environment) where the package is installed.

## Usage

Start the demo app:

```bash
python demo-app/app.py --port 5077
```

Run one strategy's scripted plans on the whole matrix, then the full pipeline:

```bash
for a in happy-path adversarial a11y-visual; do
  python -m qaswarm run --plans baseline/plans/$a.yaml --url http://127.0.0.1:5077 --repeat 3 --out runs/$a/runs.json
done
python -m qaswarm consensus runs/*/runs.json --out reports/consensus.json --rerun 2
python -m qaswarm score --consensus reports/consensus.json --key benchmark/answer_key.json
python -m qaswarm report --consensus reports/consensus.json --key benchmark/answer_key.json --out-dir reports
python -m qaswarm testgen --consensus reports/consensus.json --out generated_tests/mine
```

Other commands: `estimate`, `snapshot` (text outline of a page, used by agents to explore), `summary` (distinct findings of one runs file).

Plan format (YAML or JSON):

```yaml
agent: my-agent
plans:
  - name: add-to-cart
    strategy: basic purchase
    repeat: 1
    steps:
      - goto: /products
      - click: {text: "Ceramic Mug"}
      - click: {role: button, name: "Add to cart"}
      - expect_url: {contains: "/cart"}
      - expect_text: {text: "Ceramic Mug"}
```

Actions: `goto, click, fill, press, select, check, wait_for, expect_text, expect_no_text, expect_visible, expect_url, screenshot`. Targets: `selector`, `role`+`name`, `text`, `label`, `placeholder`. Modifiers: `optional: true`, and `expect_status` on `goto` for deliberate 404 probes.

### Generated regression tests

`testgen` writes one `test_<id>_*.py` per confirmed finding plus a copy of the helper `_qaswarm_support.py`, so the tests run without this package: only `pytest` and `playwright` are needed, and no pytest plugin. Set `QASWARM_BASE_URL` to point at another environment. See `generated_tests/example/`.

Each test replays the recorded steps and asserts the bug is absent, so it fails today. It is therefore marked `@pytest.mark.xfail(strict=True, reason="open bug <id>")`: CI stays green while the bug is open. When the bug is fixed the test passes, strict xfail reports that as a failure (XPASS), and that is the cue to delete the marker and keep the test as a permanent guard.

### Tests and CI

`python -m pytest` runs offline unit tests (plans, signatures, consensus, cost math, report, test generation, score matching) and one integration test that starts the demo app on a free port and runs the baseline plans on two devices (skipped automatically if Chromium is not installed). CI (`.github/workflows/ci.yml`) runs the tests, then the baseline swarm on the full matrix, consensus, score, and uploads the report and generated tests as artifacts.

## Limitations

- Emulation is not real devices. Chromium with a device descriptor catches layout and responsive bugs at those viewports but not WebKit or Gecko differences, real touch behaviour, or OS and keyboard quirks. Test on real devices before claiming mobile support.
- LLM nondeterminism. The agents' plans differ from run to run, so coverage and detection vary. Consensus and re-runs remove unreliable findings; they do not guarantee that bugs the agents never exercised are found. Absence of a finding is not proof of absence.
- Cost. A live run spends LLM tokens on three agents and browser time on every plan x device x repeat. Use the estimate.
- Heuristics are simple. The accessibility checks are not a WCAG audit (no contrast, focus order, ARIA validity), and the tap-target rule is a fixed 24px threshold.
- Authenticated flows beyond published demo credentials, file uploads, drag and drop, iframes and multi-tab flows are not covered by the plan schema.
- The signature normalization can merge distinct bugs that differ only by numbers or ids in the message, and can split one bug across pages that differ in path.

## License

MIT, see `LICENSE`.
