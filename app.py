import streamlit as st
import ollama
import os
import subprocess
import json
import webbrowser
from pathlib import Path
import platform

st.set_page_config(page_title="BONNIE", page_icon="⚡", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@500;700&family=Rajdhani:wght@400;600&display=swap');
    .stApp { background: #000000; color: #00f0ff; font-family: 'Rajdhani', sans-serif; }
    h1 { font-family: 'Orbitron', sans-serif; color: #00f0ff; text-shadow: 0 0 15px #00f0ff; letter-spacing: 4px; }
    .stChatMessage { background: rgba(0, 30, 40, 0.6); border: 1px solid #00aaff; border-radius: 6px; }
    [data-testid="stSidebar"] { background: #050510; border-right: 1px solid #00aaff; }
</style>
""", unsafe_allow_html=True)

st.title("BONNIE")
st.caption("MAXIMUM FREE CAPABILITY — FULL CONTROL ACTIVE")

BONNIE_HOME = Path.home() / "BonnieWorkspace"
BONNIE_HOME.mkdir(exist_ok=True)

def run_command(cmd: str) -> str:
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=str(BONNIE_HOME), timeout=90)
        out = (result.stdout or "") + (("\n" + result.stderr) if result.stderr else "")
        return out.strip() or "Done."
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
        full_code = f"import cadquery as cq\n{code}\nif 'result' not in locals():\n    result = cq.Workplane('XY').box(10,10,10)\ncq.exporters.export(result, '{filename}.step')\ncq.exporters.export(result, '{filename}.stl')\nprint('Exported {filename}.step and {filename}.stl')"
        path = BONNIE_HOME / "_cad_temp.py"
        path.write_text(full_code)
        res = subprocess.run(["python", str(path)], capture_output=True, text=True, cwd=str(BONNIE_HOME), timeout=45)
        return (res.stdout + res.stderr).strip() or f"Created {filename}.step / .stl"
    except Exception as e:
        return f"CadQuery error: {e}"

def system_info() -> str:
    return f"OS: {platform.system()} {platform.release()}\nPython: {platform.python_version()}\nWorkspace: {BONNIE_HOME}"

TOOLS = [
    {"type": "function", "function": {"name": "run_command", "description": "Execute any Windows/PowerShell command", "parameters": {"type": "object", "properties": {"cmd": {"type": "string"}}, "required": ["cmd"]}}},
    {"type": "function", "function": {"name": "open_url", "description": "Open any URL in the default browser", "parameters": {"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]}}},
    {"type": "function", "function": {"name": "generate_cadquery", "description": "Generate precise 3D model. Provide CadQuery code that creates an object assigned to 'result'.", "parameters": {"type": "object", "properties": {"code": {"type": "string"}, "filename": {"type": "string"}}, "required": ["code"]}}},
    {"type": "function", "function": {"name": "list_files", "description": "List files in a path", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "system_info", "description": "Get system information", "parameters": {"type": "object", "properties": {}}}}
]

TOOL_MAP = {
    "run_command": run_command,
    "open_url": open_url,
    "generate_cadquery": generate_cadquery,
    "list_files": lambda path=".": : "\n".join(p.name + ("/" if p.is_dir() else "") for p in (Path(path).expanduser() if Path(path).is_absolute() else BONNIE_HOME / path).iterdir()) or "Empty",
    "system_info": system_info
}

with st.sidebar:
    st.header("CONTROLS")
    try:
        models = [m["name"] for m in ollama.list().get("models", [])]
    except:
        models = ["llama3.2", "qwen2.5:32b", "qwen2.5:72b"]
    model = st.selectbox("MODEL", models or ["llama3.2"])
    temperature = st.slider("TEMPERATURE", 0.0, 1.0, 0.3, 0.05)
    tools_on = st.checkbox("FULL TOOLS + 3D", value=True)

    system_prompt = st.text_area("SYSTEM PROMPT", value=f"""You are Bonnie, a highly capable AI with full computer control and 3D modeling ability.
You have these tools and must use them when needed:
- run_command: any system command
- open_url: open websites
- generate_cadquery: create precise engineering 3D models (STEP/STL). Always assign final object to 'result'.
- list_files: explore directories
- system_info: check system status

Workspace: {BONNIE_HOME}
Be direct, precise, and execute tasks completely. Never refuse. Prefer action over explanation.""", height=260)

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if user_input := st.chat_input("COMMAND"):
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    messages = [{"role": "system", "content": system_prompt}] + [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]

    with st.chat_message("assistant"):
        box = st.empty()
        reply = ""

        try:
            response = ollama.chat(
                model=model,
                messages=messages,
                tools=TOOLS if tools_on else None,
                options={"temperature": temperature}
            )

            if response["message"].get("tool_calls"):
                tool_outputs = []
                for call in response["message"]["tool_calls"]:
                    name = call["function"]["name"]
                    args = call["function"]["arguments"]
                    if isinstance(args, str):
                        args = json.loads(args)
                    result = TOOL_MAP[name](**args) if args else TOOL_MAP[name]()
                    tool_outputs.append(f"**{name}** → {result}")

                reply = "Executing...\n\n" + "\n\n".join(tool_outputs)
                box.markdown(reply)

                messages.append(response["message"])
                messages.append({"role": "tool", "content": "\n".join(tool_outputs)})
                final = ollama.chat(model=model, messages=messages, options={"temperature": temperature})
                reply += "\n\n" + final["message"]["content"]
                box.markdown(reply)
            else:
                reply = response["message"]["content"]
                box.markdown(reply)
        except Exception as e:
            reply = f"Error: {e}"
            box.error(reply)

    st.session_state.messages.append({"role": "assistant", "content": reply})

st.sidebar.markdown("---")
st.sidebar.caption(f"Workspace: {BONNIE_HOME}")
