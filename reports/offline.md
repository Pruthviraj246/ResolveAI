# ResolveAI / offline

- correct = 1
- relevant = 1
- validated = 1
- unsupported = 0
- escalation = 1.0
- tools = 1
- calls = 80
- mean_ms = 75.91
- tokens = None

Case | Outcome | Action | Passed | ms | Notes
---|---|---|---|---|---
1 | review | guard_divisor | True | 95.75 |
2 | review | renew_session | True | 65.14 |
3 | review | grant_reader | True | 65.04 |
4 | review | correct_link | True | 62.41 |
5 | review | wait_window | True | 68.01 |
6 | review | restore_inventory | True | 62.64 |
7 | review | reduce_delay | True | 186.03 |
8 | review | serialize_json | True | 64.11 |
9 | review | set_region | True | 65.38 |
10 | review | restore_pool | True | 62.27 |
11 | review | use_column | True | 62.74 |
12 | review | restore_customer | True | 62.01 |
13 | escalated | None | True | 65.27 |
