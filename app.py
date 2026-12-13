from __future__ import annotations

import os

import streamlit as st
from dotenv import load_dotenv

from ai.agent import MODEL_DEFAULT, answer_with_groq
from ai.local_mode import answer_locally

load_dotenv()

st.set_page_config(page_title="Hardware AI Assistant", page_icon="💻", layout="wide")
st.title("💻 Hardware AI Assistant")
st.caption("Ask questions about your Linux laptop. The assistant inspects real system data instead of guessing.")

with st.sidebar:
    st.header("Settings")
    env_key = os.getenv("GROQ_API_KEY", "")
    api_key = st.text_input("Groq API key", value=env_key, type="password", help="Optional. Without a key, the app runs in deterministic local-only inspection mode.")
    model = st.text_input("Groq model", value=os.getenv("GROQ_MODEL", MODEL_DEFAULT))
    st.divider()
    if api_key.strip():
        st.success("AI tool-calling mode enabled")
        st.caption("Your question and collected hardware output are sent to Groq for the answer.")
    else:
        st.info("Local-only mode")
        st.caption("No question or hardware data is sent to a cloud model. Responses are structured snapshots, not LLM-generated.")
    st.divider()
    st.markdown("**Safety**")
    st.caption("Only fixed, read-only inspection tools are available. No arbitrary shell commands, installs, or system changes are allowed.")
    st.markdown("**Environment note**")
    st.caption("Under WSL2, memory, disks, GPU and firmware details may be virtualized or unavailable.")
    if st.button("Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

if "messages" not in st.session_state:
    st.session_state.messages = []

quick_prompts = [
    "Give me an overview of my laptop hardware.",
    "How many CPU cores and threads do I have?",
    "How much RAM is visible to Linux?",
    "Is my disk NVMe or SATA?",
    "What GPU can Linux detect?",
    "Can I upgrade my RAM, and how much?",
]
with st.expander("Try a sample question", expanded=not st.session_state.messages):
    columns = st.columns(2)
    for index, prompt in enumerate(quick_prompts):
        if columns[index % 2].button(prompt, key=f"quick_{index}", use_container_width=True):
            st.session_state.pending_prompt = prompt

for item in st.session_state.messages:
    with st.chat_message(item["role"]):
        st.markdown(item["content"])
        if item.get("trace"):
            with st.expander("Hardware tools used / raw evidence"):
                for trace_item in item["trace"]:
                    st.markdown(f"**{trace_item['tool']}**")
                    st.json(trace_item["result"])

pending = st.session_state.pop("pending_prompt", None)
question = st.chat_input("Ask about your CPU, RAM, SSD, GPU, or motherboard...")
if pending or question:
    user_question = pending or question
    st.session_state.messages.append({"role": "user", "content": user_question})
    with st.chat_message("user"):
        st.markdown(user_question)

    with st.chat_message("assistant"):
        with st.spinner("Inspecting hardware and preparing an answer..."):
            try:
                if api_key.strip():
                    history = st.session_state.messages[:-1]
                    answer, trace = answer_with_groq(api_key, user_question, history, model.strip() or MODEL_DEFAULT)
                else:
                    answer, trace = answer_locally(user_question)
                st.markdown(answer)
                if trace:
                    with st.expander("Hardware tools used / raw evidence"):
                        for trace_item in trace:
                            st.markdown(f"**{trace_item['tool']}**")
                            st.json(trace_item["result"])
                st.session_state.messages.append({"role": "assistant", "content": answer, "trace": trace})
            except Exception as exc:
                safe_message = (
                    "I couldn't complete that request. Check your internet connection, Groq API key, and model name. "
                    f"Technical detail: `{exc.__class__.__name__}: {str(exc)[:250]}`"
                )
                st.error(safe_message)
                st.session_state.messages.append({"role": "assistant", "content": safe_message, "trace": []})
