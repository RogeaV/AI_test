# Skill: Logging
# Used by: developer

## Purpose
Implement consistent logging for debugging, monitoring, and auditing.

## Log levels
| Level | When to use | Example |
|-------|------------|---------|
| DEBUG | Detailed diagnostic info | Request parameters, loop iterations |
| INFO | Normal operational events | Service started, user logged in |
| WARN | Unusual but handled situations | Retry attempt, deprecated API used |
| ERROR | Errors that were handled | Exception caught, operation failed |
| CRITICAL | System-level failures | Database unreachable, out of memory |

## Log format
```
{timestamp} {level} {component} {message} {context}
```

Example:
```
2024-01-15T10:30:00Z ERROR UserService Failed to find user id=12345 component=user-service duration_ms=45
```

## Rules
- Use structured logging (JSON) for machine parsing
- Include request ID for traceability
- Never log sensitive data (passwords, tokens, PII)
- Set appropriate log level per environment
- Use correlation IDs across service boundaries
- Keep messages concise and actionable
- Don't use logging as a substitute for proper error handling

## Log aggregation considerations
- Centralize logs from all components
- Enable search by request ID, user ID, component
- Set log retention policies
- Alert on critical patterns (error rate spikes)
