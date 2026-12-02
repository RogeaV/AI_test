# Skill: Tech Selection
# Used by: architect

## Purpose
Select appropriate technologies based on requirements, constraints, and team capabilities.

## Decision framework
1. **Requirements analysis**: What does the system need to do?
2. **Constraints**: What are the limitations (budget, time, skills, infra)?
3. **Options**: List viable candidates for each layer
4. **Evaluation**: Score options against requirements
5. **Decision**: Choose and document rationale

## Technology layers
| Layer | Options to consider |
|-------|-------------------|
| Language | Java, JavaScript, Python, TypeScript, SQL (PostgreSQL) |
| Framework | Based on language ecosystem |
| Database | Relational, Document, Graph, Key-Value |
| Cache | Redis, Memcached |
| Message Queue | RabbitMQ, Kafka, SQS |
| Search | Elasticsearch, Meilisearch, Typesense |
| Infra | Docker, Kubernetes, Serverless |

## Selection criteria (weighted)
1. **Fit for purpose** (30%): Does it solve the problem well?
2. **Team familiarity** (20%): Can we use it effectively?
3. **Ecosystem maturity** (15%): Libraries, community, docs
4. **Performance** (15%): Meets non-functional requirements
5. **Maintainability** (10%): Long-term cost of ownership
6. **Cost** (10%): Licensing, hosting, operational

## Decision documentation format
```yaml
decision: "technology_choice"
context: "Why we need this"
options_evaluated:
  - name: option_name
    pros: ["benefit_1", "benefit_2"]
    cons: ["drawback_1", "drawback_2"]
decision_rationale: "Why the chosen option wins"
```
