# Skill: API Design
# Used by: architect, developer

## Purpose
Design clean, consistent APIs for component and service communication.

## REST conventions
- **Resources** are nouns, verbs describe actions on resources
- Use proper HTTP methods: GET, POST, PUT, PATCH, DELETE
- Status codes follow RFC 7231
- Versioning in URL: `/api/v1/resource`
- Pluralize resource names: `/users`, not `/user`

## API response format
```json
{
  "data": { ... },
  "meta": {
    "page": 1,
    "per_page": 20,
    "total": 100
  },
  "errors": null
}
```

## Error response format
```json
{
  "errors": [
    {
      "code": "INVALID_INPUT",
      "message": "Email is required",
      "field": "email"
    }
  ]
}
```

## API design checklist
- [ ] Resource names are consistent (nouns, plural)
- [ ] HTTP methods used correctly
- [ ] Status codes appropriate for response
- [ ] Pagination for list endpoints
- [ ] Filtering and sorting supported
- [ ] Authentication required where needed
- [ ] Input validation documented
- [ ] Rate limiting considered
