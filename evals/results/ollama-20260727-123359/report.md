# Durable Agents — Evaluation Report

- provider: **ollama** (model: `gemma4:31b-it-qat`)
- runs per task: **1**
- generated: 2026-07-27T12:33:59+00:00
- success rule: expected terminal state AND all programmatic checks pass

| task | success | statuses | approvals | mean llm calls | mean tokens (in/out) | mean cost/run | mean wall s |
|---|---|---|---|---|---|---|---|
| rf-battery | 1/1 | success | 0 | 7.0 | 2639/805 | $0.000000 | 176.6 |
| rf-solar | 1/1 | success | 0 | 7.0 | 2393/548 | $0.000000 | 116.2 |
| rf-quantum | 1/1 | success | 0 | 7.0 | 2450/627 | $0.000000 | 156.0 |
| rf-robotics | 1/1 | success | 0 | 7.0 | 2366/488 | $0.000000 | 144.8 |
| rf-coldchain | 1/1 | success | 0 | 7.0 | 2611/804 | $0.000000 | 155.4 |
| rf-edge | 1/1 | success | 0 | 7.0 | 2427/608 | $0.000000 | 136.9 |
| rf-carbon | 1/1 | success | 0 | 7.0 | 2416/562 | $0.000000 | 171.3 |
| f-hello | 1/1 | success | 0 | 4.0 | 1338/240 | $0.000000 | 79.7 |
| f-nested | 1/1 | success | 0 | 4.0 | 1362/277 | $0.000000 | 61.9 |
| f-two | 1/1 | success | 0 | 7.0 | 2338/518 | $0.000000 | 109.9 |
| r-create | 1/1 | success | 0 | 4.0 | 1708/360 | $0.000000 | 76.7 |
| r-create-note | 1/1 | success | 0 | 7.0 | 3226/775 | $0.000000 | 214.3 |
| r-renewal-note | 1/1 | success | 0 | 7.0 | 3228/740 | $0.000000 | 210.8 |
| r-two-accounts | 1/1 | success | 0 | 7.0 | 3244/771 | $0.000000 | 230.9 |
| r-account-plus-file | 1/1 | success | 0 | 7.0 | 2966/796 | $0.000000 | 224.5 |
| g-update | 1/1 | success | 1 | 8.0 | 3602/785 | $0.000000 | 184.3 |
| g-email | 1/1 | success | 1 | 5.0 | 2146/532 | $0.000000 | 109.7 |
| g-email-after-research | 1/1 | success | 1 | 8.0 | 3450/1394 | $0.000000 | 322.1 |
| g-lifecycle-note | 1/1 | success | 1 | 11.0 | 5328/1129 | $0.000000 | 282.9 |
| g-two-emails | 1/1 | success | 2 | 9.0 | 4122/1025 | $0.000000 | 221.3 |
| m-full | 1/1 | success | 0 | 13.0 | 6708/1728 | $0.000000 | 451.0 |
| m-research-records | 1/1 | success | 0 | 7.0 | 2966/802 | $0.000000 | 165.7 |
| m-file-email | 1/1 | success | 1 | 8.0 | 3231/862 | $0.000000 | 170.7 |
| m-pipeline | 1/1 | success | 1 | 11.0 | 4915/1387 | $0.000000 | 362.2 |
| m-crm-flow | 1/1 | success | 1 | 11.0 | 5360/1215 | $0.000000 | 252.6 |
| m-everything | 1/1 | success | 2 | 18.0 | 9159/2098 | $0.000000 | 501.8 |
| e-nomatch | 1/1 | success | 0 | 7.0 | 2300/658 | $0.000000 | 132.5 |
| e-update-missing | 1/1 | aborted | 1 | 5.0 | 2105/634 | $0.000000 | 150.8 |
| e-unparseable | 1/1 | aborted | 0 | 1.0 | 392/139 | $0.000000 | 43.3 |
| e-duplicate-create | 1/1 | success | 0 | 7.0 | 3242/925 | $0.000000 | 265.9 |

**Overall: 30/30 runs succeeded (100.0%). Total list-price cost: $0.0000.**

Failures (if any):
- none
