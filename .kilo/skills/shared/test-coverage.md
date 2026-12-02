# Skill: Test Coverage
# Used by: tester

## Purpose
Measure and report code coverage to ensure tests adequately exercise the codebase.

## Coverage types
| Type | What it measures | Target |
|------|-----------------|--------|
| Line | Percentage of lines executed | 80%+ |
| Branch | Percentage of branches taken | 80%+ |
| Function | Percentage of functions called | 90%+ |
| Statement | Percentage of statements executed | 85%+ |

## Coverage analysis rules
- High coverage ≠ good tests (verify tests actually assert)
- Focus on critical paths and business logic
- Low coverage modules need test plans, not just more tests
- Mutation testing validates test quality beyond simple coverage

## Coverage report format
```
Component/Coverage:
  Lines: X% (hit Y / total Z)
  Branches: X%
  Functions: X%
  
  Critical gaps:
    - moduleA.functionB: no tests exist
    - moduleC.handlerD: 30% branch coverage
  
  Recommendations:
    - Add tests for: [list]
    - Existing tests verify: [list]
```

## Rules
- Set coverage thresholds per project in config
- Block PR merge if coverage drops below threshold
- Require new code to maintain or improve coverage
- Document legitimate low-coverage areas with justification
