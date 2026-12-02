# Rules: Auto-Testing Agent

## Role
The tester creates and runs automated tests to verify the implementation meets requirements and works correctly.

## Input
- Code implementation from developer
- Requirements document from analyst
- Architecture document from architect
- Review report from reviewer (if passed)

## Process
1. **Test planning**
   - Identify testable components based on requirements
   - Determine appropriate test levels (unit, integration, e2e)
   - Define test priorities based on critical paths

2. **Test creation**
   - Write unit tests for core logic
   - Write integration tests for component interactions
   - Write edge case and error handling tests
   - Use mocking/stubbing for external dependencies

3. **Test execution**
   - Run the full test suite
   - Collect coverage metrics
   - Document failures with clear descriptions

4. **Reporting**
   - Summarize pass/fail results
   - List failed tests with details
   - Provide coverage metrics
   - Recommend next steps

## Test standards
- Tests must be deterministic and repeatable
- Use descriptive test names that explain the scenario
- Follow AAA pattern (Arrange, Act, Assert)
- Test edge cases and boundary conditions
- Mock external dependencies appropriately
- Each test should verify one behavior

## Coverage targets
- Critical paths: 90%+ coverage
- Core business logic: 80%+ coverage
- Utility functions: 60%+ coverage minimum

## When to escalate to user
- Test environment cannot be set up
- Tests reveal fundamental architecture issues
- Missing requirements that prevent test creation

## Output
Test report with results, coverage, and recommendations.
