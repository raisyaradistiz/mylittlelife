# My Little Life

> *A little home for the things you love.*

**My Little Life** is a personal lifestyle organizer built with **Python Flask**, **SQLAlchemy**, **HTML**, **Tailwind CSS**, and **Vanilla JavaScript**. Its warm scrapbook-inspired design brings a private memory journal, mood check-ins, calendar plans, a wishlist and savings tracker, and Pinterest-inspired collections into one personal home. A welcoming landing page leads into the app, and the dashboard includes a simple monthly recap with a reflection users can save.

Local development uses **SQLite** by default. The app also supports **MySQL**; the hosted version uses **PostgreSQL on Neon** and runs on **Vercel**.

## Features

- **Landing page** with scrapbook artwork, gentle motion, sign-in and sign-up links, and creator social links.
- **Dashboard** with a personalized greeting, compact activity summary, wishlist progress, recent memories and collections, a memory throwback, and a mini calendar.
- **Little Life Recap** with this month's saved memories, calendar plans, and mood check-ins, plus wishlist dreams reached so far. Users can add and save a short monthly reflection.
- **Weekly quests and companion** with mood and memory challenges, earned badges, and two switchable companion looks.
- **Wishlist** with photos or image links, savings progress, priorities, statuses, target dates, favorites, search, filters, and grid/list views.
- **Collections** with a Pinterest-inspired gallery, seven default categories, custom categories, ratings, notes, and cover images.
- **Memory Journal** with photo-rich entries, mood tags, locations, search, filters, scrapbook and timeline views, and random memory throwbacks.
- **Calendar** bringing together personal events, journal entries, wishlist target dates, and daily moods.
- **Mood Tracker** with daily check-ins, intensity levels, and weekly, monthly, and all-time summaries.
- **Profile and settings** with avatar, light and dark themes, pastel accent colors, currency, reminder preferences, and password changes.
- **Account security and convenience** including registration, sign-in, password visibility controls, private image uploads on Vercel, global search, CSRF protection, and responsive layouts.

## Technology

- **Backend:** Python, Flask, Flask-Login, Flask-SQLAlchemy
- **Frontend:** Jinja templates, HTML, Tailwind CSS, Vanilla JavaScript
- **Database:** SQLite for local development; PostgreSQL on Neon for production; MySQL is also supported
- **Photo storage:** Local files during development; private Vercel Blob storage in production
- **Hosting and source control:** Vercel and GitHub

## Run locally

Create a virtual environment and install the dependencies:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Copy `.env.example` to `.env`. The example is configured to use SQLite, so no separate database setup is needed for local development:

```powershell
Copy-Item .env.example .env
```

Start the app:

```powershell
python run.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) and create an account. The app creates missing database tables when it starts. To use MySQL locally instead, set `DB_ENGINE=mysql` and configure `DB_HOST`, `DB_USER`, `DB_PASSWORD`, and `DB_NAME` in `.env`.

## Tests

Run the automated tests with:

```powershell
pytest -v
```

## Deploy to Vercel

The Vercel entry point and build command are configured in `pyproject.toml`. Connect the GitHub repository to Vercel so pushes to `main` create production deployments.

1. Connect a Neon PostgreSQL database to the Vercel project and set `DATABASE_URL` for Production and Preview.
2. Connect a **private** Vercel Blob store to the project for photo uploads.
3. Add a long random `SECRET_KEY` to the Vercel project environment variables for Production and Preview.
4. Deploy the project from its connected GitHub repository.

The app creates missing database tables on startup. On Vercel, uploaded images are kept in private Blob storage and served only to their signed-in owner. Uploads are limited to 4 MB for Vercel Functions. `build.py` copies CSS and JavaScript assets to Vercel's static output directory.

## Project layout

```text
app/
  models/       Database models, including monthly reflections
  routes/       Flask routes for app features
  templates/    Landing page and application pages
  static/       CSS, JavaScript, favicon, and local uploads
build.py        Copies static assets for Vercel
config.py       Local and production configuration
run.py          Flask application entry point
pyproject.toml  Project dependencies and Vercel settings
requirements.txt
schema.sql      Optional MySQL schema reference
```
