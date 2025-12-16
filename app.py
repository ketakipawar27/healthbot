# --- Core imports ---
import streamlit as st
from ui.layout import render_header
from chatbot.healthbot import process_user_input, render_chat_history, init_model
import sqlite3
import re
from chatbot.db_utils import update_session_title
import time

# --- Inject custom CSS ---
def inject_custom_css():
    with open("assets/styles.css", "r") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# --- Page configuration ---
st.set_page_config(page_title="HealthBot - MedalPaca2", layout="wide")

# --- Load styles ---
inject_custom_css()

# --- Render top title and disclaimer ---
render_header()

# ------------------------------------
# Database Initialization
# ------------------------------------
def init_db():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("PRAGMA foreign_keys = ON")
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            email TEXT PRIMARY KEY,
            password TEXT,
            name TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS chat_sessions (
            session_id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (email) REFERENCES users(email) ON DELETE CASCADE
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER,
            role TEXT,
            content TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES chat_sessions(session_id) ON DELETE CASCADE
        )
    ''')
    c.execute('''
    CREATE TABLE IF NOT EXISTS feedback (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT,
        rating INTEGER,
        message TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (email) REFERENCES users(email)
    )
    ''')

    conn.commit()
    conn.close()

# ------------------------------------
# Email Validation
# ------------------------------------
def is_valid_email(email):
    regex = r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$'
    return re.match(regex, email) is not None

# ------------------------------------
# User Functions
# ------------------------------------
def create_account(email, password):
    if is_valid_email(email):
        conn = sqlite3.connect('users.db')
        c = conn.cursor()
        c.execute('SELECT * FROM users WHERE email=?', (email,))
        if c.fetchone():
            st.error("🚫 An account with this email already exists.")
        else:
            c.execute('INSERT INTO users (email, password, name) VALUES (?, ?, ?)', (email, password, ""))
            conn.commit()
            st.success("✅ Account created successfully! Please log in.")
        conn.close()
    else:
        st.error("❗ Please enter a valid email address.")

def verify_login(email, password):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('SELECT * FROM users WHERE email=? AND password=?', (email, password))
    user = c.fetchone()
    conn.close()
    return user is not None

def update_user_name(email, name):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("UPDATE users SET name=? WHERE email=?", (name, email))
    conn.commit()
    conn.close()

def get_user_name(email):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("SELECT name FROM users WHERE email=?", (email,))
    result = c.fetchone()
    conn.close()
    return result[0] if result else ""

# ------------------------------------
# Chat Session Functions
# ------------------------------------
def create_new_chat_session(email):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()

    # Generate a default name like "Chat N"
    c.execute("SELECT COUNT(*) FROM chat_sessions WHERE email=?", (email,))
    count = c.fetchone()[0] + 1
    default_title = f"Chat {count}"

    c.execute("INSERT INTO chat_sessions (email, session_name) VALUES (?, ?)", (email, default_title))
    conn.commit()
    session_id = c.lastrowid
    conn.close()
    return session_id

def load_user_chat_sessions(email):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("SELECT session_id, session_name FROM chat_sessions WHERE email=? ORDER BY session_id DESC", (email,))
    sessions = c.fetchall()
    conn.close()
    return sessions

def load_chat_history(session_id):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("SELECT role, content FROM chat_history WHERE session_id=? ORDER BY id ASC", (session_id,))
    rows = c.fetchall()
    conn.close()
    return [{"role": r, "content": c} for r, c in rows]

def delete_chat_session(session_id):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("DELETE FROM chat_history WHERE session_id = ?", (session_id,))
    c.execute("DELETE FROM chat_sessions WHERE session_id = ?", (session_id,))
    conn.commit()
    conn.close()

# ------------------------------------
# FEEDBACK PAGE (added)
# ------------------------------------
def render_feedback_page():
    st.subheader("📝 Feedback")
    st.write("We appreciate your valuable feedback!")

    email = st.session_state.user_email
    rating = st.slider("Rate your experience", 1, 5, 4)
    message = st.text_area("Your feedback", placeholder="Type here...")

    if st.button("Submit Feedback"):
        if not message.strip():
            st.error("Please enter feedback before submitting.")
        else:
            conn = sqlite3.connect('users.db')
            c = conn.cursor()
            c.execute("INSERT INTO feedback (email, rating, message) VALUES (?, ?, ?)",
                      (email, rating, message))
            conn.commit()
            conn.close()
            st.success("Thank you! Your feedback has been submitted 🙏")

            
def render_admin_page():
    st.subheader("🛠️ Admin Feedback Dashboard")

    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("SELECT email, rating, message, created_at FROM feedback ORDER BY created_at DESC")
    rows = c.fetchall()
    conn.close()

    if not rows:
        st.info("No feedback has been submitted yet.")
        return

    # Convert to table format
    st.write("### All Feedback Records")

    for row in rows:
        email, rating, message, created = row
        st.markdown(f"""
        <div style="
            padding:12px; 
            margin-bottom:12px; 
            border-radius:10px; 
            background:#f7f7f7;
            color:#000000; 
            font-size:15px;
        ">
            <b>User:</b> {email}<br>
            <b>Rating:</b> ⭐ {rating}/5<br>
            <b>Message:</b> {message}<br>
            <b>Date:</b> {created}
        </div>
        """, unsafe_allow_html=True)


# ------------------------------------
# UI Pages
# ------------------------------------
def user_authentication():
    st.markdown("""
    <style>
    .login-container { 
        display: flex; 
        justify-content: center; 
    }
    .login-card {
        background-color: #f9f9f9;
        padding: 3rem 2rem;
        border-radius: 15px;
        box-shadow: 0 8px 25px rgba(0,0,0,0.1);
        width: 100%;
        max-width: 400px;
        text-align: center;
        color: black;   /* 🔥 This makes all text black */
    }
    </style>
    <div class="login-container">
        <div class="login-card">
            <h2>🔐 Welcome to HealthBot</h2>
            <p>Please log in or sign up to continue</p>
    """, unsafe_allow_html=True)


    option = st.radio("Select Option", ["Login", "Sign Up"], horizontal=True, label_visibility="collapsed")

    with st.form(key="auth_form"):
        email = st.text_input("Email", placeholder="Enter your email address")
        password = st.text_input("Password", type="password", placeholder="Enter your password")
        submitted = st.form_submit_button(option)

        if submitted:
            if not email or not password:
                st.error("Please fill in both email and password.")
            else:
                if option == "Sign Up":
                    create_account(email, password)
                    st.rerun()
                elif option == "Login":
                    if verify_login(email, password):
                        st.session_state.logged_in = True
                        st.session_state.user_email = email
                        st.session_state.active_page = "chat"
                        st.session_state.session_id = None
                        st.session_state.chat_history = []
                        st.session_state.all_sessions = load_user_chat_sessions(email)
                        st.rerun()
                    else:
                        st.error("Invalid login credentials.")

    st.markdown("</div></div>", unsafe_allow_html=True)

def render_account_page():
    st.subheader("👤 Your Account Details")

    email = st.session_state.user_email
    name = get_user_name(email)

    st.write(f"**Email:** `{email}`")
    new_name = st.text_input("Update Name", value=name)

    if st.button("Save Name"):
        update_user_name(email, new_name)
        st.success("Name updated successfully.")

def render_sidebar():
    st.sidebar.header("Guided Assistance")
    from ui.layout import CATEGORIES, EXAMPLES

    category = st.sidebar.selectbox("Choose a category", CATEGORIES)
    st.sidebar.write(f"Example question: {EXAMPLES[category]}")
    st.sidebar.markdown("---")

    st.sidebar.header("Previous Chats")

    for idx, (sess_id, sess_name) in enumerate(st.session_state.all_sessions):
        display_name = sess_name if sess_name else f"Chat {idx + 1}"

        with st.sidebar.container():
            chat_row = st.columns([0.75, 0.25])

            with chat_row[0]:
                if st.session_state.get(f"renaming_{sess_id}", False):
                    new_name = st.text_input("", value=display_name,
                                             key=f"rename_input_{sess_id}",
                                             label_visibility="collapsed")
                else:
                    if st.button(display_name, key=f"chat_{sess_id}"):
                        st.session_state.session_id = sess_id
                        st.session_state.chat_history = load_chat_history(sess_id)
                        st.rerun()

            with chat_row[1]:
                if not st.session_state.get(f"renaming_{sess_id}", False):
                    if st.button("⋮", key=f"menu_{sess_id}"):
                        st.session_state[f"menu_open_{sess_id}"] = not st.session_state.get(f"menu_open_{sess_id}", False)

            if st.session_state.get(f"menu_open_{sess_id}", False):
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("✏️ Rename", key=f"rename_{sess_id}"):
                        st.session_state[f"renaming_{sess_id}"] = True
                        st.session_state[f"menu_open_{sess_id}"] = False
                        st.rerun()
                with col2:
                    if st.button("🗑️ Delete", key=f"delete_{sess_id}"):
                        delete_chat_session(sess_id)
                        st.session_state.all_sessions = load_user_chat_sessions(st.session_state.user_email)
                        if st.session_state.session_id == sess_id:
                            if st.session_state.all_sessions:
                                st.session_state.session_id = st.session_state.all_sessions[0][0]
                                st.session_state.chat_history = load_chat_history(st.session_state.session_id)
                            else:
                                st.session_state.session_id = None
                                st.session_state.chat_history = []
                        st.rerun()

            if st.session_state.get(f"renaming_{sess_id}", False):
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("💾 Save", key=f"save_rename_{sess_id}"):
                        new_title = st.session_state.get(f"rename_input_{sess_id}", "").strip()
                        update_session_title(sess_id, new_title)
                        st.session_state[f"renaming_{sess_id}"] = False
                        st.session_state.all_sessions = load_user_chat_sessions(st.session_state.user_email)
                        st.rerun()
                with col2:
                    if st.button("❌ Cancel", key=f"cancel_rename_{sess_id}"):
                        st.session_state[f"renaming_{sess_id}"] = False
                        st.rerun()

    st.sidebar.markdown("---")
    if st.sidebar.button("🆕 Start New Chat"):
        st.session_state.session_id = None
        st.session_state.chat_history = []
        st.rerun()

def render_chatbot():
    st.markdown(
        f"""
        <div style="display:flex; align-items:center; gap:10px;">
            <img src="https://cdn-icons-png.flaticon.com/512/4359/4359879.png" width="40"/>
            <div>
                <h3>👋 Welcome, <span style='color:#047857'>{st.session_state.user_email}</span>!</h3>
                <p style="font-size:13px; color:#6b7280;">Your personal AI health assistant is online 🩺</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    render_chat_history()
    llm = init_model()

    user_input = st.chat_input("💬 Ask HealthBot...")

    if user_input:
        if st.session_state.session_id is None:
            new_id = create_new_chat_session(st.session_state.user_email)
            st.session_state.session_id = new_id

        process_user_input(user_input, llm)

    render_sidebar()

# ------------------------------------
# Sidebar Navigation
# ------------------------------------
def sidebar_nav():
    st.sidebar.markdown("### Navigation")

    if st.sidebar.button("🏠 Home"):
        st.session_state.active_page = "chat"
        st.rerun()

    if st.sidebar.button("👤 Account"):
        st.session_state.active_page = "account"
        st.rerun()

    # ✅ Feedback button added
    if st.sidebar.button("💬 Feedback"):
        st.session_state.active_page = "feedback"
        st.rerun()
    # Only show Admin Dashboard to admin user
    if st.session_state.user_email == "admin@gmail.com":
        if st.sidebar.button("🛠️ Admin Dashboard"):
            st.session_state.active_page = "admin"
            st.rerun()

    if st.sidebar.button("🚪 Logout"):
        st.session_state.logged_in = False
        st.session_state.user_email = ""
        st.session_state.active_page = "login"
        st.session_state.chat_history = []
        st.session_state.all_sessions = []
        st.session_state.session_id = None
        st.rerun()

# ------------------------------------
# App Entry Point
# ------------------------------------
init_db()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "active_page" not in st.session_state:
    st.session_state.active_page = "login"
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "all_sessions" not in st.session_state:
    st.session_state.all_sessions = []
if "session_id" not in st.session_state:
    st.session_state.session_id = None

if not st.session_state.logged_in:
    user_authentication()
else:
    sidebar_nav()

    if st.session_state.active_page == "chat":
        render_chatbot()
    elif st.session_state.active_page == "account":
        render_account_page()
    elif st.session_state.active_page == "feedback":   # ✅ Added routing
        render_feedback_page()
    elif st.session_state.active_page == "admin":
        render_admin_page()

