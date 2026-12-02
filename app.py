import os
import re
import secrets
import sqlite3
import time
import uuid
from functools import wraps

from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   session, url_for)
from markupsafe import Markup
from werkzeug.security import check_password_hash, generate_password_hash

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE, "portfolio.db")
UPLOAD_DIR = os.path.join(BASE, "static", "uploads")
SECRET_FILE = os.path.join(BASE, ".secret_key")
ALLOWED_EXT = {"png", "jpg", "jpeg", "webp", "gif"}
AUDIO_EXT = {"mp3", "ogg", "wav", "m4a"}


def load_secret():
    """Use SECRET_KEY if set, otherwise create one once and keep it in .secret_key."""
    if os.environ.get("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    if not os.path.exists(SECRET_FILE):
        with open(SECRET_FILE, "w") as f:
            f.write(secrets.token_hex(32))
    with open(SECRET_FILE) as f:
        return f.read().strip()


app = Flask(__name__)
app.config.update(
    SECRET_KEY=load_secret(),
    MAX_CONTENT_LENGTH=20 * 1024 * 1024,  # whole request; images are capped at 5 MB, music at 15 MB
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("HTTPS") == "1",
)
os.makedirs(UPLOAD_DIR, exist_ok=True)

# ---------------------------------------------------------------- site content
# (key, label, kind, default). Everything here is editable from /admin/settings.
FIELDS = [
    ("name", "Your name", "text", "Pranco Lepardo"),
    ("headline", "Headline", "text", "A BSIT student from FEU - CAVITE"),
    ("tagline", "Short line under the headline", "text", "this is my personal portfolio"),
    ("about_1", "About me, paragraph 1", "area",
     "I'm studying information technology and aiming to become a cybersecurity professional. "
     "I learn by building: voice assistants, web apps, and a Linux setup I keep tuning until it feels right."),
    ("about_2", "About me, paragraph 2", "area",
     "I like understanding how systems fit together, which is also why I want to learn how to protect them."),
    ("studying", "Studying", "text", "Information Technology, 3rd year"),
    ("based_in", "Based in", "text", "The Philippines"),
    ("goal", "Goal", "text", "Cybersecurity professional"),
    ("contact_title", "Contact heading", "text", "Let's talk"),
    ("contact_text", "Contact text", "area",
     "Open to internships, collaborations, and conversations about security and building things."),
    ("email", "Email address", "email", ""),
    ("github", "GitHub URL", "url", ""),
    ("linkedin", "LinkedIn URL", "url", ""),
]
DEFAULTS = {k: d for k, _, _, d in FIELDS}
DEFAULTS.update(photo="", music="")  # file names set from the admin upload fields

SEED_SKILLS = [("Linux", 39), ("Windows troubleshooting", 69), ("React", 4),
               ("Web Design", 74), ("Programming", 27), ("Graphic Visual Design", 62)]
SEED_PROJECTS = [
    ("Nova", "A voice-controlled personal AI assistant for Windows. Speak a command and it handles the task.",
     "Voice control, AI, Windows"),
    ("Trebor", "A React app for running pickleball open play: managing players and courts so games keep moving.",
     "React, Web App"),
]


# -------------------------------------------------------------------- database
def db():
    if "db" not in g:
        if not os.path.exists(DB_PATH):
            init_db()
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL COLLATE NOCASE,
            password_hash TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'user');
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS projects(
            id INTEGER PRIMARY KEY, title TEXT NOT NULL, description TEXT NOT NULL,
            tags TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '',
            image TEXT NOT NULL DEFAULT '', created INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS skills(
            id INTEGER PRIMARY KEY, name TEXT NOT NULL, level INTEGER NOT NULL);
    """)
    if not conn.execute("SELECT 1 FROM users WHERE role='admin'").fetchone():
        pw = os.environ.get("ADMIN_PASSWORD")
        generated = not pw
        pw = pw or secrets.token_urlsafe(10)
        conn.execute("INSERT INTO users(username,password_hash,role) VALUES('admin',?,'admin')",
                     (generate_password_hash(pw),))
        if generated:
            print(f"\n  First run: admin login is  admin / {pw}\n  Change it in Admin > Site info.\n")
    if not conn.execute("SELECT 1 FROM skills").fetchone():
        conn.executemany("INSERT INTO skills(name,level) VALUES(?,?)", SEED_SKILLS)
    if not conn.execute("SELECT 1 FROM projects").fetchone():
        now = int(time.time())
        conn.executemany(
            "INSERT INTO projects(title,description,tags,created) VALUES(?,?,?,?)",
            [(t, d, tg, now + i) for i, (t, d, tg) in enumerate(SEED_PROJECTS)])
    conn.commit()
    conn.close()


def get_settings():
    s = dict(DEFAULTS)
    for row in db().execute("SELECT key,value FROM settings"):
        if row["key"] in s:
            s[row["key"]] = row["value"]
    return s


def set_setting(key, value):
    db().execute("INSERT INTO settings(key,value) VALUES(?,?) "
                 "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))


# ------------------------------------------------------------ security helpers
@app.before_request
def load_user_and_check_csrf():
    g.user = None
    uid = session.get("uid")
    if uid:
        g.user = db().execute("SELECT id,username,role FROM users WHERE id=?", (uid,)).fetchone()
    if request.method == "POST":
        token = session.get("csrf", "")
        if not token or not secrets.compare_digest(token, request.form.get("csrf", "")):
            abort(400)


@app.context_processor
def inject():
    def csrf_input():
        session.setdefault("csrf", secrets.token_hex(16))
        return Markup(f'<input type="hidden" name="csrf" value="{session["csrf"]}">')
    return {"s": get_settings(), "user": g.get("user"), "csrf_input": csrf_input}


@app.after_request
def headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "same-origin"
    return resp


def admin_required(view):
    @wraps(view)
    def wrapped(*a, **kw):
        if g.user is None:
            return redirect(url_for("login", next=request.path))
        if g.user["role"] != "admin":
            abort(403)
        return view(*a, **kw)
    return wrapped


def safe_next(target):
    return target if target and target.startswith("/") and not target.startswith("//") else None


FAILS = {}


def too_many_attempts(ip):
    now = time.time()
    FAILS[ip] = [t for t in FAILS.get(ip, []) if now - t < 300]
    return len(FAILS[ip]) >= 5


def clean_url(value):
    value = value.strip()
    if value and not re.match(r"^https?://", value, re.I):
        raise ValueError("Links must start with http:// or https://")
    return value[:300]


def file_size(file):
    file.stream.seek(0, os.SEEK_END)
    size = file.stream.tell()
    file.stream.seek(0)
    return size


def save_audio(file):
    """Validate and store an uploaded music file. Returns the new filename or None."""
    if not file or not file.filename:
        return None
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in AUDIO_EXT:
        raise ValueError("Use an MP3, OGG, WAV or M4A file.")
    if file_size(file) > 15 * 1024 * 1024:
        raise ValueError("Music files can be up to 15 MB.")
    head = file.stream.read(12)
    file.stream.seek(0)
    valid = (head[:3] == b"ID3" or (len(head) > 1 and head[0] == 0xFF and head[1] & 0xE0 == 0xE0)
             or head[:4] == b"OggS" or (head[:4] == b"RIFF" and head[8:12] == b"WAVE")
             or head[4:8] == b"ftyp")
    if not valid:
        raise ValueError("That file is not a valid audio file.")
    name = f"{uuid.uuid4().hex}.{ext}"
    file.save(os.path.join(UPLOAD_DIR, name))
    return name


def save_image(file):
    """Validate and store an uploaded image. Returns the new filename or None."""
    if not file or not file.filename:
        return None
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in ALLOWED_EXT:
        raise ValueError("Use a PNG, JPG, WEBP or GIF image.")
    if file_size(file) > 5 * 1024 * 1024:
        raise ValueError("Images can be up to 5 MB.")
    head = file.stream.read(16)
    file.stream.seek(0)
    valid = (head.startswith(b"\x89PNG") or head[:3] == b"\xff\xd8\xff" or head[:4] == b"GIF8"
             or (head[:4] == b"RIFF" and head[8:12] == b"WEBP"))
    if not valid:
        raise ValueError("That file is not a valid image.")
    name = f"{uuid.uuid4().hex}.{ext}"
    file.save(os.path.join(UPLOAD_DIR, name))
    return name


def delete_upload(name):
    if name and os.path.basename(name) == name:
        try:
            os.remove(os.path.join(UPLOAD_DIR, name))
        except OSError:
            pass


@app.template_filter("taglist")
def taglist(value):
    return [t.strip() for t in value.split(",") if t.strip()]


# --------------------------------------------------------------- public pages
@app.route("/")
def index():
    projects = db().execute("SELECT * FROM projects ORDER BY created DESC").fetchall()
    skills = db().execute("SELECT * FROM skills ORDER BY id").fetchall()
    return render_template("index.html", projects=projects, skills=skills)


# ----------------------------------------------------------------------- auth
@app.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("index"))
    if request.method == "POST":
        ip = request.remote_addr or "?"
        if too_many_attempts(ip):
            flash("Too many failed attempts. Try again in a few minutes.", "error")
            return render_template("login.html"), 429
        username = request.form.get("username", "").strip()
        row = db().execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        if row and check_password_hash(row["password_hash"], request.form.get("password", "")):
            nxt = safe_next(request.args.get("next"))
            session.clear()
            session["uid"] = row["id"]
            if row["role"] == "admin":
                return redirect(nxt or url_for("admin_projects"))
            return redirect(nxt or url_for("index"))
        FAILS.setdefault(ip, []).append(time.time())
        flash("Wrong username or password.", "error")
    return render_template("login.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if g.user:
        return redirect(url_for("index"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not re.fullmatch(r"[A-Za-z0-9_]{3,30}", username):
            flash("Username must be 3-30 letters, numbers or underscores.", "error")
        elif len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
        elif db().execute("SELECT 1 FROM users WHERE username=?", (username,)).fetchone():
            flash("That username is taken.", "error")
        else:
            cur = db().execute("INSERT INTO users(username,password_hash,role) VALUES(?,?,'user')",
                               (username, generate_password_hash(password)))
            db().commit()
            session.clear()
            session["uid"] = cur.lastrowid
            return redirect(url_for("index"))
    return render_template("signup.html")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("index"))


# ---------------------------------------------------------------------- admin
@app.route("/admin")
@admin_required
def admin_projects():
    projects = db().execute("SELECT * FROM projects ORDER BY created DESC").fetchall()
    return render_template("admin_projects.html", projects=projects)


def read_project_form():
    title = request.form.get("title", "").strip()[:120]
    description = request.form.get("description", "").strip()[:1000]
    tags = ", ".join(t.strip() for t in request.form.get("tags", "").split(",") if t.strip())[:200]
    if not title or not description:
        raise ValueError("Title and description are required.")
    return title, description, tags, clean_url(request.form.get("link", ""))


@app.route("/admin/projects/new", methods=["GET", "POST"])
@admin_required
def project_new():
    if request.method == "POST":
        try:
            title, desc, tags, link = read_project_form()
            image = save_image(request.files.get("image")) or ""
            db().execute("INSERT INTO projects(title,description,tags,link,image,created) "
                         "VALUES(?,?,?,?,?,?)", (title, desc, tags, link, image, int(time.time())))
            db().commit()
            flash("Project added.", "ok")
            return redirect(url_for("admin_projects"))
        except ValueError as e:
            flash(str(e), "error")
    return render_template("admin_project_form.html", project=None)


@app.route("/admin/projects/<int:pid>/edit", methods=["GET", "POST"])
@admin_required
def project_edit(pid):
    project = db().execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
    if project is None:
        abort(404)
    if request.method == "POST":
        try:
            title, desc, tags, link = read_project_form()
            image = project["image"]
            new_image = save_image(request.files.get("image"))
            if new_image or request.form.get("remove_image"):
                delete_upload(image)
                image = new_image or ""
            db().execute("UPDATE projects SET title=?,description=?,tags=?,link=?,image=? WHERE id=?",
                         (title, desc, tags, link, image, pid))
            db().commit()
            flash("Project saved.", "ok")
            return redirect(url_for("admin_projects"))
        except ValueError as e:
            flash(str(e), "error")
    return render_template("admin_project_form.html", project=project)


@app.route("/admin/projects/<int:pid>/delete", methods=["POST"])
@admin_required
def project_delete(pid):
    project = db().execute("SELECT image FROM projects WHERE id=?", (pid,)).fetchone()
    if project:
        delete_upload(project["image"])
        db().execute("DELETE FROM projects WHERE id=?", (pid,))
        db().commit()
        flash("Project deleted.", "ok")
    return redirect(url_for("admin_projects"))


@app.route("/admin/skills", methods=["GET", "POST"])
@admin_required
def admin_skills():
    if request.method == "POST":
        action = request.form.get("action")
        name = request.form.get("name", "").strip()[:60]
        try:
            level = max(0, min(100, int(request.form.get("level", "0"))))
        except ValueError:
            level = 0
        sid = request.form.get("id", type=int)
        if action == "delete" and sid:
            db().execute("DELETE FROM skills WHERE id=?", (sid,))
        elif action == "update" and sid and name:
            db().execute("UPDATE skills SET name=?,level=? WHERE id=?", (name, level, sid))
        elif action == "add" and name:
            db().execute("INSERT INTO skills(name,level) VALUES(?,?)", (name, level))
        else:
            flash("A skill needs a name.", "error")
            return redirect(url_for("admin_skills"))
        db().commit()
        flash("Skills updated.", "ok")
        return redirect(url_for("admin_skills"))
    skills = db().execute("SELECT * FROM skills ORDER BY id").fetchall()
    return render_template("admin_skills.html", skills=skills)


@app.route("/admin/settings", methods=["GET", "POST"])
@admin_required
def admin_settings():
    if request.method == "POST":
        new_files = []
        try:
            values = {}
            for key, label, kind, _ in FIELDS:
                value = request.form.get(key, "").strip()[:1000]
                if kind == "url":
                    value = clean_url(value)
                if kind == "email" and value and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
                    raise ValueError("Enter a valid email address.")
                values[key] = value
            old = {r["key"]: r["value"] for r in
                   db().execute("SELECT key,value FROM settings WHERE key IN ('photo','music')")}
            stale = []
            for key, saver in (("photo", save_image), ("music", save_audio)):
                new = saver(request.files.get(key))
                if new:
                    new_files.append(new)
                if new or request.form.get("remove_" + key):
                    stale.append(old.get(key, ""))
                    values[key] = new or ""
            for key, value in values.items():
                set_setting(key, value)
            db().commit()
            for name in stale:  # delete old files only after the save succeeded
                delete_upload(name)
            flash("Site info saved.", "ok")
            return redirect(url_for("admin_settings"))
        except ValueError as e:
            db().rollback()
            for name in new_files:
                delete_upload(name)
            flash(str(e), "error")
    return render_template("admin_settings.html", fields=FIELDS)


@app.route("/admin/password", methods=["POST"])
@admin_required
def admin_password():
    row = db().execute("SELECT password_hash FROM users WHERE id=?", (g.user["id"],)).fetchone()
    new = request.form.get("new_password", "")
    if not check_password_hash(row["password_hash"], request.form.get("current_password", "")):
        flash("Current password is wrong.", "error")
    elif len(new) < 8:
        flash("New password must be at least 8 characters.", "error")
    else:
        db().execute("UPDATE users SET password_hash=? WHERE id=?",
                     (generate_password_hash(new), g.user["id"]))
        db().commit()
        flash("Password changed.", "ok")
    return redirect(url_for("admin_settings"))


# --------------------------------------------------------------------- errors
@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(413)
def error(e):
    messages = {400: "That request could not be verified. Go back, refresh, and try again.",
                403: "You don't have access to this page.", 404: "That page doesn't exist.",
                413: "That upload is too large. Images can be up to 5 MB and music up to 15 MB."}
    return render_template("error.html", code=e.code, message=messages[e.code]), e.code


init_db()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
