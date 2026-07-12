# Deployment

## Backend on Render

The root `render.yaml` defines the Docker web service.

1. Push the repository to GitHub and create a Render Blueprint from it.
2. Create a managed PostgreSQL database and set its internal URL as
   `DATABASE_URL`.
3. Set `CORS_ALLOWED_ORIGINS` to the exact web origins, separated by commas.
4. Configure the optional private R2/S3 variables only if saved history is used.
5. Deploy, then verify `/health`, `/v1/forms`, `/v1/inspect` and `/v1/generate`.

Render generates `JWT_SECRET` from the blueprint. Never expose database or
object-storage credentials through `VITE_*` variables.

## Web on Vercel

Import `app/web` as the project root, use `npm run build`, and publish `dist`.
Set:

```text
VITE_API_BASE_URL=https://itr-computation.onrender.com
VITE_PUBLISHER_NAME=Yuvraj Singh
VITE_PRIVACY_EMAIL=singhyuvr.aj1211.ys@gmail.com
VITE_SUPPORT_EMAIL=singhyuvr.aj1211.ys@gmail.com
VITE_PUBLISHER_COUNTRY=India
VITE_WEBSITE_URL=https://itr-computation.vercel.app
VITE_HOSTING_REGION=Oregon, United States (Render US West), with the website delivered through Vercel
VITE_DATABASE_PROVIDER=Not configured
VITE_OBJECT_STORAGE_PROVIDER=Not configured
VITE_POLICY_EFFECTIVE_DATE=13 July 2026
```

Add the final Vercel domain to the backend CORS allowlist. `vercel.json` provides
SPA routing and baseline browser security headers.

The web build deliberately displays a publication warning on `/privacy` until
all publisher/contact/hosting variables are present. `/delete-account` provides
both authenticated immediate deletion and an email request route for users who
cannot sign in.

## Android release

The default production API is `https://itr-computation.onrender.com`. Generate a
signed Android App Bundle with an owner-controlled upload key, test it through a
Play internal track, host a complete public privacy policy, and complete Play's
Data safety declaration accurately. The generated release bundle in this
repository is intentionally unsigned.
