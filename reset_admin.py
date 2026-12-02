import sqlite3
from werkzeug.security import generate_password_hash

new_password = "ChangeThis123"   # pick your own, at least 8 characters
hashed = generate_password_hash(new_password)

db = sqlite3.connect("portfolio.db")
if db.execute("SELECT 1 FROM users WHERE username='admin'").fetchone():
    db.execute("UPDATE users SET password_hash=?, role='admin' WHERE username='admin'", (hashed,))
else:
    db.execute("INSERT INTO users(username,password_hash,role) VALUES('admin',?,'admin')", (hashed,))
db.commit()
print("Admin ready.")