# Skill: Integration Testing
# Used by: tester

## Purpose
Verify that system components work correctly together when integrated.

## Integration test levels
| Level | Scope | Example |
|-------|-------|---------|
| Module-to-module | Two or more adjacent modules | Service + Repository |
| Service-to-service | External service calls | App + Database, App + Cache |
| Full pipeline | Complete request flow | HTTP → Controller → Service → DB |

## Design principles
1. Use real dependencies where possible (testcontainers, in-memory databases)
2. Isolate integration tests from unit tests (different test directory/class)
3. Clean up state after each test (transaction rollback, fixtures)
4. Test the contract/interface between components, not internal behavior

## Common test scenarios
```yaml
scenarios:
  happy_path: "Normal flow with valid inputs"
  error_propagation: "Errors bubble through layers correctly"
  timeout_handling: "Timeouts propagate and are handled"
  connection_pool: "Pool exhaustion handled gracefully"
  concurrent_access: "Race conditions in shared resources"
  data_consistency: "Transactions commit/rollback atomically"
```

## Test infrastructure
- **In-memory databases**: H2, SQLite for SQL layers
- **Test containers**: Docker containers for real DB/Redis/etc.
- **Wire mocks**: Intercept HTTP/gRPC calls to external services
- **Fixtures**: Reusable test data setup with cleanup hooks

## Rules
- Integration tests are slower — group by component stability
- Never depend on test execution order between integration tests
- Use separate database per test or wrap in transaction
- Mock only the system boundary, not internal components
- Document which external dependencies are required
