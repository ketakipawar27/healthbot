import sqlite3

def update_session_title(session_id, title):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("UPDATE chat_sessions SET session_name = ? WHERE session_id = ?", (title, session_id))
    conn.commit()
    conn.close()

def load_user_chat_sessions(email):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("SELECT session_id, session_name FROM chat_sessions WHERE email=? ORDER BY session_id DESC", (email,))
    sessions = c.fetchall()
    conn.close()
    return sessions
