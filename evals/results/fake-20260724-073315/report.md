# Durable Agents — Evaluation Report

- provider: **fake** (model: `fake-deterministic`)
- runs per task: **2**
- generated: 2026-07-24T07:33:15+00:00
- success rule: expected terminal state AND all programmatic checks pass

| task | success | statuses | approvals | mean llm calls | mean tokens (in/out) | mean cost/run | mean wall s |
|---|---|---|---|---|---|---|---|
| rf-battery | 2/2 | success | 0 | 7.0 | 350/140 | $0.000000 | 0.0 |
| g-email | 2/2 | success | 2 | 5.0 | 250/100 | $0.000000 | 0.0 |
| e-update-missing | 2/2 | aborted | 2 | 29.0 | 1450/580 | $0.000000 | 0.0 |
| e-duplicate-create | 2/2 | success | 0 | 7.0 | 350/140 | $0.000000 | 0.0 |

**Overall: 8/8 runs succeeded (100.0%). Total list-price cost: $0.0000.**

Failures (if any):
- none
