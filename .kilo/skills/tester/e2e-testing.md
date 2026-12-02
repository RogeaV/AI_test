# Skill: E2E Testing
# Used by: tester

## Purpose
Design and implement end-to-end tests that verify complete user workflows.

## What to test at E2E level
- Critical user journeys (onboarding, checkout, auth flow)
- Cross-module workflows
- Integration points with external systems
- Error scenarios in real usage context

## E2E testing rules
- Test user behavior, not implementation details
- Focus on happy paths for critical flows
- Include key error/edge case paths
- Use realistic test data (not minimal stubs)

## E2E test structure
```
describe("User journey: [name]"):
  - should complete the full flow successfully
  - should show appropriate errors when interrupted
  - should handle concurrent users correctly
```

## Test environment requirements
- Isolated from production data
- Reproducible state (seeding/reset between tests)
- Same config as production (or clearly different with notes)
- Version-matched dependencies

## Flaky test prevention
- Explicit waits, not arbitrary sleep()
- Clean up state after each test
- Use unique identifiers for test data
- Retry only specific transient failures
- Log context when flaky tests fail
