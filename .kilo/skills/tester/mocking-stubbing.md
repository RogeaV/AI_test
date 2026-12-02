# Skill: Mocking & Stubbing
# Used by: tester

## Purpose
Create test doubles (mocks, stubs, fakes) to isolate code under test.

## Test double types

### Stub
- Provides predetermined responses
- Used for dependencies that return data
- Doesn't verify interactions

### Mock
- Verifies interactions (called with what args, how many times)
- Used to assert dependency calls
- Raises errors if expectations not met

### Fake
- Working implementation with simplified logic
- E.g., in-memory database instead of real DB
- Used when full mock is too complex

## Selection rules
| Need | Use |
|------|-----|
| Provide data for SUT | Stub |
| Verify calls were made | Mock |
| Simulate dependency behavior | Fake |
| External API | Mock with recorded responses |
| Database | Test container or in-memory DB |

## Mocking best practices
- Prefer real dependencies when easy (test containers > mocks)
- Mock only external/unstable dependencies
- Keep mocks close to the production interface
- Don't mock the SUT itself
- Use fixture files for complex data responses

## Anti-patterns to avoid
- Mock hell: too many mocks make tests fragile
- Over-specifying expectations on mocks
- Mocking internals instead of public interfaces
- Tests that only verify the mock, not the SUT
