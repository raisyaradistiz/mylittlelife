# My Little Life

> *"A little space to organize the things you love."*

**My Little Life** is a full-stack personal lifestyle organizer built with **Python Flask**, **SQLAlchemy**, **MySQL**, **Tailwind CSS**, and **Vanilla JavaScript**. Designed with a warm pastel scrapbook and Pinterest-inspired aesthetic, it combines a wishlist & savings tracker, visual collections gallery, photo-rich memory journal, interactive calendar, daily mood tracker, and customizable themes.

---

## Features

- **Dashboard**: Personalized greeting, live database statistics, wishlist savings overview, recently added items & memories, Memory Throwback shuffler, and a mini monthly calendar with upcoming plans.
- **My Wishlist**: Full CRUD, photo upload or image URL, budget & saving progress tracking, priorities (`Low`, `Medium`, `High`), statuses (`Want to Buy`, `Saving`, `Purchased`), target dates, favorites, search/filters, and grid/list views.
- **My Collections**: Pinterest-style masonry gallery with 7 default categories (*Books*, *Movies & Series*, *Music*, *Places to Visit*, *Favorite Cafes*, *Recipes*, *Other Favorites*), custom category creation, star ratings (`1–5`), personal review notes, cover uploads, and detail pages.
- **Memory Journal**: Digital scrapbook diary with multi-photo uploads, mood tagging, tags, locations, search & date filters, **Scrapbook**, **Timeline**, and **Calendar** views, plus **Random Memory** throwback.
- **My Calendar**: Monthly calendar aggregating personal events, journal entries, wishlist target dates, and daily moods, with an interactive day-activity panel and event CRUD.
- **Mood Tracker**: Daily mood check-ins (`Happy`, `Excited`, `Calm`, `Grateful`, `Sad`, `Tired`, `Anxious`), intensity scale (`1–5`), 7-day ribbon, and weekly/monthly/all-time mood distribution visualization.
- **Profile & Settings**: Profile editing, avatar upload, Light (*Warm Cream*) & Dark (*Cozy Cocoa*) mode, custom pastel accent colors, currency symbol, reminder preferences, and password management.
- **Global Extras**: Global search across all modules, responsive mobile drawer, toast notifications, deletion confirmation dialog, image upload previews, and CSRF protection.

---

## Project Structure

```text
mylittlelife/
├── app/
│   ├── __init__.py
│   ├── extensions.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── wishlist.py
│   │   ├── collection.py
│   │   ├── journal.py
│   │   ├── mood.py
│   │   └── event.py
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── main.py
│   │   ├── wishlist.py
│   │   ├── collections.py
│   │   ├── journal.py
│   │   ├── calendar.py
│   │   ├── mood.py
│   │   └── settings.py
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── helpers.py
│   │   └── uploads.py
│   ├── templates/
│   └── static/
│       ├── css/styles.css
│       ├── js/
│       └── uploads/
├── tests/
│   └── test_app.py
├── config.py
├── run.py
├── requirements.txt
├── .env.example
├── schema.sql
└── README.md
```

---

## Setup & Installation (Local)

### 1. Create a Virtual Environment & Install Dependencies

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env`:

```powershell
Copy-Item .env.example .env
```

By default, `.env.example` uses **SQLite** (`DB_ENGINE=sqlite`), which stores your data locally in `instance/my_little_life.db` with zero extra database setup.

If you prefer **MySQL**, set `DB_ENGINE=mysql` along with your `DB_HOST`, `DB_USER`, `DB_PASSWORD`, and `DB_NAME` in `.env`, then initialize MySQL with [schema.sql](file:///c:/codingan/mylittlelife/schema.sql):

```powershell
& "C:\Program Files\MySQL\MySQL Server 26.7\bin\mysql.exe" -u root -p -e "source schema.sql"
```

### 3. Run the Application

```powershell
.\venv\Scripts\python.exe run.py
```

Open **http://127.0.0.1:5000** in your browser and register your personal account.

---

## Running Automated Tests

```powershell
pytest -v
```

## Deploying to Vercel

The Flask app entry point is configured in `pyproject.toml`. Before deploying:

1. Connect a hosted PostgreSQL database such as Neon and make its connection URL available as `DATABASE_URL`.
2. Create a **private** Vercel Blob store and connect it to the project so `BLOB_READ_WRITE_TOKEN` is available.
3. Add a long random `SECRET_KEY` in the Vercel project environment variables.
4. Import the GitHub repository in Vercel and deploy it.

The app creates missing database tables on startup. Local development continues to use SQLite and local image uploads. On Vercel, uploads use private Blob storage and are served only to the signed-in owner. Uploads are limited to 4 MB to fit the default Vercel Function request limit.
