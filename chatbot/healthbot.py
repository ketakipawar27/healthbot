import streamlit as st
import sqlite3
from langchain_ollama import OllamaLLM
from chatbot.db_utils import update_session_title, load_user_chat_sessions   # avoid circular import


# -------------------------------------------------------
# Initialize the model
# -------------------------------------------------------
def init_model():
    return OllamaLLM(model="medalpaca2")


# -------------------------------------------------------
# Save a single message to the database
# -------------------------------------------------------
def save_message_to_db(session_id, email, role, content):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()

    c.execute(
        "INSERT INTO chat_history (session_id, email, role, content) VALUES (?, ?, ?, ?)",
        (session_id, email, role, content)
    )

    conn.commit()
    conn.close()


# -------------------------------------------------------
# Build conversation context for the model
# -------------------------------------------------------
def build_conversation_string():
    conversation = ""
    for msg in st.session_state.chat_history:
        role = "User" if msg["role"] == "user" else "HealthBot"
        conversation += f"{role}: {msg['content']}\n"

    return conversation.strip()


# -------------------------------------------------------
# Generate chat title from first user message
# -------------------------------------------------------
def generate_chat_title(first_user_message):
    llm = OllamaLLM(model="medalpaca2")

    prompt = (
        f"Summarize this message in 3 to 5 words as a topic title: "
        f"'{first_user_message}'"
    )

    # FIX: use invoke()
    title = llm.invoke(prompt).strip().replace('"', '').replace("'", '')

    if not title:
        title = first_user_message[:30] + "..."

    st.session_state.chat_title = title

    update_session_title(st.session_state.session_id, title)

    # Refresh sidebar sessions
    st.session_state.all_sessions = load_user_chat_sessions(
        st.session_state.user_email
    )


# -------------------------------------------------------
# Handle user input
# -------------------------------------------------------
def process_user_input(user_input, llm):

    # Initialize chat history if missing
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    # Save user message in local memory and database
    st.session_state.chat_history.append({"role": "user", "content": user_input})
    save_message_to_db(
        st.session_state.session_id,
        st.session_state.user_email,
        "user",
        user_input
    )

    # Generate a chat title for the first message
    if len(st.session_state.chat_history) == 1:
        generate_chat_title(user_input)

    # Build final conversation string
    full_context = build_conversation_string()

    # Display user message
    with st.chat_message("user"):
        st.markdown(user_input)

    # FIX: correct model call
    response = llm.invoke(full_context).strip()

    # Save bot response
    st.session_state.chat_history.append({"role": "bot", "content": response})
    save_message_to_db(
        st.session_state.session_id,
        st.session_state.user_email,
        "bot",
        response
    )

    # Display bot response
    with st.chat_message("bot"):
        st.markdown(response)


# -------------------------------------------------------
# Render saved chat history in UI
# -------------------------------------------------------
def render_chat_history():
    if "chat_history" in st.session_state:
        for message in st.session_state.chat_history:
            with st.chat_message("user" if message["role"] == "user" else "bot"):
                st.markdown(message["content"])
