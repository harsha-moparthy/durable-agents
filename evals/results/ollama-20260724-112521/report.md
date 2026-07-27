# Durable Agents — Evaluation Report

- provider: **ollama** (model: `gemma4:31b-it-qat`)
- runs per task: **1**
- generated: 2026-07-24T11:25:21+00:00
- success rule: expected terminal state AND all programmatic checks pass

| task | success | statuses | approvals | mean llm calls | mean tokens (in/out) | mean cost/run | mean wall s |
|---|---|---|---|---|---|---|---|
| rf-battery | 1/1 | success | 0 | 7.0 | 2639/805 | $0.000000 | 85.2 |
| rf-solar | 1/1 | success | 0 | 7.0 | 2393/548 | $0.000000 | 61.7 |
| rf-quantum | 1/1 | success | 0 | 7.0 | 2450/627 | $0.000000 | 68.8 |
| rf-robotics | 1/1 | success | 0 | 7.0 | 2366/488 | $0.000000 | 57.7 |
| rf-coldchain | 1/1 | success | 0 | 7.0 | 2611/804 | $0.000000 | 88.1 |
| rf-edge | 1/1 | success | 0 | 7.0 | 2427/608 | $0.000000 | 67.7 |
| rf-carbon | 1/1 | success | 0 | 7.0 | 2416/562 | $0.000000 | 63.3 |
| f-hello | 1/1 | success | 0 | 4.0 | 1338/240 | $0.000000 | 29.2 |
| f-nested | 1/1 | success | 0 | 4.0 | 1362/277 | $0.000000 | 32.4 |
| f-two | 1/1 | success | 0 | 7.0 | 2338/518 | $0.000000 | 97.6 |
| r-create | 1/1 | success | 0 | 4.0 | 1715/367 | $0.000000 | 100.5 |
| r-create-note | 1/1 | success | 0 | 7.0 | 3207/745 | $0.000000 | 167.2 |
| r-renewal-note | 1/1 | success | 0 | 7.0 | 3209/736 | $0.000000 | 163.2 |
| r-two-accounts | 1/1 | success | 0 | 7.0 | 3244/763 | $0.000000 | 151.4 |
| r-account-plus-file | 1/1 | success | 0 | 7.0 | 2966/798 | $0.000000 | 84.8 |
| g-update | 1/1 | success | 1 | 8.0 | 3581/739 | $0.000000 | 81.1 |
| g-email | 1/1 | success | 1 | 5.0 | 2162/575 | $0.000000 | 60.4 |
| g-email-after-research | 1/1 | success | 1 | 8.0 | 3465/1474 | $0.000000 | 144.9 |
| g-lifecycle-note | 1/1 | success | 1 | 11.0 | 5328/1198 | $0.000000 | 129.0 |
| g-two-emails | 1/1 | success | 2 | 9.0 | 4144/1045 | $0.000000 | 108.6 |
| m-full | 1/1 | success | 0 | 13.0 | 6770/1704 | $0.000000 | 180.6 |
| m-research-records | 1/1 | success | 0 | 7.0 | 2966/801 | $0.000000 | 85.5 |
| m-file-email | 1/1 | success | 1 | 8.0 | 3240/831 | $0.000000 | 87.7 |
| m-pipeline | 1/1 | success | 1 | 11.0 | 4915/1424 | $0.000000 | 145.1 |
| m-crm-flow | 1/1 | success | 1 | 11.0 | 5358/1193 | $0.000000 | 128.3 |
| m-everything | 1/1 | success | 2 | 18.0 | 9159/2083 | $0.000000 | 219.7 |
| e-nomatch | 1/1 | success | 0 | 7.0 | 2300/658 | $0.000000 | 69.8 |
| e-update-missing | 1/1 | aborted | 1 | 5.0 | 2105/634 | $0.000000 | 65.0 |
| e-unparseable | 1/1 | aborted | 0 | 1.0 | 392/139 | $0.000000 | 15.7 |
| e-duplicate-create | 1/1 | success | 0 | 7.0 | 3242/762 | $0.000000 | 82.6 |

**Overall: 30/30 runs succeeded (100.0%). Total list-price cost: $0.0000.**

Failures (if any):
- none
