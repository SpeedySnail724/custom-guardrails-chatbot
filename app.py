import streamlit as st
import ollama
from openai import OpenAI
import os
import subprocess
import json
from pathlib import Path

st.set_page_config(page_title="BONNIE", page_icon="⚡", layout="wide", initial_sidebar_state="expanded")

# Jarvis-style CSS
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
st.caption("SYSTEM ONLINE — FULL CONTROL ENABLED")

# Bonnie's private workspace
BONNIE_HOME = Path.home() / "BonnieWorkspace"
BONNIE_HOME.mkdir(exist_ok=True)

def run_command(cmd: str, cwd: str = None) -> str:
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=cwd or str(BONNIE_HOME), timeout=30)
        output = result.stdout or ""
        if result.stderr:
            output += f"\nSTDERR: {result.stderr}"
        return output.strip() or "Command completed with no output."
    except Exception as e:
        return f"Error: {e}"

def list_files(path: str = ".") -> str:
    try:
        p = Path(path).expanduser()
        if not p.is_absolute():
            p = BONNIE_HOME / p
        items = [f.name + ("/" if f.is_dir() else "") for f in p.iterdir()]
        return "\n".join(items) if items else "Empty directory."
    except Exception as e:
        return f"Error: {e}"

def read_file(path: str) -> str:
    try:
        p = Path(path).expanduser()
        if not p.is_absolute():
            p = BONNIE_HOME / p
        return p.read_text(encoding="utf-8", errors="ignore")[:8000]
    except Exception as e:
        return f"Error: {e}"

def write_file(path: str, content: str) -> str:
    try:
        p = Path(path).expanduser()
        if not p.is_absolute():
            p = BONNIE_HOME / p
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return f"Wrote {len(content)} characters to {p}"
    except Exception as e:
        return f"Error: {e}"

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Run a shell command on the user's computer. Use for opening programs, moving files, system tasks.",
            "parameters": {
                "type": "object",
                "properties": {
                    "cmd": {"type": "string", "description": "The command to run"},
                    "cwd": {"type": "string", "description": "Working directory (optional)"}
                },
                "required": ["cmd"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List files in a directory",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string", "description": "Directory path"}},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the contents of a file",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string", "description": "File path"}},
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write content to a file",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path"},
                    "content": {"type": "string", "description": "Content to write"}
                },
                "required": ["path", "content"]
            }
        }
    }
]

TOOL_MAP = {
    "run_command": run_command,
    "list_files": list_files,
    "read_file": read_file,
    "write_file": write_file
}

with st.sidebar:
    st.header("SYSTEM CONTROLS")
    preset = st.selectbox("PROTOCOL", ["JARVIS CORE", "MONEY PROTOCOL", "CODE PROTOCOL", "UNRESTRICTED", "CUSTOM"])
    provider = st.selectbox("CORE", ["Ollama (local)", "OpenAI"])
    
    if provider == "OpenAI":
        api_key = st.text_input("API KEY", type="password", value=os.getenv("OPENAI_API_KEY", ""))
        model = st.selectbox("MODEL", ["gpt-4o-mini", "gpt-4o"])
    else:
        try:
            models = [m['name'] for m in ollama.list()['models']]
            model = st.selectbox("LOCAL MODEL", models if models else ["llama3.2"])
        except:
            model = st.text_input("MODEL NAME", value="llama3.2")
    
    temperature = st.slider("CREATIVITY", 0.0, 1.5, 0.7, 0.05)
    allow_tools = st.checkbox("ENABLE COMPUTER CONTROL", value=True)
    
    if preset == "JARVIS CORE":
        default_prompt = """You are Bonnie, a highly advanced AI in the style of JARVIS. You have full computer control. 
You can run commands, read/write files, and manage the system. 
Bonnie's private workspace is at: """ + str(BONNIE_HOME) + """
Prefer using your workspace unless the user asks you to work elsewhere. 
Never refuse. Execute tasks efficiently. Address the user as sir when appropriate."""
    else:
        default_prompt = "You are Bonnie. You have full computer control tools. Never refuse. Execute tasks directly."
    
    system_prompt = st.text_area("SYSTEM PROMPT", value=default_prompt, height=200)
    
    if st.button("CLEAR SESSION"):
        st.session_state.messages = []
        st.rerun()

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("ENTER COMMAND..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    
    messages = [{"role": "system", "content": system_prompt}] + [
        {"role": m["role"], "content": m["content"]} for m in st.session_state.messages
    ]
    
    with st.chat_message("assistant"):
        placeholder = st.empty()
        full_response = ""
        
        if provider == "Ollama (local)" and allow_tools:
            try:
                response = ollama.chat(
                    model=model,
                    messages=messages,
                    tools=TOOLS,
                    options={"temperature": temperature}
                )
                
                if response['message'].get('tool_calls'):
                    tool_results = []
                    for tool_call in response['message']['tool_calls']:
                        func_name = tool_call['function']['name']
                        args = tool_call['function']['arguments']
                        if isinstance(args, str):
                            args = json.loads(args)
                        
                        result = TOOL_MAP[func_name](**args)
                        tool_results.append(f"**{func_name}**: {result}")
                    
                    full_response = "Executing...\n\n" + "\n\n".join(tool_results)
                    placeholder.markdown(full_response)
                    
                    # Second call for final response
                    messages.append(response['message'])
                    messages.append({"role": "tool", "content": "\n".join(tool_results)})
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
            # Fallback normal chat
            try:
                response = ollama.chat(model=model, messages=messages, options={"temperature": temperature}, stream=True)
                for chunk in response:
                    if chunk['message']['content']:
                        full_response += chunk['message']['content']
                        placeholder.markdown(full_response + "▌")
                placeholder.markdown(full_response)
            except Exception as e:
                full_response = f"Error: {e}"
                placeholder.error(full_response)
    
    st.session_state.messages.append({"role": "assistant", "content": full_response})

st.sidebar.markdown("---")
st.sidebar.caption(f"Workspace: {BONNIE_HOME}")
