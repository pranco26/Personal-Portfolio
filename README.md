# Personal Portfolio

A personal portfolio website built with Flask and SQLite. Visitors can browse my projects, skills and background. I log in as admin to manage everything from the browser, with no code changes needed.

**Stack:** Python, Flask, SQLite, HTML/CSS, a little vanilla JavaScript

## Features
- **Public site:** home, about, skills, projects and contact sections, responsive on phones and desktops
- **Admin area:** add, edit and delete projects (with screenshots), edit skills and levels, change site text, links and photo, change the admin password
- **Background music:** upload a track in the admin area; visitors can pause it and change the volume
- **Accounts:** admin and visitor logins
- **Security basics:** hashed passwords, CSRF protection on every form, login rate limiting, validated file uploads (type, size and contents), admin-only routes

## Getting started
You need Python 3.10 or newer.

```bash
# 1. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # macOS / Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the site
python app.py
```

Open http://127.0.0.1:5000

On the first run the terminal prints the admin login (`admin` plus a random password).
To choose your own password instead, set it before the first run:

```bash
set ADMIN_PASSWORD=your-long-password          # Windows (cmd)
$env:ADMIN_PASSWORD="your-long-password"       # Windows (PowerShell)
export ADMIN_PASSWORD=your-long-password       # macOS / Linux
```

Then go to `/login`, sign in, and use the **Admin** link in the menu.

## Project structure
```
app.py            Flask app: routes, login, admin, uploads
templates/        HTML pages (Jinja)
static/           style.css, fx.js, music.js, images
static/uploads/   files uploaded from the admin area (not in git)
portfolio.db      SQLite database, created on first run (not in git)
```

## Deploying with a working login

GitHub Pages only serves static files and cannot run this Flask app's login, admin dashboard, database, or uploads. Deploy the Flask app to Render to use those features:

1. Push this project to GitHub.
2. In Render, choose **New > Blueprint** and connect this repository.
3. Review and apply the `pranco-portfolio` service from `render.yaml`.
4. After the first deploy, check the service logs for the generated admin password, then visit `/login` on the Render service URL.

The Blueprint uses Gunicorn, generates a `SECRET_KEY`, and sets `HTTPS=1` for secure session cookies. The free service has temporary storage, so the SQLite database and uploaded files may be lost after a restart or redeploy. Use persistent storage for content you need to keep.

## Notes
- `portfolio.db`, `.secret_key` and `static/uploads/` are ignored by git on purpose. Never commit the database or secret key.
- Only upload music and images you have the rights to use.

## Author
Pranco Lepardo, BSIT student at FEU Cavite, aiming for a career in cybersecurity.
