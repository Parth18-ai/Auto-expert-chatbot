import json
import requests
import streamlit as st

# Configure page settings
st.set_page_config(
    page_title="AutoExpert Chat", page_icon="🚗", layout="centered"
)

st.title("🚗 AutoExpert Chatbot")
st.write(
    "Ask me anything about cars, maintenance, or troubleshooting! Powered by your local Ollama model."
)

# FastAPI backend endpoint
BACKEND_URL = "http://localhost:8000/chat"

# Initialize chat history in session state if it doesn't exist
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display prior chat messages from history on app rerun
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# React to user input via the prompt bar at the bottom
if prompt := st.chat_input("Ask AutoExpert a question..."):
    # Append user message to state and display it
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Format history for backend payload (expects role and content)
    history_payload = [
        {"role": m["role"], "content": m["content"]}
        for m in st.session_state.messages[:-1]
    ]

    # Display assistant response container with streaming
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        full_response = ""

        try:
            # Send POST request to FastAPI backend with streaming enabled
            response = requests.post(
                BACKEND_URL,
                json={"message": prompt, "history": history_payload},
                stream=True,
                timeout=60,
            )

            # Process Server-Sent Events (SSE) stream
            for line in response.iter_lines():
                if line:
                    decoded_line = line.decode("utf-8")
                    if decoded_line.startswith("data: "):
                        data_content = decoded_line[6:]

                        # Check for completion signal
                        if data_content == "[DONE]":
                            break

                        try:
                            # Parse JSON chunk sent from FastAPI
                            token = json.loads(data_content)
                            full_response += token
                            message_placeholder.markdown(
                                full_response + "▌"
                            )  # Typing cursor effect
                        except json.JSONDecodeError:
                            continue

            # Final update without cursor
            message_placeholder.markdown(full_response)

        except requests.exceptions.RequestException as e:
            full_response = f"⚠️ Error connecting to backend: {e}"
            message_placeholder.markdown(full_response)

        # Save assistant response to session state history
        st.session_state.messages.append(
            {"role": "assistant", "content": full_response}
        )