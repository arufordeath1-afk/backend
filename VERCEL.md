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
   invocation. So creating the tables and loading data is a **one-time
   step you run through Neon's own web console** (a pre-verified SQL script
   is included — see step 2 below), not something baked into deploy.

Everything else — the API code, the routers, the RBAC — is unchanged.
`backend/pyproject.toml` and `backend/vercel.json` are already set up so
Vercel finds the FastAPI app at `app/main.py` and gives report generation
enough time to run (60s function timeout).

## Steps

### 0. Get the code onto GitHub — no terminal needed

1. Unzip the deliverable on your computer.
2. Go to github.com/new, create a new **empty** repository (don't check
   "add a README" — leave it empty so there's nothing to conflict with).
3. On the new repo's page, click **uploading an existing file**.
4. Open the unzipped `india-post` folder on your computer and **drag the
   `backend` folder, `frontend` folder, and every file at the top level**
   (`render.yaml`, `VERCEL.md`, `.gitignore`, etc.) into the browser upload
   area. Modern GitHub preserves folder structure when you drag folders in,
   not just individual files.
5. Scroll down, click **Commit changes**.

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

### 2. Create the tables and load demo data — no terminal needed

`backend/neon_import.sql` in this repo is a ready-made SQL script (verified
by actually running it against a fresh Postgres and confirming the app logs
in and returns real data). It creates every table and loads the same 51
demo customers, 12 months of revenue, and 4 demo logins as the rest of this
guide. All you do is paste it into a web page:

1. In your Vercel project, go to the **Storage** tab → click into the Neon
   database you created → click **Open in Neon Console** (this jumps you to
   Neon's own dashboard, already pointed at the right database).
2. In the Neon Console's left sidebar, click **SQL Editor**.
3. Open `backend/neon_import.sql` from this repo (on GitHub: click the file,
   then the **Raw** button, then Select All / Copy — or open it in any text
   editor if you downloaded the zip).
4. Paste the entire contents into the Neon SQL Editor and click **Run**.
   It's about 5,000 lines (mostly one line per demo revenue record) — this
   is normal, let it finish; it takes a few seconds.
5. You should see success messages for each statement (CREATE TABLE,
   INSERT, etc.) with no red error text.

If you ever want to wipe and reload the demo data, just paste and run the
same script again — it starts each table with `DROP TABLE IF EXISTS ...
CASCADE` before recreating it, so re-running it is safe and gives you a
fresh copy of the demo data (tested: running it twice in a row leaves
exactly 51 customers, not 102).

### 3. Frontend project

1. On GitHub.com, open `frontend/index.html` in your repo, click the pencil
   (✎) **Edit** icon.
2. Use your browser's find (Ctrl/Cmd+F) to locate:
   `const API_BASE = window.API_BASE || '__API_BASE__';`
   and replace `__API_BASE__` with your backend project's actual URL
   (visible on its Vercel project overview page, e.g.
   `https://india-post-api.vercel.app` — include the `https://`).
3. Click **Commit changes** directly on the `main` branch.
4. Back on vercel.com: **Add New → Project**, same repo, **Root Directory**
   = `frontend`, Framework Preset: **Other** → **Deploy**.

Every future edit works the same way: edit the file in GitHub's web editor,
commit, and Vercel redeploys automatically within a minute or two.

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
