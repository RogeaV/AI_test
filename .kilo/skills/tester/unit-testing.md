# Skill: Unit Testing
# Used by: tester

## Purpose
Write and manage unit tests for individual components and functions.

## Test writing guidelines

### Test structure (AAA pattern)
```
Given: [preconditions]
When: [action]
Then: [expected outcome]
```

### Naming convention
`test_<scenario>_<when>_<expected>`
Example: `test_user_login_with_invalid_password_returns_error`

### What to test
- All public methods/functions
- Edge cases (empty, null, max values, etc.)
- Error paths and exception handling
- Boundary conditions
- Business rules validation

### What NOT to test
- Framework/library behavior
- Simple getters/setters without logic
- Things that are tested at integration level

### Test isolation
- Each test must be independent
- Use fixtures for shared setup
- Mock external dependencies (DB, network, filesystem)
- Never rely on test execution order

## Example structure
```
describe("ComponentName"):
  describe("methodName"):
    - should return expected_value when input is valid
    - should throw error when input is invalid
    - should handle edge case: empty_input
    - should handle edge case: max_value
```
