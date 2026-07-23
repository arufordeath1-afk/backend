# Deploying to Vercel

Vercel can run this FastAPI backend as Python Serverless Functions, and the
`frontend/index.html` dashboard as a static site. Read the constraints below
first — Vercel is a genuinely different shape of platform than Render/a VPS,
and two things about this app need to change to fit it.

## What has to change for Vercel specifically

1. **SQLite is out.** Vercel functions are stateless and ephemeral — any
   file written to disk (including a SQLite `.db` file) disappears the
   moment the function instance recycles, which happens constantly. You
   need a real external Postgres. Use the **Neon** integration from the
   Vercel Marketplace (Vercel's own Postgres offering was discontinued in
   2025 in favor of this) — it's genuinely one click and injects
   `DATABASE_URL` into your project automatically, matching what this app
   already reads from the environment.

2. **No persistent "start command."** Render/Docker run one long-lived
   process where a start command can run migrations and seed data once on
   boot. Vercel has no equivalent — every request is its own function
   invocation. So migrations and seeding are a **one-time manual step** you
   run locally against the remote database (instructions below), not
   something baked into deploy.

Everything else — the API code, the routers, the RBAC — is unchanged.
`backend/pyproject.toml` and `backend/vercel.json` are already set up so
Vercel finds the FastAPI app at `app/main.py` and gives report generation
enough time to run (60s function timeout).

## Steps

### 1. Backend project

1. On vercel.com: **Add New → Project**, import your GitHub repo.
2. Set **Root Directory** to `backend`.
3. Framework Preset should auto-detect Python. Leave build/output settings
   as detected.
4. Deploy once (it'll come up, just without a working database yet).
5. Go to the project's **Storage** tab (or **Integrations**) → add **Neon**
   from the Marketplace → create a database. This injects `DATABASE_URL`
   (and a few Neon-specific variants) into your project's environment
   variables automatically.
6. Add one more environment variable yourself: `SECRET_KEY` — any long
   random string (`openssl rand -hex 32` works).
7. Redeploy (Vercel → Deployments → ⋯ → Redeploy) so the function picks up
   the new env vars.

### 2. Run migrations + seed the database (one-time, from your machine)

```bash
cd backend
npm i -g vercel        # if you don't have the CLI
vercel link            # link this folder to the Vercel project you just made
vercel env pull .env.vercel

# Load DATABASE_URL from that file into your shell, then:
export $(grep DATABASE_URL .env.vercel | xargs)
pip install -r requirements.txt
python -m alembic upgrade head
python -m app.seed_data
```

Re-run `python -m app.seed_data --force` if you ever want to wipe and
reseed. Do **not** put seeding in a build step — it would run on every
deploy and `--force` would wipe production data.

### 3. Frontend project

1. **Add New → Project** again, same repo, **Root Directory** = `frontend`.
2. Framework Preset: **Other** (it's a single static HTML file).
3. Before deploying, edit `frontend/index.html` locally: find
   `const API_BASE = window.API_BASE || '__API_BASE__';` and replace
   `__API_BASE__` with your backend project's actual URL (visible on its
   Vercel project overview page, e.g. `https://india-post-api.vercel.app`).
   Commit and push — Vercel redeploys the frontend automatically.

### 4. Lock down CORS

Once you know the frontend's real `.vercel.app` URL (or custom domain), set
`CORS_ORIGINS` on the **backend** project's environment variables to that
exact URL instead of leaving it as `*`.

## Things worth knowing before you rely on this

- **Cold starts**: Hobby-tier functions sleep between requests and take a
  moment to wake up — similar experience to Render's free tier, different
  mechanism.
- **Connection pooling**: `app/database.py` already detects Vercel's
  environment (`VERCEL=1`, set automatically) and switches off
  application-level connection pooling, since a pool doesn't survive
  between separate function invocations anyway. It relies on Neon's own
  pooled endpoint instead — make sure the `DATABASE_URL` Neon injects is
  the **pooled** one (Neon's integration does this by default; if you ever
  swap in a different Postgres provider, look for its pgbouncer/pooled
  connection string specifically).
- **Excel upload size**: large files processed synchronously inside a
  60-second function timeout could time out on very large spreadsheets.
  Fine for typical circle-office upload sizes; if you expect much larger
  files, that's exactly the kind of job Vercel isn't built for — Render/a
  VPS with a real background worker would handle it better.
- Two separate Vercel projects (frontend + backend) is simpler and more
  reliable than trying to combine them into one project with rewrites —
  that's why the instructions above use two.
