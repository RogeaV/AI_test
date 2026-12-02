# Skill: Code Structure
# Used by: developer

## Purpose
Organize code in a clean, maintainable structure following project conventions.

## Common patterns

### Layered architecture
```
src/
├── core/          # Domain logic (independent of tech)
│   ├── models/
│   ├── services/
│   └── domains/
├── adapters/      # Tech-specific implementations
│   ├── repositories/
│   ├── controllers/
│   └── middleware/
├── interfaces/    # External-facing layers
│   ├── routes/
│   └── handlers/
└── shared/        # Utilities, config, constants
```

### Feature-based architecture
```
src/
├── features/
│   ├── feature_a/
│   │   ├── models/
│   │   ├── services/
│   │   ├── repositories/
│   │   └── tests/
│   └── feature_b/
└── shared/
```

## Rules
- Keep layers separate: domain logic should not depend on infrastructure
- Use dependency inversion for testability
- One responsibility per directory
- Index files for public API
- Avoid deep nesting (max 3 levels)
