# Skill: System Design
# Used by: architect, developer

## Purpose
Design system architecture following established patterns and best practices.

## Process
1. Analyze requirements for architectural drivers
2. Select appropriate architectural pattern (layered, microservices, hexagonal, etc.)
3. Define component boundaries and interfaces
4. Design data flow between components
5. Document technology choices with rationale

## Architectural patterns
- **Layered**: Good for traditional web apps with clear separation of concerns
- **Hexagonal/Ports & Adapters**: Good for domain-driven design
- **Microservices**: Only when justified by scale and team size
- **Clean Architecture**: When business logic independence is critical

## Output format
```yaml
architecture:
  pattern: "pattern_name"
  components:
    - name: component_name
      responsibility: "what it does"
      dependencies: [component_b]
      interfaces:
        - input: interface_type
          output: interface_type
  data_flow:
    - from: source
      to: target
      description: "how data flows"
```

## Rules
- Prefer composition over inheritance
- Design for testability
- Consider failure modes and resilience
- Document assumptions explicitly
