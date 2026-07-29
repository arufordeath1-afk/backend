# Deploying to Vercel — GUI only, no terminal

Everything below is done by clicking in a browser (plus optionally
GitHub Desktop, which is a point-and-click app, not a command line).
`backend/seed_export.sql` is already generated for you — it's the database
schema + all the demo data as plain SQL, ready to paste into Neon's web
SQL editor.

## Step 1 — Get the code onto GitHub (no `git` commands)

**Option A — GitHub Desktop (recommended, handles the folder structure correctly)**
1. Download and install GitHub Desktop: https://desktop.github.com
2. Sign in with your GitHub account.
3. **File → Add local repository** → point it at the unzipped `india-post`
   folder. It'll say "This directory does not appear to be a Git
   repository" — click **create a repository** instead (it's already a git
   repo from the zip, so it should actually just detect it — if it does,
   skip to the next bullet).
4. Click **Publish repository** in the top bar. Name it `india-post`,
   uncheck "Keep this code private" if you don't mind it being public, and
   click **Publish Repository**.

**Option B — GitHub website only**
1. Go to github.com/new, create an empty repo named `india-post` (don't
   add a README).
2. On the new repo's page, click **uploading an existing file**.
3. Drag the entire unzipped `india-post` folder onto the upload box (modern
   browsers preserve the folder structure when you drag a folder, not
   individual files). Wait for it to finish listing files, then scroll down
   and click **Commit changes**.

Either way, you now have your code on GitHub with nothing typed into a
terminal.

## Step 2 — Deploy the backend

1. Go to vercel.com → sign in with GitHub → **Add New → Project**.
2. Find and import the `india-post` repo.
3. Click **Edit** next to Root Directory, type `backend`, confirm.
4. Click **Deploy**. It'll finish "successfully" even though the database
   isn't connected yet — that's expected, ignore any 500 errors from the
   API for now.

## Step 3 — Add a database (Neon, via Vercel's Marketplace — all clicks)

1. Open your new project → **Storage** tab.
2. Click **Connect Store → Neon → Continue**.
3. Follow the prompts (free plan is fine) → **Create**. Vercel automatically
   adds a `DATABASE_URL` environment variable to your project.

## Step 4 — Add your secret key

1. Same project → **Settings → Environment Variables**.
2. Click **Add New**. Key: `SECRET_KEY`. Value: type any long random
   sentence of gibberish — 40+ characters is plenty, it just needs to be
   unpredictable, e.g. `kj3H!qP9xL2m...` (mash the keyboard, that's fine).
3. Save, then go to **Deployments**, click **⋯** on the latest deployment →
   **Redeploy**.

## Step 5 — Load the schema + demo data (paste one file, no terminal)

1. Go to console.neon.tech and sign in (it's the same login as when Vercel
   created the database — or find the "Open in Neon" link from your
   Vercel Storage tab).
2. Open your project → **SQL Editor** in the left sidebar.
3. On your computer, open `backend/seed_export.sql` in any text editor
   (Notepad, TextEdit, VS Code — anything that shows plain text), select
   all, copy.
4. Paste the whole thing into Neon's SQL Editor.
5. Click **Run**. It should finish with no errors and show rows affected.

That single paste creates every table and loads all 51 demo customers,
~4,900 revenue rows, and the 4 demo logins — verified end-to-end before
handing this to you.

## Step 6 — Confirm the backend is live

Open your backend project's URL (shown at the top of its Vercel dashboard
page, looks like `https://india-post-api-xxxx.vercel.app`) and add `/docs`
to the end. You should see the Swagger API documentation page load. If it
does, the backend is fully working.

## Step 7 — Point the frontend at the backend (edit one line, in the browser)

1. Go to your `india-post` repo on GitHub.com, navigate to
   `frontend/index.html`.
2. Click the pencil icon (top right of the file view) to edit it in the
   browser.
3. Press **Ctrl+F / Cmd+F** in your browser and search the page for
   `__API_BASE__`.
4. Replace `__API_BASE__` with your backend URL from Step 6, e.g.:
   ```
   const API_BASE = window.API_BASE || 'https://india-post-api-xxxx.vercel.app';
   ```
5. Scroll to the bottom, click **Commit changes directly to the main
   branch**.

## Step 8 — Deploy the frontend

1. Back on vercel.com → **Add New → Project** → same `india-post` repo
   again.
2. Root Directory: `frontend`. Framework Preset: **Other**.
3. Click **Deploy**.

## Step 9 — Test it

Open the frontend's Vercel URL. Log in:
- Username: `karnataka.circle.rm`
- Password: `circle123`

The dashboard should populate with real numbers.

## Step 10 — Lock down access before sharing the link

Backend project → **Settings → Environment Variables** → edit
`CORS_ORIGINS` → change `*` to your frontend's exact URL from Step 8 →
**Redeploy** the backend one more time.

---

If anything doesn't match what's described here (Vercel and Neon's UI does
shift over time), tell me exactly what you're seeing on screen and I'll
help you find the equivalent button.
