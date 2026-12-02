# Skill: Error Handling
# Used by: developer

## Purpose
Implement robust error handling strategies for reliable applications.

## Error types
- **Expected errors**: Validation failures, not-found, etc.
- **Unexpected errors**: Bugs, exceptions, system failures
- **External errors**: API failures, timeouts, network issues

## Error handling patterns

### Try-catch with context
```python
try:
    result = do_work(input)
except SpecificError as e:
    log.error(f"Work failed for input={input}: {e}")
    raise ApplicationError("Cannot process request", cause=e)
```

### Result pattern (no exceptions for expected cases)
```typescript
function work(input): Result<Output, Error> {
    if (!isValid(input)) {
        return Err(ValidationError("Invalid input"))
    }
    return Ok(doWorkImpl(input))
}
```

### Retry with backoff
- Immediate retry: 1 attempt after short delay
- Exponential backoff: delays = [1s, 2s, 4s, 8s]
- Circuit breaker for persistent failures

## Rules
- Catch specific exceptions, never bare except/catch-all without logging
- Include context in error messages (what input caused the error)
- Never swallow errors silently
- Distinguish between user-facing and internal errors
- Log enough context for debugging but no sensitive data
- All entry points should have error handlers
