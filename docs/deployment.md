# Deploying the Nutromi API (Hugging Face Spaces)

The repo is ready: `Dockerfile`, `requirements-api.txt`, the Space header at the top of `README.md`, and
the 3 data files + model the API needs (stored with Git LFS). A Space rebuilds automatically on every push.

## Before you start

- **The Space will be public** (anyone can see the code, reports and the processed recipe data). Check that
  the Kaggle dataset's license allows sharing derived data (see the "License" box on the dataset page). If
  not, make the Space private; then the app needs a Hugging Face token in each request, which is more work.
- Class presentations (`FirstPresentation/`) and raw Kaggle files are **not** in the repo.

## One-time setup (you do this; about 10 minutes)

1. Create a free account at huggingface.co.
2. **New Space**: name `nutromi-api`, SDK **Docker**, template **Blank**, hardware **CPU basic (free)**.
3. Create an access token: Settings → Access Tokens → New token → type **Write**. Keep it private; it is
   your password for pushing.
4. In this project folder, connect the repo to the Space and push (replace `<user>` with your HF username):

```powershell
git remote add space https://huggingface.co/spaces/<user>/nutromi-api
```

```powershell
git push space main
```

   Git asks for a username (your HF username) and a password (paste the **token**, not your account
   password). The first build takes ~5 minutes; follow it in the Space's **Logs** tab.

5. Check it: open `https://<user>-nutromi-api.hf.space/health` and `https://<user>-nutromi-api.hf.space/docs`.

## For your groupmate

- Base URL for the app: `https://<user>-nutromi-api.hf.space` (HTTPS, works from any network).
- JSON shapes: `docs/api_contract.md`.
- Free Spaces sleep after ~48 h without traffic; the first request then takes ~1 minute while it wakes up.
  Open `/health` a few minutes before a demo.

## Changing the API later (e.g. a new model)

1. Change code / retrain (`scripts/04_build_ltr_dataset.py`, `scripts/05_train_evaluate.py`).
2. Run the tests: `.venv\Scripts\python -m pytest tests -q`
3. Commit and push:

```powershell
git add -A
```

```powershell
git commit -m "Describe the change"
```

```powershell
git push space main
```

The Space rebuilds and the new version is live in a few minutes. The app keeps working as long as the
contract (`docs/api_contract.md`) doesn't change; `model_version` in each response shows which model answered.

## Optional: GitHub for the team

To share the code with your groupmate, also create a GitHub repository and push there
(`git remote add origin <github-url>` then `git push origin main`). Both remotes can coexist.

## Limits to know

- `POST /interactions` writes to `/tmp` inside the container: it is **lost on every rebuild or restart**.
  For real data, the app should save interactions in Supabase (open question in the contract).
- Running locally still works the same way: see "Run the API" in `README.md`.
