# Repository Guidelines

## Project Structure & Module Organization
Application logic lives in `bot.py` and `fastapi_app.py`, with reusable services under `services/` and shared domain models in `models/` and `sqlalchemy_models.py`. Telegram-specific flows sit in `aiogram_handlers.py` and `handlers.py`, while HTTP routers and admin panel code reside in `api_routers/` and `admin-panel/`. Frontend mini-app assets are under `mini-app/` and `static/`, with Jinja templates in `templates/`. Automation scripts live in `scripts/`, data extracts in `data/`, and test suites split between `tests/` for unit coverage and `features/` for BDD scenarios.

## Build, Test, and Development Commands
Install dependencies with `uv sync` (or `pip install -r requirements.txt` in a virtualenv). Use `uv run python main.py` to launch bot and API together, or `uv run uvicorn fastapi_app:app --reload --port 5000` to focus on the REST backend. Formatting and linting are enforced via `uv run black .`, `uv run isort .`, `uv run flake8 .`, and `uv run mypy .`. Regenerate Svelte mini-app assets with `./build_svelte_apps.sh` when UI changes land.

## Coding Style & Naming Conventions
Python code follows PEP 8 with 4-space indentation and snake_case for modules, functions, and variables; classes use PascalCase. Keep FastAPI routers grouped by feature under `api_routers/` and reuse dependency utilities from `services/`. Prefer type hints, align logging with `logging_config.py`, and store shared constants in `config.py`. Run `black` and `isort` before committing to avoid CI friction.

## Testing Guidelines
Unit tests belong in `tests/` with filenames like `test_<module>.py` and should assert explicit business outcomes. Behavior specs live in `features/` and are executed with `uv run behave`. Use `uv run pytest --cov=. --cov-report=html` before submitting to confirm coverage regressions, and add fixtures to `tests/conftest.py` when integrating new services.

## Commit & Pull Request Guidelines
Follow the existing git history: short, imperative subject lines (`feat: add tarot bdd flow`) capped near 72 characters and expanded details in the body when needed. Reference issue IDs in the body, attach relevant screenshots for UI or admin changes, and confirm lint, unit, and BDD suites pass. Pull requests should outline rollout steps, note config or secret changes, and mention any data migrations (e.g., scripts in `scripts/` or `data/`).

## Security & Configuration Tips
Store secrets in `.env` and never commit tokens or database URLs; sample defaults live in `config.py`. When touching deploy scripts (`install_service.sh`, `run_fastapi.sh`), document required environment variables and ensure production toggles like `USE_POSTGRESQL` remain configurable.
