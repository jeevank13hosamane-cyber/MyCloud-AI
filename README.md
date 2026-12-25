# MyCloud AI (stage 1)
Personal cloud storage built with Flask, SQLAlchemy (SQLite) and Flask-Login.

## Run on Windows
    python -m venv venv
    venv\Scripts\activate
    python -m pip install -r requirements.txt
    copy .env.example .env
    python app.py
Open http://127.0.0.1:5000. Set SECRET_KEY in .env. The database is created automatically.

## Features
Register/login, multiple and drag-and-drop uploads, nested folders, download, rename,
file-name search, recycle bin, per-user quota.

## Tests
    python -m pytest

## Security
Hashed passwords, CSRF tokens, ownership checks, random storage names outside static,
login rate limit (in memory). Files are not malware-scanned. Do not expose the dev server to the internet.

## Not built yet
Dashboard, favourites, recent, move/copy, bulk actions and ZIP, previews, sharing, AI features,
analytics, settings, password change, auto-purge of the bin, light mode, Lucide icons.
