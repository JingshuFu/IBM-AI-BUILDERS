"""Regional Equipment Model Agent UI wrapper."""

import json
import sys
from pathlib import Path

import streamlit as st

# Allow importing the agent from bob-starter
sys.path.insert(0, str(Path(__file__).parent.parent / "bob-starter"))
from regional_equipment_agent import lookup, run_agent, QUESTIONS  # noqa: E402

FIXTURE = Path(__file__).parent.parent / "bob-starter" / "regional-equipment.json"


def render(conn, workspace_id):
    st.header("Regional Equipment Model Agent")
    st.caption("Read-only lookup · Does not change appliance records, orders or follow-ups.")

    with open(FIXTURE, encoding="utf-8") as f:
        data = json.load(f)

    areas = data["areas"]
    area_options = {a["name"]: a["id"] for a in areas}

    # For empty workspace, still show the UI but note no company records
    if workspace_id != "COMP-01":
        st.info("This workspace has no sample equipment observations. The lookup will return zero results.")

    col1, col2 = st.columns(2)
    with col1:
        area_name = st.selectbox("Service area", list(area_options.keys()))
        area_id = area_options[area_name]
    with col2:
        eq_type = st.selectbox("Appliance type", ["Washer", "Refrigerator", "Dryer", "Dishwasher"])

    # Optional site and unit
    area_sites = [s for s in data["sites"] if s["area_id"] == area_id]
    site_options = {"(all in area)": None} | {f"{s['name']} ({s['address']})": s["id"] for s in area_sites}

    selected_site_label = st.selectbox("Property (optional)", list(site_options.keys()))
    selected_site_id = site_options[selected_site_label]

    selected_unit_id = None
    if selected_site_id:
        site_units = [u for u in data["units"]
                      if u["site_id"] == selected_site_id and u["type"].casefold() == eq_type.casefold()]
        if site_units:
            unit_options = {"(all at property)": None} | {
                f"{u['location']} ({u['id']})": u["id"] for u in site_units
            }
            selected_unit_label = st.selectbox("Unit/floor (optional)", list(unit_options.keys()))
            selected_unit_id = unit_options[selected_unit_label]

    if st.button("🔍 Look up", type="primary"):
        company_id = "COMP-01"  # Always use sample company for this fixture
        result = lookup(data, company_id, area_id, eq_type, selected_site_id, selected_unit_id)
        agent_result = run_agent(result)
        _display_result(agent_result, data)


def _display_result(result, data):
    st.divider()
    mode = result.get("execution_mode", "local_evidence")
    mode_labels = {
        "local_evidence": "🔍 Local evidence lookup",
        "live_model_review": "⚡ Live model review",
        "local_fallback": "⚠️ Local fallback (model unavailable)"
    }
    st.caption(f"**Mode:** {mode_labels.get(mode, mode)}")

    if result.get("provider_notice"):
        st.warning(result["provider_notice"])

    status = result.get("status")

    if status == "area_not_found":
        st.error("Service area not found in company records.")
        return
    if status == "no_company_records":
        st.error("No records for this company.")
        return

    # Area summary
    area = result.get("area", {})
    eq_type = result.get("equipment_type", "")
    unit_count = result.get("unit_count", 0)
    verified = result.get("verified_count", 0)
    unknown = result.get("unknown_count", 0)
    models = result.get("models", [])

    st.subheader(f"Company service history · {area.get('name', '')} · {eq_type}")
    st.caption(f"Sample size: {unit_count} distinct physical unit(s) in company records.")

    if unit_count == 0:
        st.info(f"No {eq_type} observations in {area.get('name')} for this company. "
                "Collect equipment records and label photos to build this dataset.")
        return

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Verified model", verified)
    with col2:
        st.metric("Unknown model", unknown)

    if models:
        st.write("**Verified models:**")
        for m in models:
            st.write(f"- **{m['model']}** · {m['unit_count']} unit(s): {', '.join(m['unit_ids'])}")

    # Area units with evidence
    area_units = result.get("area_units", [])
    if area_units:
        st.write("**All units in area:**")
        obs_map = {}
        for u in area_units:
            for obs in u.get("evidence", []):
                obs_map[obs["id"]] = obs

        highlighted = set(result.get("highlighted_observation_ids", []))
        for unit in area_units:
            model_txt = f"Model: **{unit['model']}**" if unit["model"] else "Model: **unknown**"
            icon = "✅" if unit["status"] == "verified" else "❓"
            with st.expander(f"{icon} `{unit['id']}` · {unit['type']} ({unit['location']}) · {model_txt}"):
                for obs in unit.get("evidence", []):
                    highlight = "⭐ " if obs["id"] in highlighted else ""
                    st.write(f"{highlight}**{obs['observed_on']}** · `{obs['id']}` · {obs['kind']}")
                    st.write(f"  {obs['excerpt']}")
                    st.caption(f"  Source: `{obs['source_id']}`")

    # Target unit result
    target = result.get("target")
    if target:
        st.divider()
        st.subheader("Target unit result")
        t_status = target.get("status")
        t_model = target.get("model")
        t_id = target.get("unit_id")

        if t_status == "ambiguous_unit":
            st.warning("Multiple units match at this property. Narrow by floor or unit.")
            candidates = target.get("candidate_unit_ids", [])
            st.write(f"Candidates: {', '.join(candidates)}")
        elif t_status == "verified":
            st.success(f"**Verified model:** {t_model} (`{t_id}`)")
            for obs in target.get("evidence", []):
                st.write(f"- `{obs['id']}` · {obs['observed_on']} · {obs['excerpt']}")
                st.caption(f"  Source: `{obs['source_id']}`")
        elif t_status == "unknown":
            st.warning(f"**Unknown model** for `{t_id}`. Evidence:")
            for obs in target.get("evidence", []):
                st.write(f"- `{obs['id']}` · {obs['observed_on']} · {obs['excerpt']}")
        elif t_status == "no_target_record":
            st.info("No matching unit record at this property for the selected type.")
        else:
            st.info(f"Status: {t_status}")

    # Next action
    next_action = result.get("next_action")
    if next_action:
        st.info(f"**Suggested next step:** {next_action}")
        action_id = result.get("action_id")
        if action_id:
            st.caption(f"Action ID: `{action_id}`")
