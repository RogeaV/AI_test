# Skill: Requirement Analysis
# Used by: analyst, architect

## Purpose
Analyze and decompose requirements into actionable items.

## Process
1. Identify functional vs non-functional requirements
2. Break down complex requirements into smaller items
3. Prioritize using MoSCoW method (Must/Should/Could/Won't)
4. Define acceptance criteria for each requirement
5. Identify dependencies between requirements

## Output format
```yaml
requirement:
  id: REQ-001
  type: functional | non-functional
  title: "Requirement title"
  description: "Detailed description"
  priority: P0 | P1 | P2
  acceptance_criteria:
    - "Criterion 1"
    - "Criterion 2"
  dependencies:
    - REQ-003
```

## Usage notes
- Use for analyzing incoming tasks and requirements
- Chain to architecture analysis when designing solutions
- Cross-reference with risks during risk assessment
