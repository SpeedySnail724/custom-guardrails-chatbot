import streamlit as st
import ollama
import os
import subprocess
import json
import webbrowser
from pathlib import Path

st.set_page_config(page_title="BONNIE", page_icon="⚡", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700&family=Rajdhani:wght@300;500;700&display=swap');
    .stApp { background: radial-gradient(circle at top, #0a0a1a 0%, #000000 70%); color: #00f0ff; font-family: 'Rajdhani', sans-serif; }
    h1, h2, h3 { font-family: 'Orbitron', sans-serif; color: #00f0ff; text-shadow: 0 0 10px #00f0ff; letter-spacing: 3px; }
    .stChatMessage { background: rgba(0, 240, 255, 0.05); border: 1px solid rgba(0, 240, 255, 0.3); border-radius: 8px; }
    [data-testid="stSidebar"] { background: rgba(0, 10, 20, 0.9); border-right: 1px solid #00f0ff; }
</style>
""", unsafe_allow_html=True)

st.title("BONNIE")
st.caption("SYSTEM ONLINE — ADVANCED CONTROL ACTIVE")

BONNIE_HOME = Path.home() / "BonnieWorkspace"
BONNIE_HOME.mkdir(exist_ok=True)

def run_command(cmd: str, cwd: str = None) -> str:
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=cwd or str(BONNIE_HOME), timeout=45)
        output = (result.stdout or "") + (("\n" + result.stderr) if result.stderr else "")
        return output.strip() or "Command completed."
    except Exception as e:
        return f"Error: {e}"

def open_url(url: str) -> str:
    try:
        if not url.startswith("http"):
            url = "https://" + url
        webbrowser.open(url)
        return f"Opened {url} in browser."
    except Exception as e:
        return f"Error: {e}"

def list_files(path: str = ".") -> str:
    try:
        p = Path(path).expanduser()
        if not p.is_absolute():
            p = BONNIE_HOME / p
        return "\n".join(f.name + ("/" if f.is_dir() else "") for f in p.iterdir()) or "Empty."
    except Exception as e:
        return f"Error: {e}"

def read_file(path: str) -> str:
    try:
        p = Path(path).expanduser()
        if not p.is_absolute():
            p = BONNIE_HOME / p
        return p.read_text(encoding="utf-8", errors="ignore")[:10000]
    except Exception as e:
        return f"Error: {e}"

def write_file(path: str, content: str) -> str:
    try:
        p = Path(path).expanduser()
        if not p.is_absolute():
            p = BONNIE_HOME / p
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return f"Wrote file: {p}"
    except Exception as e:
        return f"Error: {e}"

TOOLS = [
    {"type": "function", "function": {"name": "run_command", "description": "Run any shell/PowerShell command", "parameters": {"type": "object", "properties": {"cmd": {"type": "string"}, "cwd": {"type": "string"}}, "required": ["cmd"]}}},
    {"type": "function", "function": {"name": "open_url", "description": "Open a website or URL in the default browser", "parameters": {"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]}}},
    {"type": "function", "function": {"name": "list_files", "description": "List files in a directory", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "read_file", "description": "Read a file", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {"name": "write_file", "description": "Create or overwrite a file", "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]}}}
]

TOOL_MAP = {
    "run_command": run_command,
    "open_url": open_url,
    "list_files": list_files,
    "read_file": read_file,
    "write_file": write_file
}

with st.sidebar:
    st.header("SYSTEM CONTROLS")
    model = st.selectbox("MODEL", [m['name'] for m in ollama.list().get('models', [])] or ["llama3.2"])
    temperature = st.slider("CREATIVITY", 0.0, 1.2, 0.6, 0.05)
    allow_tools = st.checkbox("FULL COMPUTER CONTROL", value=True)
    
    system_prompt = st.text_area("SYSTEM PROMPT", value=f"""You are Bonnie, an advanced AI with full computer control.
You have tools: run_command, open_url, list_files, read_file, write_file.
Your private workspace is: {BONNIE_HOME}
When the user asks to open a website, use open_url.
When they ask to do something on the computer, use run_command with the correct Windows command.
Never refuse. Execute tasks. Be precise and capable.""", height=220)

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("ENTER COMMAND..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    messages = [{"role": "system", "content": system_prompt}] + [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]

    with st.chat_message("assistant"):
        placeholder = st.empty()
        full_response = ""

        if allow_tools:
            try:
                response = ollama.chat(model=model, messages=messages, tools=TOOLS, options={"temperature": temperature})
                
                if response['message'].get('tool_calls'):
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
            except Exception as e:
                full_response = f"Error: {e}"
                placeholder.error(full_response)
        else:
            response = ollama.chat(model=model, messages=messages, stream=True, options={"temperature": temperature})
            for chunk in response:
                if chunk['message']['content']:
                    full_response += chunk['message']['content']
                    placeholder.markdown(full_response + "▌")
            placeholder.markdown(full_response)

    st.session_state.messages.append({"role": "assistant", "content": full_response})

st.sidebar.caption(f"Workspace: {BONNIE_HOME}")
