# Skill: Test Automation
# Used by: tester

## Purpose
Design and implement test automation frameworks for different testing levels.

## Test pyramid
```
        /  E2E Tests (few)
       /
      /  Integration Tests (moderate)
     /
    /  Unit Tests (many)
   /
  ____________________
```

## Test framework selection criteria
| Criterion | Consideration |
|-----------|-------------|
| Language | Native frameworks preferred |
| Ecosystem | Community, plugins, docs |
| Performance | Execution speed for large suites |
| Parallelization | Can tests run concurrently? |
| Reporting | Clear output and coverage reports |

## Common patterns
- **Page Object Model** (UI testing): Encapsulate UI elements
- **Factory pattern**: Create test fixtures dynamically
- **Data-driven tests**: Same test logic, different input data
- **Parameterized tests**: Run same test with multiple parameters

## Test execution strategy
1. Fast path: Unit tests on every commit (< 2 min)
2. Medium: Integration tests on PR merge (< 10 min)
3. Slow: Full E2E suite nightly or pre-deploy (< 30 min)
