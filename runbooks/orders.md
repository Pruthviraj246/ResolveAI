# Order investigation handbook
## Pricing exception
500 | division by zero | guard_divisor | Pricing divides the total by zero units
Validate a positive unit count before division. Replay the single-unit fixture with one unit and confirm a price of 120. Quarantine invalid upstream quantities.
## Session authentication
401 | session expired | renew_session | The client reused an expired session
Renew the test session and retry with a fresh credential. Do not log the bearer value. Check expiry separately from access policy.
## Reader permissions
403 | orders.read denied | grant_reader | The operator lacks the order read scope
Confirm entitlement with the owner and grant only orders.read to the lab reader. A fresh session alone cannot add a missing scope.
## Receipt links
404 | order not found | correct_link | The receipt points to a nonexistent order
Compare the lookup ID to the order ledger. Correct the receipt link to order 42 after confirming ownership. Never create a replacement sale.
## Batch rate limiting
429 | quota exhausted | wait_window | The sync consumed its request budget
Honor Retry-After and resume after quota renewal. Replay with one available slot. Bound concurrency to prevent retry storms.
## Inventory availability
503 | inventory offline | restore_inventory | The inventory dependency is unavailable
Restore inventory availability and verify dependency health before replaying fulfillment. Avoid duplicating writes during recovery.
## Client timeout
0 | inventory wait | reduce_delay | Inventory latency exceeds the client deadline
Remove the inventory delay and confirm the lookup completes within 120 ms. Compare downstream spans before changing client deadlines.
## Payload parsing
400 | JSON decode failed | serialize_json | The lookup body is truncated JSON
Serialize a complete JSON object and send it with application/json. Test the parser with a detail flag before retrying.
## Deployment configuration
500 | ORDER_REGION absent | set_region | The worker has no ORDER_REGION setting
Set the required region to west in the worker environment and check configuration health. Add a startup check for missing variables.
## Connection health
500 | pool disconnected | restore_pool | The database pool lost its connection
Reconnect the database pool and verify SELECT 1 before releasing traffic. Avoid retrying non-idempotent operations automatically.
## Schema drift
500 | no such column: price | use_column | The query references price instead of amount
Compare the orders schema to the deployed query. Select the existing amount column. Check the returned unit price without altering the table.
## Orphaned orders
500 | customer join empty | restore_customer | Order 42 references a missing customer
Confirm customer 7 is absent using a left join. Restore the approved customer fixture from backup and recheck order ownership.
