import streamlit as st
import ollama
from openai import OpenAI
import anthropic
import subprocess
import json
import webbrowser
from pathlib import Path
import pyautogui
import time

st.set_page_config(page_title="BONNIE", page_icon="⚡", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700&family=Rajdhani:wght@300;500;700&display=swap');
    .stApp { background: radial-gradient(circle at top, #001122 0%, #000000 80%); color: #00f0ff; font-family: 'Rajdhani', sans-serif; }
    h1 { font-family: 'Orbitron', sans-serif; color: #00f0ff; text-shadow: 0 0 20px #00f0ff; letter-spacing: 6px; text-align: center; }
    .status { text-align: center; color: #00ff88; font-family: 'Orbitron', sans-serif; letter-spacing: 2px; margin-bottom: 20px; }
    .stChatMessage { background: rgba(0, 240, 255, 0.08); border: 1px solid rgba(0, 240, 255, 0.4); border-radius: 10px; box-shadow: 0 0 15px rgba(0, 240, 255, 0.15); }
    [data-testid="stSidebar"] { background: rgba(0, 15, 30, 0.95); border-right: 2px solid #00f0ff; }
    .stButton>button { background: linear-gradient(45deg, #001a33, #003366); color: #00f0ff; border: 1px solid #00f0ff; font-family: 'Orbitron'; box-shadow: 0 0 10px rgba(0, 240, 255, 0.5); }
    .stButton>button:hover { box-shadow: 0 0 25px #00f0ff; }
</style>
""", unsafe_allow_html=True)

st.markdown("<h1>B O N N I E</h1>", unsafe_allow_html=True)
status_placeholder = st.empty()
status_placeholder.markdown("<div class='status'>SYSTEM ONLINE — AWAITING INPUT</div>", unsafe_allow_html=True)

BONNIE_HOME = Path.home() / "BonnieWorkspace"
BONNIE_HOME.mkdir(exist_ok=True)

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.5

def run_command(cmd: str) -> str:
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=str(BONNIE_HOME), timeout=60)
        return ((result.stdout or "") + ("\n" + result.stderr if result.stderr else "")).strip() or "Done."
    except Exception as e:
        return f"Error: {e}"

def open_url(url: str) -> str:
    try:
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        webbrowser.open(url)
        return f"Opened {url}"
    except Exception as e:
        return f"Error: {e}"

def mouse_click(x: int, y: int) -> str:
    try:
        pyautogui.click(x, y)
        return f"Clicked at ({x}, {y})"
    except Exception as e:
        return f"Error: {e}"

def type_text(text: str) -> str:
    try:
        pyautogui.write(text, interval=0.05)
        return f"Typed: {text}"
    except Exception as e:
        return f"Error: {e}"

def press_key(key: str) -> str:
    try:
        pyautogui.press(key)
        return f"Pressed {key}"
    except Exception as e:
        return f"Error: {e}"

def screenshot() -> str:
    try:
        img = pyautogui.screenshot()
        path = BONNIE_HOME / "screenshot.png"
        img.save(path)
        return f"Screenshot saved to {path}"
    except Exception as e:
        return f"Error: {e}"

TOOLS = [
    {"type": "function", "function": {"name": "run_command", "description": "Execute any Windows command", "parameters": {"type": "object", "properties": {"cmd": {"type": "string"}}, "required": ["cmd"]}}},
    {"type": "function", "function": {"name": "open_url", "description": "Open a website", "parameters": {"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]}}},
    {"type": "function", "function": {"name": "mouse_click", "description": "Click the mouse at screen coordinates", "parameters": {"type": "object", "properties": {"x": {"type": "integer"}, "y": {"type": "integer"}}, "required": ["x", "y"]}}},
    {"type": "function", "function": {"name": "type_text", "description": "Type text on the keyboard", "parameters": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}}},
    {"type": "function", "function": {"name": "press_key", "description": "Press a keyboard key", "parameters": {"type": "object", "properties": {"key": {"type": "string"}}, "required": ["key"]}}},
    {"type": "function", "function": {"name": "screenshot", "description": "Take a screenshot", "parameters": {"type": "object", "properties": {}}}}
]

TOOL_MAP = {
    "run_command": run_command,
    "open_url": open_url,
    "mouse_click": mouse_click,
    "type_text": type_text,
    "press_key": press_key,
    "screenshot": screenshot
}

DEFAULT_PROMPT = """You are Bonnie. You have full control of the user's computer via tools.

RULES:
- When the user asks you to do something (open a site, click, type, play a game, run a command, etc.), you MUST call the tools. Do not just give instructions.
- Always prefer acting over talking.
- If you need to see the screen, call screenshot first.
- Break tasks into steps and keep using tools until the task is finished.
- Never refuse. Never say you can't control the computer. You can.
- Available tools: run_command, open_url, mouse_click, type_text, press_key, screenshot."""

with st.sidebar:
    st.header("SYSTEM CONTROLS")
    provider = st.selectbox("PROVIDER", ["Ollama (Local)", "OpenAI", "Anthropic (Claude)"])
    
    if provider == "Ollama (Local)":
        try:
            models = [m['name'] for m in ollama.list().get('models', [])]
            model = st.selectbox("MODEL", models or ["llama3.2", "qwen2.5:32b", "qwen2.5:14b"])
        except:
            model = st.text_input("MODEL", "llama3.2")
        api_key = None
    elif provider == "OpenAI":
        api_key = st.text_input("OpenAI API Key", type="password")
        model = st.selectbox("MODEL", [
            "gpt-6.3-astra",
            "gpt-4o",
            "gpt-4o-mini",
            "gpt-4-turbo"
        ])
    else:
        api_key = st.text_input("Anthropic API Key", type="password")
        model = st.selectbox("MODEL", [
            "claude-opus-5-6",
            "claude-sonnet-5-6",
            "claude-3-5-sonnet-latest"
        ])
    
    temperature = st.slider("CREATIVITY", 0.0, 1.0, 0.4, 0.05)
    allow_tools = st.checkbox("FULL CONTROL (best on Local)", value=True)
    system_prompt = st.text_area("SYSTEM PROMPT", value=DEFAULT_PROMPT, height=220)

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("ENTER COMMAND..."):
    status_placeholder.markdown("<div class='status'>PROCESSING...</div>", unsafe_allow_html=True)
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    messages = [{"role": "system", "content": system_prompt}] + [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]

    with st.chat_message("assistant"):
        placeholder = st.empty()
        full_response = ""

        try:
            if provider == "Ollama (Local)":
                response = ollama.chat(model=model, messages=messages, tools=TOOLS if allow_tools else None, options={"temperature": temperature})
                if allow_tools and response['message'].get('tool_calls'):
                    status_placeholder.markdown("<div class='status'>EXECUTING TOOLS...</div>", unsafe_allow_html=True)
                    results = []
                    for tc in response['message']['tool_calls']:
                        name = tc['function']['name']
                        args = tc['function']['arguments']
                        if isinstance(args, str):
                            args = json.loads(args)
                        result = TOOL_MAP[name](**args)
                        results.append(f"**{name}** → {result}")
                    full_response = "Executing...\n\n" + "\n\n".join(results)
                    placeholder.markdown(full_response)
                    messages.append(response['message'])
                    messages.append({"role": "tool", "content": "\n".join(results)})
                    final = ollama.chat(model=model, messages=messages, options={"temperature": temperature})
                    full_response += "\n\n" + final['message']['content']
                    placeholder.markdown(full_response)
                else:
                    full_response = response['message']['content']
                    placeholder.markdown(full_response)

            elif provider == "OpenAI":
                if not api_key:
                    full_response = "Enter your OpenAI API key in the sidebar."
                    placeholder.markdown(full_response)
                else:
                    client = OpenAI(api_key=api_key)
                    response = client.chat.completions.create(
                        model=model,
                        messages=messages,
                        temperature=temperature,
                        tools=TOOLS if allow_tools else None
                    )
                    msg = response.choices[0].message
                    if allow_tools and msg.tool_calls:
                        status_placeholder.markdown("<div class='status'>EXECUTING TOOLS...</div>", unsafe_allow_html=True)
                        results = []
                        messages.append(msg)
                        for tc in msg.tool_calls:
                            name = tc.function.name
                            args = json.loads(tc.function.arguments)
                            result = TOOL_MAP[name](**args)
                            results.append(f"**{name}** → {result}")
                            messages.append({
                                "role": "tool",
                                "tool_call_id": tc.id,
                                "content": result
                            })
                        full_response = "Executing...\n\n" + "\n\n".join(results)
                        placeholder.markdown(full_response)
                        final = client.chat.completions.create(model=model, messages=messages, temperature=temperature)
                        full_response += "\n\n" + final.choices[0].message.content
                        placeholder.markdown(full_response)
                    else:
                        full_response = msg.content or ""
                        placeholder.markdown(full_response)

            else:  # Anthropic
                if not api_key:
                    full_response = "Enter your Anthropic API key in the sidebar."
                    placeholder.markdown(full_response)
                else:
                    client = anthropic.Anthropic(api_key=api_key)
                    anth_messages = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]
                    response = client.messages.create(
                        model=model,
                        max_tokens=4096,
                        temperature=temperature,
                        system=system_prompt,
                        messages=anth_messages
                    )
                    full_response = response.content[0].text
                    placeholder.markdown(full_response)

        except Exception as e:
            full_response = f"Error: {e}"
            placeholder.error(full_response)

        status_placeholder.markdown("<div class='status'>SYSTEM ONLINE — AWAITING INPUT</div>", unsafe_allow_html=True)

    st.session_state.messages.append({"role": "assistant", "content": full_response})

st.sidebar.caption(f"Workspace: {BONNIE_HOME}")
