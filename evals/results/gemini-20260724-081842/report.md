# Durable Agents — Evaluation Report

- provider: **gemini** (model: `gemini-3.5-flash-lite`)
- runs per task: **1**
- generated: 2026-07-24T08:18:42+00:00
- success rule: expected terminal state AND all programmatic checks pass

| task | success | statuses | approvals | mean llm calls | mean tokens (in/out) | mean cost/run | mean wall s |
|---|---|---|---|---|---|---|---|
| rf-battery | 1/1 | success | 0 | 7.0 | 2687/309 | $0.000392 | 7.7 |
| rf-solar | 1/1 | success | 0 | 7.0 | 2312/220 | $0.000319 | 7.2 |
| rf-quantum | 1/1 | success | 0 | 7.0 | 2410/246 | $0.000339 | 7.8 |
| rf-robotics | 1/1 | success | 0 | 7.0 | 2324/217 | $0.000319 | 43.0 |
| rf-coldchain | 0/1 | success | 0 | 7.0 | 2497/277 | $0.000360 | 8.1 |
| rf-edge | 1/1 | success | 0 | 7.0 | 2419/247 | $0.000341 | 16.7 |
| rf-carbon | 1/1 | success | 0 | 7.0 | 2390/244 | $0.000337 | 7.2 |
| f-hello | 1/1 | success | 0 | 4.0 | 1281/114 | $0.000174 | 4.0 |
| f-nested | 1/1 | success | 0 | 4.0 | 1300/125 | $0.000180 | 4.5 |
| f-two | 1/1 | success | 0 | 7.0 | 2231/178 | $0.000294 | 28.5 |
| r-create | 1/1 | success | 0 | 4.0 | 1660/165 | $0.000232 | 4.3 |
| r-create-note | 1/1 | success | 0 | 7.0 | 3129/300 | $0.000433 | 7.5 |
| r-renewal-note | 1/1 | success | 0 | 7.0 | 3136/304 | $0.000435 | 18.1 |
| r-two-accounts | 1/1 | success | 0 | 4.0 | 1895/280 | $0.000302 | 4.2 |
| r-account-plus-file | 1/1 | success | 0 | 7.0 | 2855/300 | $0.000405 | 7.2 |
| g-update | 1/1 | success | 1 | 8.0 | 3460/310 | $0.000470 | 27.4 |
| g-email | 1/1 | success | 1 | 5.0 | 2069/234 | $0.000300 | 5.8 |
| g-email-after-research | 1/1 | success | 1 | 8.0 | 3255/354 | $0.000467 | 33.7 |
| g-lifecycle-note | 1/1 | success | 1 | 9.0 | 4306/427 | $0.000601 | 9.1 |
| g-two-emails | 1/1 | success | 2 | 9.0 | 4002/396 | $0.000559 | 36.8 |
| m-full | 1/1 | success | 0 | 13.0 | 6097/566 | $0.000836 | 14.6 |
| m-research-records | 1/1 | success | 0 | 7.0 | 2726/269 | $0.000380 | 42.1 |
| m-file-email | 1/1 | success | 1 | 8.0 | 3113/295 | $0.000429 | 9.5 |
| m-pipeline | 1/1 | success | 1 | 11.0 | 4668/476 | $0.000657 | 31.5 |
| m-crm-flow | 1/1 | success | 1 | 11.0 | 5231/468 | $0.000710 | 45.8 |
| m-everything | 1/1 | success | 2 | 18.0 | 8723/712 | $0.001157 | 58.1 |
| e-nomatch | 1/1 | success | 0 | 10.0 | 3118/305 | $0.000434 | 10.3 |
| e-update-missing | 0/1 | success | 1 | 6.0 | 2555/241 | $0.000352 | 24.6 |
| e-unparseable | 1/1 | aborted | 0 | 1.0 | 378/36 | $0.000052 | 1.0 |
| e-duplicate-create | 1/1 | success | 0 | 6.0 | 2643/251 | $0.000365 | 6.0 |

**Overall: 28/30 runs succeeded (93.3%). Total list-price cost: $0.0126.**

Failures (if any):
- rf-coldchain run 1 (eval-rf-coldchain-r1-6d9927): checks: ["file_contains coldchain.md ~ 'Cold-Chain Telemetry'"]
- e-update-missing run 1 (eval-e-update-missing-r1-c1cb8a): checks: ['account DoesNotExist-e-update-missing-r1-c1cb8a absent']
