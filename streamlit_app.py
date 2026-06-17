"""Streamlit UI for the EDMOnd Student Enrollment Assistant.

Two tabs:
  - EDMOnd: chat window (bot avatar left-aligned, user text right-aligned).
  - EDMOnd logs: per-turn log of user input, tool calls, and responses.

Run with: streamlit run streamlit_app.py
"""

import json
import streamlit as st

from agent import build_chat, send
from tools import TOOL_CALLS

BOT_AVATAR = "🎓"
USER_AVATAR = "🧑"

st.set_page_config(page_title="EDMOnd", page_icon=BOT_AVATAR, layout="centered")

# Right-align the user's message bubble + avatar.
st.markdown(
    """
    <style>
    /* Right-align the user chat row (avatar + bubble) */
    div[data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarUser"]) {
        flex-direction: row-reverse;
        text-align: right;
    }
    div[data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarUser"])
        > div[data-testid="stChatMessageContent"] {
        text-align: right;
    }
    /* Soft bubble styling */
    div[data-testid="stChatMessage"] {
        padding: 0.5rem 0.75rem;
        border-radius: 14px;
        margin-bottom: 0.4rem;
    }
    div[data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarUser"]) {
        background: #e8f0fe;
    }
    div[data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarAssistant"]) {
        background: #f6f6f6;
    }
    /* Send button polish */
    button[data-testid="stChatInputSubmitButton"] {
        background-color: #1f6feb !important;
        color: white !important;
        border-radius: 999px !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def init_session() -> None:
    if "chat" not in st.session_state:
        st.session_state.chat = build_chat()
    if "messages" not in st.session_state:
        # Each entry: {"role": "user"|"assistant", "content": str}
        st.session_state.messages = []
    if "turn_log" not in st.session_state:
        # Each entry: {"user": str, "tool_calls": [...], "response": str}
        st.session_state.turn_log = []


def handle_user_message(user_input: str) -> None:
    st.session_state.messages.append({"role": "user", "content": user_input})

    calls_before = len(TOOL_CALLS)
    try:
        reply = send(st.session_state.chat, user_input)
    except Exception as e:  # noqa: BLE001
        reply = f"[error] {e}"

    new_calls = TOOL_CALLS[calls_before:]
    st.session_state.messages.append({"role": "assistant", "content": reply})
    st.session_state.turn_log.append(
        {"user": user_input, "tool_calls": new_calls, "response": reply}
    )


def render_chat_tab() -> None:
    st.subheader("Chat with EDMOnd")
    st.caption("Your friendly admissions assistant. Ask about programs, deadlines, or your application status.")

    # Render history
    for msg in st.session_state.messages:
        avatar = BOT_AVATAR if msg["role"] == "assistant" else USER_AVATAR
        with st.chat_message(msg["role"], avatar=avatar):
            st.markdown(msg["content"])

    # Input at the bottom — st.chat_input has a built-in send button.
    user_input = st.chat_input("Type your message and press send…")
    if user_input:
        handle_user_message(user_input)
        st.rerun()


def render_logs_tab() -> None:
    st.subheader("EDMOnd Logs")
    st.caption("Every turn: the user's input, any tools the agent called (with args + raw result), and the assistant's response.")

    if not st.session_state.turn_log:
        st.info("No turns yet. Switch to the EDMOnd tab and send a message.")
        return

    col1, col2 = st.columns([1, 1])
    with col1:
        if st.button("Clear logs"):
            st.session_state.turn_log = []
            st.rerun()
    with col2:
        if st.button("Reset chat session"):
            st.session_state.chat = build_chat()
            st.session_state.messages = []
            st.session_state.turn_log = []
            st.rerun()

    for i, turn in enumerate(st.session_state.turn_log, start=1):
        with st.expander(f"Turn {i} — {turn['user'][:60]}", expanded=(i == len(st.session_state.turn_log))):
            st.markdown("**User input**")
            st.code(turn["user"], language="text")

            st.markdown("**Tool calls**")
            if not turn["tool_calls"]:
                st.write("_(no tools called — answered from conversation context or escalated)_")
            else:
                for call in turn["tool_calls"]:
                    st.markdown(f"`{call['tool']}({json.dumps(call['args'])})`")
                    st.json(call["result"])

            st.markdown("**Assistant response**")
            st.code(turn["response"], language="text")


def main() -> None:
    init_session()

    tab_chat, tab_logs = st.tabs(["EDMOnd", "EDMOnd logs"])
    with tab_chat:
        render_chat_tab()
    with tab_logs:
        render_logs_tab()


if __name__ == "__main__":
    main()
