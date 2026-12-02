# Skill: Code Review
# Used by: reviewer

## Purpose
Perform systematic code review following defined criteria and standards.

## Review checklist

### 1. Correctness
- [ ] Logic matches requirements
- [ ] Edge cases handled
- [ ] Error handling is comprehensive
- [ ] No infinite loops or unbounded recursion
- [ ] Race conditions considered

### 2. Architecture alignment
- [ ] Follows prescribed architecture
- [ ] Component boundaries respected
- [ ] Dependencies are correct direction
- [ ] Appropriate patterns applied

### 3. Code quality
- [ ] Names are descriptive and consistent
- [ ] Functions have single responsibility
- [ ] No code duplication
- [ ] Proper file organization
- [ ] No dead code

### 4. Security
- [ ] Input validated on all boundaries
- [ ] No hardcoded secrets
- [ ] SQL injection prevention (parameterized queries)
- [ ] XSS prevention (output encoding)
- [ ] AuthN/AuthZ in place where needed
- [ ] Sensitive data encrypted at rest and in transit

### 5. Performance
- [ ] Algorithmic complexity appropriate
- [ ] No unnecessary allocations in hot paths
- [ ] Database queries optimized
- [ ] Caching considered where applicable
- [ ] Resource cleanup handled (files, connections, memory)

### 6. Testability
- [ ] Components are loosely coupled
- [ ] Dependencies injectable for mocking
- [ ] Pure functions where possible
- [ ] No tight coupling to globals or singletons

## Severity levels
- **P0 (Critical)**: Must fix before proceeding. Security, correctness, blocking issues
- **P1 (Important)**: Should fix. Quality issues that affect maintainability
- **P2 (Nice-to-have)**: Suggestions for improvement
