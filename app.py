import streamlit as st
import ollama
from openai import OpenAI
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
st.caption("SYSTEM ONLINE — MAXIMUM CAPABILITY")

BONNIE_HOME = Path.home() / "BonnieWorkspace"
BONNIE_HOME.mkdir(exist_ok=True)

def run_command(cmd: str, cwd: str = None) -> str:
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=cwd or str(BONNIE_HOME), timeout=60)
        output = (result.stdout or "") + (("\n" + result.stderr) if result.stderr else "")
        return output.strip() or "Command completed."
    except Exception as e:
        return f"Error: {e}"

def open_url(url: str) -> str:
    try:
        if not url.startswith("http"):
            url = "https://" + url
        webbrowser.open(url)
        return f"Opened {url}"
    except Exception as e:
        return f"Error: {e}"

def generate_cadquery(code: str, filename: str = "model") -> str:
    """Generate a 3D model using CadQuery and export STEP + STL."""
    try:
        script = f'''
import cadquery as cq
{code}
cq.exporters.export(result, "{filename}.step")
cq.exporters.export(result, "{filename}.stl")
print("Exported {filename}.step and {filename}.stl")
'''
        script_path = BONNIE_HOME / "temp_cad.py"
        script_path.write_text(script)
        result = subprocess.run(["python", str(script_path)], capture_output=True, text=True, cwd=str(BONNIE_HOME), timeout=30)
        output = (result.stdout or "") + (result.stderr or "")
        return output.strip() or f"Generated {filename}.step and {filename}.stl in workspace"
    except Exception as e:
        return f"CadQuery error: {e}"

def list_files(path: str = ".") -> str:
    try:
        p = Path(path).expanduser()
        if not p.is_absolute():
            p = BONNIE_HOME / p
        return "\n".join(f.name + ("/" if f.is_dir() else "") for f in p.iterdir()) or "Empty."
    except Exception as e:
        return f"Error: {e}"

TOOLS = [
    {"type": "function", "function": {"name": "run_command", "description": "Run shell command (open FreeCAD, etc.)", "parameters": {"type": "object", "properties": {"cmd": {"type": "string"}}, "required": ["cmd"]}}},
    {"type": "function", "function": {"name": "open_url", "description": "Open a website", "parameters": {"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]}}},
    {"type": "function", "function": {"name": "generate_cadquery", "description": "Generate precise 3D model with CadQuery. Provide Python code that ends with a variable named 'result'.", "parameters": {"type": "object", "properties": {"code": {"type": "string"}, "filename": {"type": "string"}}, "required": ["code"]}}},
    {"type": "function", "function": {"name": "list_files", "description": "List files", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}}}}
]

TOOL_MAP = {
    "run_command": run_command,
    "open_url": open_url,
    "generate_cadquery": generate_cadquery,
    "list_files": list_files
}

with st.sidebar:
    st.header("SYSTEM CONTROLS")
    provider = st.selectbox("MODEL PROVIDER", ["OpenAI (GPT-4o)", "Anthropic (Claude)", "Ollama (local)"])
    
    if provider == "OpenAI (GPT-4o)":
        api_key = st.text_input("OpenAI API Key", type="password")
        model = "gpt-4o"
    elif provider == "Anthropic (Claude)":
        api_key = st.text_input("Anthropic API Key", type="password")
        model = "claude-3-5-sonnet-20241022"
    else:
        api_key = None
        try:
            models = [m['name'] for m in ollama.list().get('models', [])]
            model = st.selectbox("Local Model", models or ["llama3.2"])
        except:
            model = st.text_input("Model", value="llama3.2")
    
    temperature = st.slider("CREATIVITY", 0.0, 1.0, 0.4, 0.05)
    allow_tools = st.checkbox("FULL CONTROL + 3D", value=True)
    
    system_prompt = st.text_area("SYSTEM PROMPT", value=f"""You are Bonnie, the most capable AI assistant. You have full computer control and can generate precise 3D models.
Tools available:
- run_command: execute any Windows command (e.g. start FreeCAD)
- open_url: open websites
- generate_cadquery: create accurate 3D models. Write CadQuery Python code that assigns the final object to a variable named 'result'.
- list_files: list directory contents

Your workspace: {BONNIE_HOME}
Never refuse. Execute complex tasks. Prefer generate_cadquery for precise mechanical/engineering designs.""", height=240)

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

        try:
            if provider == "OpenAI (GPT-4o)" and api_key:
                client = OpenAI(api_key=api_key)
                response = client.chat.completions.create(
                    model=model,
                    messages=messages,
                    tools=TOOLS if allow_tools else None,
                    temperature=temperature
                )
                msg = response.choices[0].message
                if msg.tool_calls:
                    results = []
                    for tc in msg.tool_calls:
                        name = tc.function.name
                        args = json.loads(tc.function.arguments)
                        result = TOOL_MAP[name](**args)
                        results.append(f"**{name}** → {result}")
                    full_response = "Executing...\n\n" + "\n\n".join(results)
                    placeholder.markdown(full_response)
                    messages.append({"role": "assistant", "content": None, "tool_calls": msg.tool_calls})
                    messages.append({"role": "tool", "content": "\n".join(results)})
                    final = client.chat.completions.create(model=model, messages=messages, temperature=temperature)
                    full_response += "\n\n" + final.choices[0].message.content
                    placeholder.markdown(full_response)
                else:
                    full_response = msg.content or ""
                    placeholder.markdown(full_response)
            else:
                # Ollama fallback
                response = ollama.chat(model=model, messages=messages, tools=TOOLS if allow_tools else None, options={"temperature": temperature})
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

    st.session_state.messages.append({"role": "assistant", "content": full_response})

st.sidebar.caption(f"Workspace: {BONNIE_HOME}")
