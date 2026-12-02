# Skill: Integration Testing
# Used by: tester

## Purpose
Write and manage integration tests that verify component interactions.

## What to test at integration level
- Module/component boundaries
- API endpoints (request/response cycle)
- Database operations (CRUD, queries)
- External service communication
- File I/O operations
- Event/message processing

## Test strategies
- **Test pyramid**: More unit tests, fewer integration tests
- **Test doubles**: Use real DB in test containers, mock external services
- **Setup/teardown**: Clean state for each test
- **Fixtures**: Reusable test data sets

## Integration test checklist
- [ ] All components involved in the flow are tested together
- [ ] Test data is isolated per test (no cross-contamination)
- [ ] Cleanup happens after each test
- [ ] Network calls are mocked or use test containers
- [ ] Database uses separate test schema

## Common patterns
```
integration_test("feature"):
  setup: clean_state_with_data
  execute: trigger_feature()
  verify: all_expected_changes()
  teardown: cleanup_resources()
```
