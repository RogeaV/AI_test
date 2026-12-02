# Skill: Mocking & Stubbing
# Used by: tester

## Purpose
Control dependencies during testing to isolate the unit under test.

## When to mock
- External services (APIs, databases, file systems)
- Time-dependent behavior (use frozen time instead)
- Non-deterministic behavior (random, UUID generation)
- Slow operations (network calls, heavy computation)

## Mock types
| Type | Purpose | Example |
|------|---------|---------|
| **Stub** | Provide return values | `db.get() → null` |
| **Mock** | Verify interactions | `verify(repo.save(), times=1)` |
| **Fake** | Lightweight real implementation | In-memory database, fake email sender |
| **Spy** | Record calls on real object | Wrap real service, assert call count |

## Common stub patterns
```python
# Stub: provide return values
def make_user_service():
    repo = Mock()
    repo.get.return_value = User(id=1, name="test")
    return UserService(repo)

# Spy: verify interactions
repo = Mock(spec=UserRepository)
service.create_user(data)
repo.save.assert_called_once()
```

## Verify patterns
```python
# Exact call
mock.method.assert_called_with(arg1, arg2)

# At least once
mock.method.assert_called_once()

# Never called
mock.method.assert_not_called()

# Call count
assert mock.method.call_count == 3

# With any args
mock.method.assert_called_with(...)
```

## Rules
- Mock at the boundary of your system, not inside it
- Prefer fakes over mocks when feasible (more realistic)
- Don't mock everything — only what's hard to control or slow
- Verify behavior, not implementation details
- Keep mocks simple; complex mocks indicate design problems
- Use dependency injection to make mocking possible

## Anti-patterns to avoid
- Mocking the object under test
- Creating mocks that require maintenance burden
- Using mocks to hide missing assertions
- Over-specifying interaction expectations (use verifications sparingly)
