# Deploying the Nutromi API (GitHub + Render, free)

The repo is ready: `Dockerfile`, `render.yaml` (Render settings), `requirements-api.txt`, and the 3 data files
+ model the API needs. The API was slimmed to fit Render's free 512 MB instance: ~385 MB after startup,
~430 MB peak (measured locally with 90 mixed requests). Render rebuilds automatically on every push.

Once deployed, the API runs on Render's servers: **your laptop can be off**.

## Before you start

- Render deploys from a **GitHub** repository. A **private** GitHub repo works (Render asks for access to
  it), so the code and processed recipe data don't have to be public. The API URL itself is public.
- Class presentations (`FirstPresentation/`) and raw Kaggle files are **not** in the repo.

## One-time setup (you do this; about 15 minutes)

1. **GitHub**: create a free account if needed, then a **new repository** named `nutromi` (Private, *no*
   README/license, so it starts empty).
2. Connect this folder to it and push (replace `<user>` with your GitHub username):

```powershell
git remote add origin https://github.com/<user>/nutromi.git
```

```powershell
git push -u origin main
```

   A browser window asks you to sign in to GitHub the first time.

3. **Render**: create a free account at render.com (sign up with GitHub is easiest).
4. In Render: **New → Blueprint** → pick the `nutromi` repo → it reads `render.yaml` and shows one free web
   service, `nutromi-api` → **Apply**. The first build takes ~5–10 minutes (Logs tab).
5. Check it: open `https://nutromi-api.onrender.com/health` (Render shows the exact URL at the top of the
   service page; it may add a suffix if the name is taken) and `/docs` for the interactive page.

## For your groupmate

- Base URL for the app: **`https://nutromi-api.onrender.com`** (live since 2026-11-28; HTTPS, any network).
- JSON shapes: `docs/api_contract.md`.
- **The free instance sleeps after 15 minutes without requests**; the next request takes ~1 minute while it
  wakes up, then it's fast again. In the app, use a long timeout (60–90 s) and a "waking up the server…"
  message on the first call. Before a demo, open `/health` a couple of minutes early.
- Responses are slower than on a laptop (the free instance has a small CPU): expect ~0.5–2 s per request.
- While developing, she can also use your laptop on the same Wi-Fi (`README.md` → "Run the API").

## Changing the API later (e.g. a new model)

1. Change code / retrain (`scripts/04_build_ltr_dataset.py`, `scripts/05_train_evaluate.py`).
2. Run the tests: `.venv\Scripts\python -m pytest tests -q`
3. Commit and push; Render redeploys automatically:

```powershell
git add -A
```

```powershell
git commit -m "Describe the change"
```

```powershell
git push
```

The app keeps working as long as the contract (`docs/api_contract.md`) doesn't change; `model_version` in each
response shows which model answered. If a change adds a lot of data, re-check memory stays under 512 MB.

## Limits to know

- 750 free instance hours per month per Render account (enough for one service running all month).
- `POST /interactions` writes to `/tmp` inside the container: it is **lost on every redeploy, restart or
  sleep**. For real data, the app should save interactions in Supabase (open question in the contract).
- Free plans change; if Render's free tier changes, the same `Dockerfile` runs on Koyeb, Google Cloud Run or
  any Docker host.
