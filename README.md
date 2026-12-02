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

## Deploying on GitHub Pages

The root `index.html` is a static version of the public portfolio. To publish it:

1. Push the project to GitHub.
2. Open the repository's **Settings > Pages**.
3. Under **Build and deployment**, choose **Deploy from a branch**.
4. Select the branch containing `index.html` and choose `/(root)`, then save.
5. Open the Pages URL shown in Settings > Pages after the deployment finishes.

GitHub Pages only serves static files. The hosted page does not run Flask, SQLite, login, the admin dashboard, or file uploads. Update the public content directly in `index.html`; uploaded files in `static/uploads/` are ignored by git and are not published. The Flask app remains available for local development with `python app.py`.

## Notes
- `portfolio.db`, `.secret_key` and `static/uploads/` are ignored by git on purpose. Never commit the database or secret key.
- Only upload music and images you have the rights to use.

## Author
Pranco Lepardo, BSIT student at FEU Cavite, aiming for a career in cybersecurity.
