# Durable Agents — Evaluation Report

- provider: **ollama** (model: `gemma4:31b-it-qat`)
- runs per task: **1**
- generated: 2026-07-24T10:33:31+00:00
- success rule: expected terminal state AND all programmatic checks pass

| task | success | statuses | approvals | mean llm calls | mean tokens (in/out) | mean cost/run | mean wall s |
|---|---|---|---|---|---|---|---|
| rf-coldchain | 1/1 | success | 0 | 7.0 | 2611/804 | $0.000000 | 86.4 |
| e-update-missing | 1/1 | aborted | 1 | 5.0 | 2110/622 | $0.000000 | 64.6 |
| g-email | 1/1 | success | 1 | 5.0 | 2162/556 | $0.000000 | 59.2 |

**Overall: 3/3 runs succeeded (100.0%). Total list-price cost: $0.0000.**

Failures (if any):
- none
