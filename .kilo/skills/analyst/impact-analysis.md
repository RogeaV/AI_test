# Skill: Impact Analysis
# Used by: analyst

## Purpose
Assess the potential impact of changes and requirements across stakeholders, system components, and timelines.

## Analysis dimensions
1. **Scope impact**: How many components/modules are affected
2. **Stakeholder impact**: Which user groups are affected
3. **Technical impact**: Infrastructure, data model, API surface changes
4. **Timeline impact**: Estimated additional effort and schedule effect

## Impact scoring
| Dimension | Score 1 (Low) | Score 3 (Medium) | Score 5 (High) |
|-----------|---------------|-------------------|-----------------|
| Scope | Single module | Cross-module | System-wide |
| Stakeholders | One group | Multiple groups | All users/regulators |
| Technical | UI change only | API/data changes | Infrastructure change |
| Timeline | < 1 day | 1-5 days | > 5 days |

## Output format
```yaml
impact:
  summary: "Brief description of impact"
  dimensions:
    scope: { score: N, detail: "..." }
    stakeholders: { score: N, detail: "..." }
    technical: { score: N, detail: "..." }
    timeline: { score: N, detail: "..." }
  total_risk: P0 | P1 | P2
  mitigations:
    - "Mitigation action 1"
    - "Mitigation action 2"
```

## Rules
- Conduct impact analysis before committing to requirements
- Update impact when scope changes are requested
- Share high-impact findings with stakeholders early
- Low total score (< 8): proceed. Medium (8-14): extra caution. High (> 14): require approval
