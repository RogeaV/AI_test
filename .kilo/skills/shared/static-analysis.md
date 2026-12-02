# Skill: Static Analysis
# Used by: reviewer, tester

## Purpose
Perform static analysis on code to find issues without execution.

## Analysis areas

### Syntax and structure
- Check for syntax errors
- Verify import/export correctness
- Validate file structure alignment with architecture

### Code smells detection
- Long functions (>50 lines)
- Too many parameters (>4)
- Deep nesting (>3 levels)
- God classes (>500 lines)
- Feature envy (function uses another class's data more than its own)

### Type safety
- Check for type mismatches
- Verify null/undefined handling
- Validate generic type usage

### Pattern matching
- Identify duplicated code patterns
- Flag anti-patterns (god function, feature envy, etc.)
- Suggest refactoring opportunities

## Usage
```
Run static analysis on: [file_paths]
Focus areas: [correctness | quality | security | performance]
Expected issues: P0 / P1 / P2
```
