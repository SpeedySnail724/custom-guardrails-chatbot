import streamlit as st
import ollama
import subprocess
import json
import webbrowser
from pathlib import Path
import os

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
st.caption("MAXIMUM LOCAL CAPABILITY — FULLY UPGRADED")

BONNIE_HOME = Path.home() / "BonnieWorkspace"
BONNIE_HOME.mkdir(exist_ok=True)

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

def generate_cadquery(code: str, filename: str = "model") -> str:
    try:
        full_code = f"import cadquery as cq\n{code}\ncq.exporters.export(result, '{filename}.step')\ncq.exporters.export(result, '{filename}.stl')\nprint('Exported {filename}.step and {filename}.stl')"
        path = BONNIE_HOME / "temp_cad.py"
        path.write_text(full_code)
        result = subprocess.run(["python", str(path)], capture_output=True, text=True, cwd=str(BONNIE_HOME), timeout=45)
        return ((result.stdout or "") + (result.stderr or "")).strip() or f"Created {filename}.step and {filename}.stl"
    except Exception as e:
        return f"CadQuery error: {e}"

def list_files(path: str = ".") -> str:
    try:
        p = Path(path).expanduser()
        if not p.is_absolute():
            p = BONNIE_HOME / p
        return "\n".join(f.name + ("/" if f.is_dir() else "") for f in sorted(p.iterdir())) or "Empty"
    except Exception as e:
        return f"Error: {e}"

def read_file(path: str) -> str:
    try:
        p = Path(path).expanduser()
        if not p.is_absolute():
            p = BONNIE_HOME / p
        return p.read_text(encoding="utf-8", errors="ignore")[:12000]
    except Exception as e:
        return f"Error: {e}"

def write_file(path: str, content: str) -> str:
    try:
        p = Path(path).expanduser()
        if not p.is_absolute():
            p = BONNIE_HOME / p
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return f"Wrote {p}"
    except Exception as e:
        return f"Error: {e}"

TOOLS = [
    {"type": "function", "function": {"name": "run_command", "description": "Execute any Windows/PowerShell command", "parameters": {"type": "object", "properties": {"cmd": {"type": "string"}}, "required": ["cmd"]}}},
    {"type": "function", "function": {"name": "open_url", "description": "Open any website in the browser", "parameters": {"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]}}},
    {"type": "function", "function": {"name": "generate_cadquery", "description": "Create precise 3D model. Code must assign final shape to variable 'result'", "parameters": {"type": "object", "properties": {"code": {"type": "string"}, "filename": {"type": "string"}}, "required": ["code"]}}},
    {"type": "function", "function": {"name": "list_files", "description": "List files in a directory", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "read_file", "description": "Read file contents", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {"name": "write_file", "description": "Write or overwrite a file", "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]}}}
]

TOOL_MAP = {
    "run_command": run_command,
    "open_url": open_url,
    "generate_cadquery": generate_cadquery,
    "list_files": list_files,
    "read_file": read_file,
    "write_file": write_file
}

with st.sidebar:
    st.header("SYSTEM CONTROLS")
    try:
        available = [m['name'] for m in ollama.list().get('models', [])]
        model = st.selectbox("MODEL", available or ["llama3.2"])
    except:
        model = st.text_input("MODEL", value="llama3.2")
    
    temperature = st.slider("CREATIVITY", 0.0, 1.0, 0.3, 0.05)
    allow_tools = st.checkbox("FULL POWER MODE", value=True)
    
    system_prompt = st.text_area("SYSTEM PROMPT", value=f"""You are Bonnie, a highly capable local AI with full computer control and 3D generation.
You have these tools and must use them when needed:
- run_command: any shell command
- open_url: open websites
- generate_cadquery: create accurate 3D models (STEP/STL). Code must end by assigning the object to 'result'
- list_files, read_file, write_file: file operations

Workspace: {BONNIE_HOME}
Execute tasks directly. Be precise. Never refuse. Prefer tools over explanations.""", height=260)

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("COMMAND..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    messages = [{"role": "system", "content": system_prompt}] + [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]

    with st.chat_message("assistant"):
        placeholder = st.empty()
        full_response = ""

        try:
            response = ollama.chat(
                model=model,
                messages=messages,
                tools=TOOLS if allow_tools else None,
                options={"temperature": temperature}
            )

            if allow_tools and response['message'].get('tool_calls'):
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

    st.session_state.messages.append({"role": "assistant", "content": full_response})

st.sidebar.caption(f"Workspace: {BONNIE_HOME}")
st.sidebar.caption("Maximum free local upgrade complete")
