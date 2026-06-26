"""
Streamlit UI for the LangGraph coding agent — redesigned for clarity.
Run with: streamlit run streamlit_app.py
"""

import os
import time

import streamlit as st
from dotenv import load_dotenv

from src.graph import build_graph
from src.tools import workspace_snapshot

load_dotenv()

st.set_page_config(page_title="AI Coding Agent", page_icon="🤖", layout="wide")

# ---------------------------------------------------------------------------
# Custom CSS
# ---------------------------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* Page background */
.stApp {
    background-color: #0f1117;
}

/* ── Hero header ── */
.hero {
    background: linear-gradient(135deg, #1a1f2e 0%, #141824 100%);
    border: 1px solid #2a3044;
    border-radius: 16px;
    padding: 40px 48px;
    margin-bottom: 32px;
}
.hero h1 {
    font-size: 2.4rem;
    font-weight: 700;
    color: #ffffff;
    margin: 0 0 8px 0;
    letter-spacing: -0.5px;
}
.hero p {
    font-size: 1.05rem;
    color: #8b94a8;
    margin: 0;
    line-height: 1.6;
}
.hero-badge {
    display: inline-block;
    background: #1e3a5f;
    color: #60a5fa;
    font-size: 0.75rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 4px 12px;
    border-radius: 20px;
    margin-bottom: 16px;
}

/* ── Section cards ── */
.section-card {
    background: #161b27;
    border: 1px solid #232940;
    border-radius: 12px;
    padding: 24px 28px;
    margin-bottom: 20px;
}
.section-label {
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #60a5fa;
    margin-bottom: 6px;
}
.section-title {
    font-size: 1.05rem;
    font-weight: 600;
    color: #e2e8f0;
    margin-bottom: 4px;
}
.section-desc {
    font-size: 0.875rem;
    color: #6b7280;
    line-height: 1.5;
    margin-bottom: 16px;
}

/* ── Pipeline steps ── */
.pipeline {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    margin: 16px 0 0 0;
}
.step {
    background: #1e2538;
    border: 1px solid #2d3654;
    border-radius: 8px;
    padding: 8px 14px;
    font-size: 0.8rem;
    color: #94a3b8;
    display: flex;
    align-items: center;
    gap: 6px;
}
.step-arrow {
    color: #374151;
    font-size: 0.9rem;
    align-self: center;
}

/* ── Settings sidebar ── */
.setting-block {
    background: #161b27;
    border: 1px solid #232940;
    border-radius: 10px;
    padding: 16px 18px;
    margin-bottom: 14px;
}
.setting-name {
    font-size: 0.8rem;
    font-weight: 600;
    color: #e2e8f0;
    margin-bottom: 2px;
}
.setting-hint {
    font-size: 0.75rem;
    color: #6b7280;
    margin-bottom: 10px;
    line-height: 1.4;
}

/* ── Status badge ── */
.status-ok {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: #052e16;
    border: 1px solid #166534;
    color: #4ade80;
    font-size: 0.8rem;
    font-weight: 500;
    padding: 5px 12px;
    border-radius: 20px;
}
.status-warn {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: #431407;
    border: 1px solid #9a3412;
    color: #fb923c;
    font-size: 0.8rem;
    font-weight: 500;
    padding: 5px 12px;
    border-radius: 20px;
}

/* ── Divider ── */
.my-divider {
    border: none;
    border-top: 1px solid #1f2535;
    margin: 28px 0;
}
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Node labels
# ---------------------------------------------------------------------------
NODE_LABELS = {
    "planner":       "🧠 Step 1 — Planning the approach",
    "test_writer":   "🧪 Step 2 — Writing tests",
    "coder":         "💻 Step 3 — Writing the code",
    "sandbox_runner":"▶️  Step 4 — Running the tests",
    "diagnoser":     "🔍 Step 5 — Diagnosing failures",
    "finalizer":     "🏁 Step 6 — Wrapping up",
}

def render_node_update(node_name, update, status_box):
    if node_name == "planner":
        status_box.markdown("**Plan:**")
        status_box.markdown(update["plan"])
    elif node_name == "test_writer":
        status_box.markdown(update["test_writer_summary"])
    elif node_name == "coder":
        status_box.markdown(update["coder_summary"])
    elif node_name == "sandbox_runner":
        if update["test_passed"]:
            status_box.success(f"✅ All tests passed on attempt {update['iteration']}.")
        else:
            status_box.error(f"❌ Tests failed on attempt {update['iteration']}.")
        with status_box.expander("See raw test output"):
            st.code(update["test_output"] or "(no output)", language="text")
    elif node_name == "diagnoser":
        status_box.markdown("**Root cause:**")
        status_box.markdown(update["error_summary"])
    elif node_name == "finalizer":
        status_box.markdown(update["final_message"])

def check_api_keys():
    missing = []
    if not os.getenv("GROQ_API_KEY"):
        missing.append("GROQ_API_KEY")
    return missing

def render_workspace_files(workspace_dir):
    files = []
    for root, dirs, filenames in os.walk(workspace_dir):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", ".venv")]
        for f in sorted(filenames):
            if f.endswith(".py"):
                files.append(os.path.relpath(os.path.join(root, f), workspace_dir))
    if not files:
        st.info("No files were generated.")
        return
    tabs = st.tabs(files)
    for tab, rel_path in zip(tabs, files):
        with tab:
            with open(os.path.join(workspace_dir, rel_path)) as f:
                st.code(f.read(), language="python")

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## ⚙️ Settings")
    st.markdown("<hr style='border-color:#232940; margin: 8px 0 20px 0'>", unsafe_allow_html=True)

    # API Status
    missing_keys = check_api_keys()
    if missing_keys:
        st.markdown(f'<div class="status-warn">⚠️ Missing: {", ".join(missing_keys)}</div>', unsafe_allow_html=True)
        st.markdown("<div style='font-size:0.75rem;color:#9ca3af;margin-top:8px;margin-bottom:16px'>Add the missing key to your <code>.env</code> file and restart the app.</div>", unsafe_allow_html=True)
    else:
        st.markdown('<div class="status-ok">● Groq API connected</div>', unsafe_allow_html=True)
        st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

    # Setting 1
    st.markdown("""
    <div class="setting-block">
        <div class="setting-name">🔁 Max fix attempts</div>
        <div class="setting-hint">How many times the agent retries if tests fail before giving up.</div>
    </div>
    """, unsafe_allow_html=True)
    max_iterations = st.slider("", min_value=1, max_value=10,
                                value=int(os.getenv("MAX_ITERATIONS", "5")),
                                label_visibility="collapsed")

    st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)

    # Setting 2
    st.markdown("""
    <div class="setting-block">
        <div class="setting-name">📁 Save folder name</div>
        <div class="setting-hint">Generated files are saved under <code>runs/</code>. Leave blank to auto-name by date & time.</div>
    </div>
    """, unsafe_allow_html=True)
    workspace_name = st.text_input("", placeholder="e.g. my-palindrome-project",
                                    label_visibility="collapsed")

    st.markdown("<hr style='border-color:#232940; margin: 20px 0'>", unsafe_allow_html=True)

    # Docker info
    st.markdown("""
    <div style="background:#0d1f0d; border:1px solid #1a3a1a; border-radius:10px; padding:14px 16px;">
        <div style="font-size:0.8rem; font-weight:600; color:#4ade80; margin-bottom:6px;">🐳 Test Sandbox</div>
        <div style="font-size:0.75rem; color:#6b7280; line-height:1.5;">
            Tests run inside an isolated <strong style="color:#9ca3af">Docker container</strong> when Docker is available — keeping your machine safe from untrusted code.<br><br>
            Without Docker, tests run directly on this machine. You'll see a warning in the test output if that happens.
        </div>
    </div>
    """, unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Main panel — Hero
# ---------------------------------------------------------------------------
st.markdown("""
<div class="hero">
    <div class="hero-badge">Powered by Groq · LangGraph</div>
    <h1>🤖 AI Coding Agent</h1>
    <p>Describe what you want built in plain English. The agent plans, writes tests,
    writes code, runs it, and fixes problems automatically — no manual steps needed.</p>
    <div class="pipeline">
        <div class="step">🧠 Plan</div>
        <div class="step-arrow">→</div>
        <div class="step">🧪 Write tests</div>
        <div class="step-arrow">→</div>
        <div class="step">💻 Write code</div>
        <div class="step-arrow">→</div>
        <div class="step">▶️ Run tests</div>
        <div class="step-arrow">→</div>
        <div class="step">🔍 Fix if needed</div>
        <div class="step-arrow">→</div>
        <div class="step">✅ Done</div>
    </div>
</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Task input
# ---------------------------------------------------------------------------
st.markdown("""
<div class="section-card">
    <div class="section-label">Your Request</div>
    <div class="section-title">What do you want built?</div>
    <div class="section-desc">Be as specific or as vague as you like. The agent will figure out the details, write the code, and test it for you.</div>
</div>
""", unsafe_allow_html=True)

task = st.text_area(
    "",
    height=120,
    placeholder="Example: Write a function that checks if a string is a palindrome, ignoring case, spaces, and punctuation.",
    label_visibility="collapsed"
)

col1, col2 = st.columns([1, 4])
with col1:
    run_clicked = st.button("🚀 Build it", type="primary",
                             disabled=not task.strip(), use_container_width=True)
with col2:
    if not task.strip():
        st.markdown("<div style='padding-top:10px; font-size:0.8rem; color:#4b5563'>← Type a description above to get started</div>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Run the agent
# ---------------------------------------------------------------------------
if run_clicked:
    if workspace_name.strip():
        workspace_dir = os.path.join("runs", workspace_name.strip())
    else:
        workspace_dir = os.path.join("runs", time.strftime("%Y%m%d-%H%M%S"))
    os.makedirs(workspace_dir, exist_ok=True)
    workspace_dir = os.path.abspath(workspace_dir)

    app = build_graph()
    initial_state = {
        "task": task,
        "workspace_dir": workspace_dir,
        "max_iterations": max_iterations,
        "plan": "",
        "test_writer_summary": "",
        "coder_summary": "",
        "error_summary": None,
        "test_output": "",
        "test_passed": False,
        "iteration": 0,
        "history": [],
        "done": False,
        "final_message": "",
    }

    st.markdown("<hr class='my-divider'>", unsafe_allow_html=True)
    st.markdown("""
    <div style="font-size:0.7rem; font-weight:700; letter-spacing:0.12em; text-transform:uppercase; color:#60a5fa; margin-bottom:16px;">
        ▶ Agent Progress
    </div>
    """, unsafe_allow_html=True)

    final_update = None

    try:
        for event in app.stream(initial_state, stream_mode="updates", config={"recursion_limit": 100}):
            for node_name, update in event.items():
                label = NODE_LABELS.get(node_name, node_name)
                with st.status(label, expanded=True) as status_box:
                    render_node_update(node_name, update, status_box)
                    if node_name == "sandbox_runner":
                        status_box.update(state="complete" if update["test_passed"] else "error")
                    elif node_name == "finalizer":
                        status_box.update(state="complete")
                        final_update = update
                    else:
                        status_box.update(state="complete")

    except Exception as e:
        st.error(f"Something went wrong while running the agent: {e}")
        st.stop()

    st.markdown("<hr class='my-divider'>", unsafe_allow_html=True)

    if final_update and final_update.get("test_passed"):
        st.success("✅ Done — the code works and all tests passed.")
    elif final_update:
        st.warning("⚠️ Reached the max fix attempts without passing tests. See the generated files below for the agent's best attempt.")

    st.markdown("""
    <div style="font-size:0.7rem; font-weight:700; letter-spacing:0.12em; text-transform:uppercase; color:#60a5fa; margin: 20px 0 12px 0;">
        📁 Generated Files
    </div>
    """, unsafe_allow_html=True)
    render_workspace_files(workspace_dir)
    st.caption(f"Saved at: `{workspace_dir}`")