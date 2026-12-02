# Skill: Security Audit
# Used by: reviewer

## Purpose
Systematically check code for security vulnerabilities.

## OWASP Top 10 checks

### 1. Injection (SQL, NoSQL, OS command, LDAP)
- All user input must be parameterized before DB queries
- No string concatenation in SQL/NOSQL commands
- Command-line inputs validated and escaped
- ORM used where possible

### 2. Broken Authentication
- Passwords hashed with strong algorithm (bcrypt, argon2)
- Session tokens secure and rotated
- Rate limiting on auth endpoints
- Multi-factor auth considered for sensitive operations

### 3. Sensitive Data Exposure
- No secrets in code or config files
- TLS for all network communication
- Sensitive data encrypted at rest
- Logs don't contain PII or credentials

### 4. XML External Entities (XXE)
- XML parsers configured to disable external entities
- Alternative formats preferred over XML when possible

### 5. Broken Access Control
- Check permissions on every request
- No client-side-only authorization
- IDOR prevention (user can only access their own resources)

### 6. Security Misconfiguration
- Default configs changed
- Unnecessary features disabled
- CORS properly configured
- Security headers present

### 7. Cross-Site Scripting (XSS)
- Output encoding on all dynamic content
- Content-Security-Policy header
- No eval() or innerHTML with user input
- Sanitization libraries used

### 8. Insecure Deserialization
- Validate deserialized data type
- Use safe formats (JSON over serialized objects)
- Integrity checks on untrusted deserialization

### 9. Using Components with Known Vulnerabilities
- Dependencies audited regularly
- Pin versions in lock files
- Automated dependency scanning

### 10. Insufficient Logging & Monitoring
- Security events logged (auth failures, access denials)
- Log integrity protected
- Alerting on suspicious patterns
- No sensitive data in logs

## Remediation priority
- P0: Any injection or auth bypass vulnerability
- P1: Data exposure or access control issues
- P2: Misconfiguration or logging gaps
