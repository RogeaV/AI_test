# Skill: Data Modeling
# Used by: architect

## Purpose
Design data models for the application based on requirements.

## Process
1. Identify entities from requirements
2. Define relationships between entities
3. Choose storage technology based on data access patterns
4. Design schema with proper normalization
5. Plan for data migration if needed

## Entity design rules
- Each entity has a clear identity (ID)
- Relationships are explicit and documented
- Follow 3NF unless denormalization is justified for performance
- Audit fields: created_at, updated_at, deleted_at (soft delete)

## Relationship types
- **One-to-One**: Rare, usually split into separate tables
- **One-to-Many**: Most common (e.g., User -> Posts)
- **Many-to-Many**: Requires junction/association table
- **Self-referencing**: Hierarchical data (e.g., Category tree)

## Storage technology selection
| Pattern | Technology |
|---------|-----------|
| Relational queries | PostgreSQL, MySQL |
| Key-value access | Redis, DynamoDB |
| Document flexibility | MongoDB, Firestore |
| Graph relationships | Neo4j, Amazon Neptune |
| Full-text search | Elasticsearch, Meilisearch |
