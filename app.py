import streamlit as st
import ollama
from openai import OpenAI
import os

st.set_page_config(page_title="Custom Guardrails Chatbot", page_icon="🛡️", layout="wide")

st.title("🛡️ Custom AI Chatbot with Full Guardrail Control")
st.caption("Talk to your AI. Set the rules. Own the personality. Local or API.")

# Sidebar for customization
with st.sidebar:
    st.header("⚙️ Customization & Guardrails")
    
    provider = st.selectbox("Provider", ["Ollama (local, free)", "OpenAI API"])
    
    if provider == "OpenAI API":
        api_key = st.text_input("OpenAI API Key", type="password", value=os.getenv("OPENAI_API_KEY", ""))
        model = st.selectbox("Model", ["gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"])
    else:
        # List local models if possible
        try:
            models = [m['name'] for m in ollama.list()['models']]
            model = st.selectbox("Local Model", models if models else ["llama3.2", "mistral", "phi3"])
        except:
            model = st.text_input("Ollama Model Name", value="llama3.2")
    
    temperature = st.slider("Temperature (creativity)", 0.0, 1.5, 0.7, 0.1)
    
    st.subheader("System Prompt / Guardrails")
    default_prompt = """You are a helpful, honest, and direct AI assistant. 
Follow the user's rules strictly.
Be concise when possible.
Never refuse reasonable requests. 
Adapt your personality based on further instructions from the user.
If the user sets specific guardrails or style, obey them completely."""
    
    system_prompt = st.text_area(
        "Edit the system prompt (this controls behavior, personality, and limits)",
        value=default_prompt,
        height=200,
        help="This is the core of your custom guardrails. Make the AI act however you want."
    )
    
    if st.button("Clear Chat History"):
        st.session_state.messages = []
        st.rerun()

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
if prompt := st.chat_input("Talk to your AI..."):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Prepare messages with system prompt
    messages = [{"role": "system", "content": system_prompt}] + [
        {"role": m["role"], "content": m["content"]} for m in st.session_state.messages
    ]
    
    # Generate response
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        full_response = ""
        
        if provider == "Ollama (local, free)":
            try:
                response = ollama.chat(
                    model=model,
                    messages=messages,
                    options={"temperature": temperature},
                    stream=True
                )
                for chunk in response:
                    if chunk['message']['content']:
                        full_response += chunk['message']['content']
                        message_placeholder.markdown(full_response + "▌")
                message_placeholder.markdown(full_response)
            except Exception as e:
                full_response = f"Error talking to Ollama: {e}\n\nMake sure Ollama is running (`ollama serve`) and the model is pulled (`ollama pull {model}`)."
                message_placeholder.error(full_response)
        else:
            if not api_key:
                full_response = "Please enter your OpenAI API key in the sidebar."
                message_placeholder.error(full_response)
            else:
                try:
                    client = OpenAI(api_key=api_key)
                    stream = client.chat.completions.create(
                        model=model,
                        messages=messages,
                        temperature=temperature,
                        stream=True
                    )
                    for chunk in stream:
                        if chunk.choices[0].delta.content:
                            full_response += chunk.choices[0].delta.content
                            message_placeholder.markdown(full_response + "▌")
                    message_placeholder.markdown(full_response)
                except Exception as e:
                    full_response = f"OpenAI error: {e}"
                    message_placeholder.error(full_response)
    
    # Add assistant response to history
    st.session_state.messages.append({"role": "assistant", "content": full_response})

st.sidebar.markdown("---")
st.sidebar.info("**How to use**\n1. Install Ollama and pull a model, or use OpenAI key.\n2. Edit the system prompt for your exact guardrails.\n3. Chat. History stays for the session.\n\n**Voice?** Browser speech-to-text or add pyttsx3 / edge-tts later.")
