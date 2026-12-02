# Skill: End-to-End Testing
# Used by: tester

## Purpose
Verify complete user workflows across all system layers, simulating real user interactions.

## E2E test characteristics
- Tests full stack: UI → API → Database → External services
- Simulates real user scenarios and navigation flows
- Runs in an environment that mirrors production
- Fewer tests than integration/unit (per test pyramid)

## Test design approach
```yaml
design_principles:
  priority_by_frequency: "Test features used daily by users"
  critical_paths_first: "Auth, payment, core workflows"
  independent_suites: "Each test sets up and tears down its own state"
  data_isolation: "Unique test accounts/IDs per run"
```

## Common E2E scenarios
| Scenario | Description | Priority |
|----------|-------------|----------|
| User registration | Signup → email verification → login | High |
| Authentication flow | Login, logout, password reset | High |
| Core business workflow | Main feature path from start to finish | High |
| Error handling | Invalid inputs, network failures, timeouts | Medium |
| Cross-browser compatibility | Test on target browsers | As needed |

## Page Object Model pattern
```python
class LoginPage:
    def __init__(self, driver):
        self.driver = driver
    
    def enter_username(self, username):
        self.driver.find_by_id("username").fill(username)
    
    def enter_password(self, password):
        self.driver.find_by_id("password").fill(password)
    
    def click_login(self):
        self.driver.find_by_id("login-btn").click()

# Usage
page = LoginPage(driver)
page.enter_username("test@example.com")
page.enter_password("secure123")
page.click_login()
assert page.is_logged_in()
```

## Test execution strategy
1. **Smoke tests**: Critical path run on every deploy (< 5 min)
2. **Full E2E suite**: Nightly or pre-release (< 30 min)
3. **Selective runs**: Feature-specific tests for new PRs

## Infrastructure requirements
- Dedicated test environment matching production config
- Test data management (seed scripts, cleanup jobs)
- Browser/container runtime for UI tests
- Parallel execution support for large suites

## Rules
- Write E2E tests from a user's perspective, not implementation detail
- Each test must be independently runnable
- Avoid shared mutable state between tests
- Use fixtures for common setup/teardown
- Record screenshots/video on failure for debugging
- Flag flaky tests immediately and fix before ignoring
