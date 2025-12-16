import streamlit as st
from config import DISCLAIMER, TITLE, CATEGORIES, EXAMPLES
import sqlite3

def create_new_chat_session(email):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("INSERT INTO chat_sessions (email) VALUES (?)", (email,))
    conn.commit()
    session_id = c.lastrowid
    conn.close()
    return session_id

def load_chat_history(session_id):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("SELECT role, content FROM chat_history WHERE session_id=?", (session_id,))
    rows = c.fetchall()
    conn.close()
    return [{"role": r, "content": c} for r, c in rows]

def load_user_chat_sessions(email):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("SELECT session_id FROM chat_sessions WHERE email=? ORDER BY session_id DESC", (email,))
    sessions = [row[0] for row in c.fetchall()]
    conn.close()
    return sessions

def render_header():
    st.title(TITLE)
    st.markdown(DISCLAIMER)

def render_sidebar():
    s = st.session_state

    # Sidebar CSS styling for buttons and layout
    st.markdown("""
        <style>
        /* Sidebar container styling */
        .sidebar .block-container {
            padding: 1rem 1.5rem;
            background: #f9f9f9;
            border-radius: 12px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        }

        /* Headings */
        .sidebar h2 {
            font-size: 1.3rem;
            font-weight: 700;
            margin-bottom: 0.5rem;
            color: #111;
            border-bottom: 2px solid #34d399; /* soft green underline */
            padding-bottom: 0.25rem;
        }

        /* Selectbox style */
        .sidebar .stSelectbox > div {
            border-radius: 8px;
            border: 1px solid #ccc;
            padding: 6px 12px;
            background-color: white;
            color: #333;
            font-weight: 500;
        }

        /* Buttons styling */
        .stButton > button {
            background-color: #34d399;  /* Soft green */
            color: white;
            border-radius: 10px;
            border: none;
            font-size: 16px;
            padding: 10px 0;
            margin: 6px 0;
            width: 100%;
            font-weight: 600;
            box-shadow: 0 2px 6px rgb(52 211 153 / 0.4);
            transition: background-color 0.3s ease, transform 0.2s ease;
        }

        .stButton > button:hover {
            background-color: #059669;  /* Darker green */
            cursor: pointer;
            transform: translateY(-2px);
            box-shadow: 0 6px 12px rgb(5 150 105 / 0.5);
        }

        /* Active chat button */
        .active-chat {
            background-color: #10b981 !important;
            box-shadow: 0 0 12px #10b981;
            font-weight: 700;
        }

        /* Section spacing */
        .sidebar .section {
            margin-bottom: 2rem;
        }

        /* Example text style */
        .example-text {
            font-size: 0.9rem;
            font-style: italic;
            color: #555;
            margin-bottom: 1rem;
        }
        </style>
    """, unsafe_allow_html=True)

    with st.sidebar:
        st.markdown('<div class="section">', unsafe_allow_html=True)
        st.header("Guided Assistance")

        category = st.selectbox("Choose a category", CATEGORIES)
        st.markdown(f'<p class="example-text">Example question: {EXAMPLES[category]}</p>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="section">', unsafe_allow_html=True)
        st.header("Previous Chats")

        if "user_email" in s:
            if "all_sessions" not in s:
                s.all_sessions = load_user_chat_sessions(s.user_email)

            if s.all_sessions:
                # Use radio buttons to select session instead of many buttons
                session_labels = [f"Chat {i+1}" for i in range(len(s.all_sessions))]
                # Find currently selected chat index (if any)
                selected_idx = 0
                if hasattr(s, "session_id") and s.session_id in s.all_sessions:
                    selected_idx = s.all_sessions.index(s.session_id)

                chosen = st.radio(
                    "Select Chat Session",
                    options=session_labels,
                    index=selected_idx,
                    key="chat_session_selector"
                )

                # On radio selection change, update session_id and chat_history
                chosen_idx = session_labels.index(chosen)
                new_session_id = s.all_sessions[chosen_idx]
                if new_session_id != s.get("session_id", None):
                    s.session_id = new_session_id
                    s.chat_history = load_chat_history(new_session_id)
                    st.experimental_rerun()

            else:
                st.info("No previous chats available.")

            # New Chat button (highlighted)
            if st.button("🆕 Start New Chat"):
                new_id = create_new_chat_session(s.user_email)
                s.session_id = new_id
                s.chat_history = []
                s.all_sessions = load_user_chat_sessions(s.user_email)
                st.experimental_rerun()
        else:
            st.warning("Please log in to see your chat sessions.")
        st.markdown('</div>', unsafe_allow_html=True)
