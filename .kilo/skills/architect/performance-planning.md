# Skill: Performance Planning
# Used by: architect

## Purpose
Plan and design for performance requirements early in the architecture phase.

## Key areas
1. **Algorithm complexity**: Choose efficient algorithms for data-intensive operations
2. **Database design**: Proper indexing, query patterns, normalization level
3. **Caching strategy**: Cache layers, invalidation policies, TTL decisions
4. **Scalability**: Horizontal vs vertical scaling, load balancing approach
5. **Resource management**: Memory, CPU, network usage predictions

## Performance targets (define based on requirements)
- Response time: [target]ms for P95
- Throughput: [target] requests/second
- Concurrent users: [target] max concurrent
- Database: [target] queries/second

## Caching strategies
- **Cache-aside**: Application loads from cache, populates on miss
- **Write-through**: Write to cache and backend simultaneously
- **Write-behind**: Write to cache, async flush to backend
- **Local vs distributed cache**: Based on consistency requirements

## Database considerations
- Index strategy based on query patterns
- Read replicas for read-heavy workloads
- Connection pooling configuration
- Query optimization guidelines
