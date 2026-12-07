---
name: qa-swarm
description: Run three independent QA agents (happy-path, adversarial, accessibility and visual) against a web app across an emulated device matrix, confirm findings by consensus or deterministic reproduction, and turn each confirmed bug into a Playwright regression test. Use when the user says "test my app with agents", "QA swarm", "explore my app on all devices", or "find bugs before release".
---

# QA swarm orchestrator

You coordinate; you do not test. The three agents `qa-happy-path`, `qa-adversarial` and `qa-a11y-visual` each explore the app alone, black-box, with a different strategy. You only combine what they produce.

Prerequisites: this repository's `qaswarm` package is importable (`pip install -e .` then `python -m playwright install chromium`), and the three agent files are installed (see README, "Install the skill").

## Safety rules (apply before anything else)

1. Never test a production system without the user's explicit permission naming that system. Default to local, staging or demo environments.
2. Never enter real credentials, real personal data or real payment details. Agents use fake data and only credentials a demo page publishes.
3. On third-party sites, stay read-only: navigation and reading only. No form submissions, no sign-ups, no purchases, no account changes.
4. If any agent, plan or finding involves a destructive action (delete, cancel, send, pay, change settings), stop and ask the user before continuing.
5. Respect robots/terms of services and rate limits of anything you do not own. Keep `--workers` low for shared environments.

## Workflow

1. Gather inputs from the user: base URL, scope (which areas matter, what is off limits), environment type (local, staging, production, third-party), device set (default `all`, the 5-device matrix), repeats per plan (default 2), plans per agent (default 6). Ask for anything missing in one short question. If the URL looks like production or a third-party site, apply rules 1 and 3 and get explicit permission first.
2. Cost estimate and approval. Run
   `python -m qaswarm estimate --agents 3 --plans <N> --devices <all|list|count> --repeat <R>`
   and show the table to the user unchanged. State that token numbers are estimates, that the three agents run on Sonnet, and that browser runs cost nothing but time. Ask: "Approve this run?" and wait for an explicit yes. Do not spawn any agent before that. If the user wants it cheaper, lower plans, repeats or devices and re-estimate.
3. Prepare: make sure the target is reachable (`curl -sI <url>`); create a clean `runs/` directory (move an old one aside, never delete without asking).
4. Spawn the three agents in parallel, in one message, as independent subagents. Each prompt contains only: base URL, scope and off-limits notes, device spec, repeat count, plan budget, and the instruction to work inside `runs/<agent>/` (agent names: `happy-path`, `adversarial`, `a11y-visual`). Do not paste one agent's output or plans into another's prompt, do not tell them the others exist, and do not tell them anything about the app's internals or known bugs.
5. Wait for all three. Check `runs/<agent>/runs.json` exists for each. If one failed, report that and continue with the others only if the user agrees (consensus needs at least two agents to be meaningful).
6. Consensus with deterministic re-run:
   `python -m qaswarm consensus runs/*/runs.json --out reports/consensus.json --rerun 2`
   A finding is CONFIRMED if two or more distinct agents reported the same signature (type, normalized URL path, normalized message), or if its recorded repro steps reproduce it on two fresh re-runs. Everything else stays UNCONFIRMED and is reported as a lead, never as a bug.
7. Regression tests: `python -m qaswarm testgen --consensus reports/consensus.json --out generated_tests/<run-name>`. Tell the user the generated tests are marked `xfail(strict=True)`: CI stays green while the bug is open, and goes red (XPASS) when it is fixed, which is the cue to remove the marker.
8. Report: `python -m qaswarm report --consensus reports/consensus.json --out-dir reports` and, only when you are testing the bundled demo app with its answer key available to YOU (the orchestrator, never to the agents), add `--key benchmark/answer_key.json` and run `python -m qaswarm score`.
9. Present to the user: counts (confirmed / unconfirmed), the confirmed findings table (type, page, devices, reproducibility rate, which agents), the unconfirmed leads, paths of `reports/report.md`, `reports/report.json` and the generated tests. Mention the limits: device emulation is not real devices, and agent output varies run to run.

## Do not

- Do not read agent plans before consensus to "help" them or steer them.
- Do not upgrade an UNCONFIRMED finding to confirmed by judgment; only consensus or reproduction counts.
- Do not edit the application under test.
