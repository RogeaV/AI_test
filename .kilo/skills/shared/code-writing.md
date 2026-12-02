# Skill: Code Writing
# Used by: developer, architect

## Purpose
Write clean, maintainable code following project conventions.

## General rules
- Follow the language's idiomatic style guide
- Use meaningful names (functions should be verbs, variables should be nouns)
- Keep functions small and focused on one responsibility
- DRY principle but don't over-engineer abstractions
- Code should read like well-written prose

## File organization
- One module/class per file when possible
- Group related functionality together
- Use index files to expose public API
- Follow established naming conventions:
  - Files: snake_case or kebab-case (language dependent)
  - Classes: PascalCase
  - Functions/variables: camelCase or snake_case (language dependent)
  - Constants: SCREAMING_SNAKE_CASE

## Documentation
- Document public interfaces and complex logic
- Keep comments explaining "why", not "what"
- Use inline docs for function signatures and parameters

## Code review checklist before sending
- [ ] No syntax errors
- [ ] Proper error handling
- [ ] Input validation present
- [ ] Imports organized correctly
- [ ] No commented-out code
- [ ] Consistent formatting
