# Durable Agents — Evaluation Report

- provider: **fake** (model: `fake-deterministic`)
- runs per task: **5**
- generated: 2026-07-24T07:33:29+00:00
- success rule: expected terminal state AND all programmatic checks pass

| task | success | statuses | approvals | mean llm calls | mean tokens (in/out) | mean cost/run | mean wall s |
|---|---|---|---|---|---|---|---|
| rf-battery | 5/5 | success | 0 | 7.0 | 350/140 | $0.000000 | 0.0 |
| rf-solar | 5/5 | success | 0 | 7.0 | 350/140 | $0.000000 | 0.0 |
| rf-quantum | 5/5 | success | 0 | 7.0 | 350/140 | $0.000000 | 0.0 |
| rf-robotics | 5/5 | success | 0 | 7.0 | 350/140 | $0.000000 | 0.0 |
| rf-coldchain | 5/5 | success | 0 | 7.0 | 350/140 | $0.000000 | 0.0 |
| rf-edge | 5/5 | success | 0 | 7.0 | 350/140 | $0.000000 | 0.0 |
| rf-carbon | 5/5 | success | 0 | 7.0 | 350/140 | $0.000000 | 0.0 |
| f-hello | 5/5 | success | 0 | 4.0 | 200/80 | $0.000000 | 0.0 |
| f-nested | 5/5 | success | 0 | 4.0 | 200/80 | $0.000000 | 0.0 |
| f-two | 5/5 | success | 0 | 7.0 | 350/140 | $0.000000 | 0.0 |
| r-create | 5/5 | success | 0 | 4.0 | 200/80 | $0.000000 | 0.0 |
| r-create-note | 5/5 | success | 0 | 7.0 | 350/140 | $0.000000 | 0.0 |
| r-renewal-note | 5/5 | success | 0 | 7.0 | 350/140 | $0.000000 | 0.0 |
| r-two-accounts | 5/5 | success | 0 | 7.0 | 350/140 | $0.000000 | 0.0 |
| r-account-plus-file | 5/5 | success | 0 | 7.0 | 350/140 | $0.000000 | 0.0 |
| g-update | 5/5 | success | 5 | 8.0 | 400/160 | $0.000000 | 0.0 |
| g-email | 5/5 | success | 5 | 5.0 | 250/100 | $0.000000 | 0.0 |
| g-email-after-research | 5/5 | success | 5 | 8.0 | 400/160 | $0.000000 | 0.0 |
| g-lifecycle-note | 5/5 | success | 5 | 11.0 | 550/220 | $0.000000 | 0.0 |
| g-two-emails | 5/5 | success | 10 | 9.0 | 450/180 | $0.000000 | 0.0 |
| m-full | 5/5 | success | 0 | 13.0 | 650/260 | $0.000000 | 0.0 |
| m-research-records | 5/5 | success | 0 | 7.0 | 350/140 | $0.000000 | 0.0 |
| m-file-email | 5/5 | success | 5 | 8.0 | 400/160 | $0.000000 | 0.0 |
| m-pipeline | 5/5 | success | 5 | 11.0 | 550/220 | $0.000000 | 0.0 |
| m-crm-flow | 5/5 | success | 5 | 11.0 | 550/220 | $0.000000 | 0.0 |
| m-everything | 5/5 | success | 10 | 18.0 | 900/360 | $0.000000 | 0.0 |
| e-nomatch | 5/5 | success | 0 | 7.0 | 350/140 | $0.000000 | 0.0 |
| e-update-missing | 5/5 | aborted | 5 | 29.0 | 1450/580 | $0.000000 | 0.0 |
| e-unparseable | 5/5 | success | 0 | 3.0 | 150/60 | $0.000000 | 0.0 |
| e-duplicate-create | 5/5 | success | 0 | 7.0 | 350/140 | $0.000000 | 0.0 |

**Overall: 150/150 runs succeeded (100.0%). Total list-price cost: $0.0000.**

Failures (if any):
- none
