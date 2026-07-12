# Privacy baseline

ITR JSON can contain PAN, Aadhaar, contact details, addresses, bank accounts and detailed financial information.

Before production release:

- Host the backend only behind HTTPS.
- Disable request-body and access logging at every proxy and platform layer.
- Do not add analytics, advertising SDKs or crash attachments containing filenames or payloads.
- Keep the API stateless and do not persist uploads or generated PDFs.
- Apply authentication, rate limits, abuse controls and short request timeouts.
- Document the hosting region, retention behavior and subprocessors.
- Obtain a professional privacy/security review and publish a privacy policy.
- Complete the Google Play Data safety declaration accurately.
- Configure the public publisher, privacy contact, support contact and real
  hosting region through the Vercel variables documented in `docs/DEPLOYMENT.md`.
- Verify `/privacy`, `/terms` and `/delete-account` on the final public domain.

The included backend uses per-request temporary files, reads the completed PDF into memory, deletes the temporary directory before responding, disables caching and runs without Uvicorn access logs in Docker. Authenticated account deletion removes saved PDF objects, computation metadata, sessions, feedback and the user record.
