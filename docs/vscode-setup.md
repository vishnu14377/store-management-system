# VS Code development setup

The repository ships a VS Code workspace configuration in `.vscode/` with recommended extensions, tasks, debug configurations and snippets. This guide describes what is there. For a plain terminal workflow, see the Getting started section of the main [README](../README.md).

## Before you start

- `.vscode/settings.json` sets `python.defaultInterpreterPath` to `/root/.venv/bin/python`, the path used in the environment the project was originally built in. Point it at your own virtual environment (for example `backend/.venv/bin/python`).
- The backend reads `backend/.env` (copy `backend/.env.example`) and refuses to start until `JWT_SECRET_KEY` is set there or in the shell. The Setup Project task creates `backend/.env` with a random key when the file does not exist. The frontend reads `frontend/.env` or `frontend/.env.local` (copy `frontend/.env.example`).

## Recommended extensions

VS Code prompts to install the extensions listed in `.vscode/extensions.json`:

- Python: Python, autopep8, Black Formatter, isort, Pylint
- Database: SQLite (alexcvzz), SQLTools with the SQLite driver
- Frontend: Tailwind CSS IntelliSense, Prettier, Auto Rename Tag, TypeScript (nightly)
- General: Error Lens, JSON, YAML

## Tasks

Run with `Ctrl+Shift+P` -> "Tasks: Run Task".

| Task | Command | Working directory |
| --- | --- | --- |
| Setup Project | `scripts/setup.sh` (pip install, yarn install, create `backend/.env` with a random `JWT_SECRET_KEY` if missing, seed via `migrate_to_sqlite.py`, move the DB into `backend/`) | repository root |
| Initialize Database | `python migrate_to_sqlite.py` | repository root |
| Reset Database | `scripts/reset_db.sh` (delete and re-seed the DB) | repository root |
| Start Backend | `uvicorn server:app --host 0.0.0.0 --port 8001 --reload` | `backend/` |
| Start Frontend | `yarn start` | `frontend/` |
| Install Backend Dependencies | `pip install -r requirements-dev.txt` (runtime packages plus pytest, black, isort and flake8) | `backend/` |
| Install Frontend Dependencies | `yarn install` | `frontend/` |
| Build Frontend | `yarn build` | `frontend/` |
| Run Backend Tests | `python -m pytest -q` (needs `pip install -r requirements-dev.txt`; no running server required) | `backend/` |
| Format Python Code | `black backend/` (needs `pip install -r requirements-dev.txt`) | repository root |

The seed scripts (`migrate_to_sqlite.py`, used by Setup Project, Initialize Database and Reset Database, and `populate_sample_data.py`) create two demo logins: `admin_2025` / `admin123` (admin) and `employee01` / `emp123` (employee). Accounts registered in the UI always get the employee role.

## Debug configurations

Defined in `.vscode/launch.json` (Run and Debug view, or `F5`):

- **FastAPI Backend** - runs Uvicorn from `backend/` on port 8001 with reload.
- **React Frontend** - runs `yarn start` in `frontend/`.
- **Launch Full Stack** - starts the "Start Backend" task, then the frontend.
- **Launch Full Stack App** (compound) - FastAPI Backend and React Frontend together.

## Editor settings

- Format on save, Black with an 88-character line length, flake8 linting.
- `*.db` files are associated with SQLite, and SQLTools has a connection named "SpiritStock SQLite" pointing at `backend/liquor_store.db`.
- Tailwind IntelliSense is configured for `clsx`, `cva` and `cn` class helpers.

## Snippets

`.vscode/snippets.code-snippets` provides `fastapi-route`, `react-component`, `tw-card` and `mongo-query` (the last one dates from the earlier MongoDB version of the backend).

## Troubleshooting

- **"Username already exists" on registration** - usernames are unique. Pick another one, or run the Reset Database task (this removes all users).
- **List existing users** - from `backend/`:

  ```bash
  python3 -c "
  import asyncio, aiosqlite
  async def check():
      async with aiosqlite.connect('liquor_store.db') as db:
          async with db.execute('SELECT username FROM employees') as cursor:
              print('Existing users:', [u[0] for u in await cursor.fetchall()])
  asyncio.run(check())
  "
  ```

- **Database not found** - the server creates tables on startup in `liquor_store.db` relative to its working directory; seed it with one of the scripts above.
- **Frontend cannot reach the API** - check that `REACT_APP_BACKEND_URL` is set in `frontend/.env` and restart `yarn start` (the value is read at build time).
