# Skill: Unit Testing
# Used by: tester

## Purpose
Design and write unit tests for individual functions, methods, and classes.

## Test design principles
1. **AAA pattern**: Arrange → Act → Assert
2. **One assertion per concept**: Each test verifies one behavior
3. **Descriptive names**: `test_methodname_condition_expected_result`
4. **Deterministic**: No randomness, no external dependencies, repeatable

## Unit test structure
```python
def test_create_user_invalid_email():
    # Arrange
    service = UserService(repo=MockRepo())
    
    # Act & Assert
    with pytest.raises(ValidationError) as exc:
        service.create_user({"email": "invalid"})
    
    assert "Invalid email format" in str(exc.value)
```

## Coverage targets
- **Critical paths**: 90%+ coverage required
- **Core business logic**: 80%+ coverage required
- **Utilities/helpers**: 60%+ minimum
- **Edge cases**: Every public method must have boundary-value tests

## What to test
- Valid inputs → expected output
- Invalid inputs → proper error/exception
- Boundary values (min, max, empty, null)
- State transitions
- Error recovery paths

## What NOT to mock
- Domain logic that is under test
- Third-party libraries unless external call (use real implementation when feasible)

## Common anti-patterns to avoid
- Testing implementation details instead of behavior
- Tests that depend on execution order
- Assertions in loops without clear per-iteration intent
- Using assertions for input validation (use preconditions)
