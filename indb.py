import sqlite3

conn = sqlite3.connect("users.db")
cursor = conn.cursor()

# Run this only once
cursor.execute("ALTER TABLE chat_sessions ADD COLUMN session_name TEXT;")
conn.commit()
conn.close()
