"""Maple Leaf Appliance Repair — Operations Workspace.

Run with:  streamlit run app/main.py
"""

import sys
import uuid
from pathlib import Path

import streamlit as st

# Allow imports from app/ directory
sys.path.insert(0, str(Path(__file__).parent))

import db
import dashboard
import founder_setup
import workflows
import follow_ups
import intake_agent
import regional_agent
import properties
import calendar_view
from supplementary import (
    render_stock,
    render_daily_figures,
    render_agent_catalog,
    render_knowledge_base,
    render_csv_import,
)

st.set_page_config(
    page_title="Maple Leaf Appliance Repair",
    page_icon="🍁",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_PATH = Path(__file__).parent.parent / "workspace.db"

# ─── Session state bootstrap ──────────────────────────────────────────────────

if "workspace_id" not in st.session_state:
    st.session_state["workspace_id"] = None
if "page" not in st.session_state:
    st.session_state["page"] = "home"
if "intake_message_id" not in st.session_state:
    st.session_state["intake_message_id"] = None


def navigate_to(page_name: str):
    st.session_state["page"] = page_name


# ─── DB connection (cached per session) ───────────────────────────────────────

@st.cache_resource
def get_db(path: str):
    return db.get_or_init(Path(path))


conn = get_db(str(DB_PATH))


# ─── Home / workspace selection ───────────────────────────────────────────────

def render_home():
    st.title("🍁 Maple Leaf Appliance Repair")
    st.write("### Welcome to the operations workspace")
    st.write(
        "This workspace helps a service founder set up operations, manage the team "
        "and run AI agents before and after the first customer arrives."
    )

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Start a business workspace")
        st.write("Begin with zero customers and orders. Walk through the founder guide.")
        if st.button("▶ Start a business workspace", use_container_width=True):
            new_id = f"WS-{uuid.uuid4().hex[:8].upper()}"
            conn.execute(
                "INSERT INTO workspaces(id,name,timezone,is_sample) VALUES(?,?,?,0)",
                (new_id, "My Service Company", "America/Toronto")
            )
            conn.commit()
            st.session_state["workspace_id"] = new_id
            st.session_state["page"] = "Founder setup"
            st.rerun()

    with col2:
        st.subheader("Open sample company")
        st.write(
            "Open **Maple Leaf Appliance Repair** with existing customers, "
            "orders and Alex's setup already in progress."
        )
        if st.button("▶ Open sample company", use_container_width=True, type="primary"):
            st.session_state["workspace_id"] = "COMP-01"
            st.session_state["page"] = "Company dashboard"
            st.rerun()


# ─── Sidebar navigation ───────────────────────────────────────────────────────

PAGES = [
    "Company dashboard",
    "Founder setup",
    "Customize dashboard",
    "─── Agents ───",
    "Repair Intake Agent",
    "Regional Equipment Model Agent",
    "─── Management ───",
    "Customers & properties",
    "Company workflows",
    "Team follow-ups",
    "Technician calendar",
    "─── Operations ───",
    "Stock & supplier offers",
    "Daily operating figures",
    "Agent catalog",
    "Knowledge base",
    "Import records",
]

DIVIDERS = {"─── Agents ───", "─── Management ───", "─── Operations ───"}


def render_sidebar(workspace_id: str | None):
    with st.sidebar:
        st.markdown("### 🍁 Operations Workspace")

        if workspace_id:
            ws = conn.execute("SELECT name FROM workspaces WHERE id=?", (workspace_id,)).fetchone()
            st.caption(f"**{ws['name'] if ws else workspace_id}**")

        # Agent direct access always available
        st.markdown("---")
        if st.button("🏠 Home", use_container_width=True):
            st.session_state["workspace_id"] = None
            st.session_state["page"] = "home"
            st.rerun()

        if not workspace_id:
            return

        current_page = st.session_state.get("page", "Company dashboard")

        for page in PAGES:
            if page in DIVIDERS:
                st.markdown(f"**{page.replace('─── ', '').replace(' ───', '')}**")
                continue
            is_current = current_page == page
            label = f"**→ {page}**" if is_current else page
            if st.button(label, key=f"nav_{page}", use_container_width=True):
                st.session_state["page"] = page
                st.rerun()


# ─── Main render loop ─────────────────────────────────────────────────────────

workspace_id = st.session_state.get("workspace_id")
render_sidebar(workspace_id)

if not workspace_id:
    render_home()
else:
    page = st.session_state.get("page", "Company dashboard")

    if page == "Company dashboard":
        dashboard.render_dashboard(conn, workspace_id, navigate_to)
    elif page == "Founder setup":
        founder_setup.render(conn, workspace_id)
    elif page == "Customize dashboard":
        dashboard.render_customize(conn, workspace_id)
    elif page == "Repair Intake Agent":
        msg_id = st.session_state.get("intake_message_id")
        intake_agent.render(conn, workspace_id, message_id=msg_id)
    elif page == "Regional Equipment Model Agent":
        regional_agent.render(conn, workspace_id)
    elif page == "Customers & properties":
        properties.render(conn, workspace_id)
    elif page == "Company workflows":
        workflows.render(conn, workspace_id)
    elif page == "Team follow-ups":
        follow_ups.render(conn, workspace_id)
    elif page == "Technician calendar":
        calendar_view.render(conn, workspace_id)
    elif page == "Stock & supplier offers":
        render_stock(conn, workspace_id)
    elif page == "Daily operating figures":
        render_daily_figures(conn, workspace_id)
    elif page == "Agent catalog":
        render_agent_catalog(conn, workspace_id)
    elif page == "Knowledge base":
        render_knowledge_base(conn, workspace_id)
    elif page == "Import records":
        render_csv_import(conn, workspace_id)
    else:
        st.info(f"Page not found: {page}")
