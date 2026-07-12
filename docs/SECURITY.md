# Security and privacy

ITR JSON can contain PAN, Aadhaar, addresses, contact data, bank accounts and a
complete financial profile. Treat it as highly sensitive personal data.

The implementation uses request-size limits, strict JSON parsing, masked preview
data, no-store response headers, CORS allowlists, rate limiting, scrypt password
hashing, short-lived signed access tokens, rotating persisted refresh sessions
and optional private encrypted S3/R2 PDF storage. Android uses the Storage Access
Framework, disables application backup and keeps generated files in its cache
until the user saves or shares them.

Before production:

1. Set a random `JWT_SECRET` of at least 32 bytes; never use the development value.
2. Use managed PostgreSQL and private object storage with least-privilege keys.
3. Terminate TLS at the hosting platform and restrict `CORS_ALLOWED_ORIGINS`.
4. Disable body, multipart, filename and authorization-header logging at proxies.
5. Add malware scanning and a distributed rate limiter before high-volume use.
6. Establish retention/deletion procedures and a breach response process.
7. Commission a professional privacy, security and Indian-law review.

This project does not claim Income Tax Department or Chartered Accountant
affiliation. Do not use government seals, emblems, names or designs that could
mislead users about the source of the service.
