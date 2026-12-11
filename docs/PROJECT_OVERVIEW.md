# Project Overview

## Track

IBM AI Builders Challenge – North America · AI for Business

## Business problem

Small service-company founders spend significant time coordinating handoffs between roles — intake, field service, and follow-up — before those roles are held by different people. When a second person joins, shared records are missing, responsibilities are unclear, and the founder becomes a bottleneck. The project aims to let a founder set up customer records, a versioned workflow, and role assignments before the first customer arrives, so that the same data flows from an incoming message to a confirmed work order to a technician's calendar without manual re-entry.

The concrete scenario is a Toronto appliance repair company (Maple Leaf Appliance Repair). A homeowner SMS reports a washer that will not drain at a property with two washers. The agent must resolve which unit needs service, record earliest access, and create a work order with a linked photo follow-up for the apprentice — all from one message and one clarification.

## AI approach

The application is a local Streamlit app backed by SQLite. It uses a configurable model endpoint (OpenAI-compatible `/v1/chat/completions`) for two optional AI tasks:

- **Repair Intake Agent**: extracts symptom, appliance location, access time, and requested date from a customer message and returns a JSON draft validated by Pydantic. When no credentials are set, the agent falls back to a template-based ("Manual entry") draft without calling any model.
- **Regional Equipment Model Agent**: retrieves area appliance evidence locally and optionally asks a live model to select a verification question and supporting observations.

Both agents declare their execution mode (`ai_generated`, `local_evidence`, or `fallback`) so a reviewer can distinguish a model response from a local result.

## What is implemented and verified

The following are confirmed by automated tests (181 passed, 1 skipped as of December 11, 2026):

- **Founder setup**: blank workspace creates zero orders; saving a customer, appliance, and workflow is idempotent; plan approval and completed-step progress persist; removing an agent shortcut from the dashboard does not remove the page from navigation.
- **Sample company baseline**: opening metrics show 3 today / 1 unassigned / 1 completed. Saving VISIT-v2 with Jamie (TECH-02) as follow-up owner persists correctly; existing orders retain VISIT-v1.
- **Regional Equipment Model Agent**: Cedar Court area returns four distinct washers (three verified, one unknown). AP-401 (basement) has verified model DEMO-B400 citing source NOTE-01. AP-402 (upstairs) returns unknown status and triggers a `request_label` action. Lookup leaves work order and follow-up counts unchanged. Without model credentials, execution mode is `local_evidence`.
- **Repair Intake Agent — template path**: MSG-101 initial draft leaves appliance unresolved (`which_appliance` in `missing_info`, `appliance_id=None`). After clarification "upstairs washer, home from 3 p.m.", the draft resolves to AP-402 with `earliest_access=15:00` and `model_photo_pending=True`. Confirming creates one unassigned order; dashboard changes to 4 / 2 / 1. Repeat confirmation returns the same order ID (idempotent). Under VISIT-v2, exactly one photo follow-up is created for TECH-02; it survives repeat confirmation, dispatch, and visit completion.
- **Full workspace checks**: property context (build year 1998, contractor), inventory (2 hose clamps, CAD 3.25 offer, CAD 13.00 four-unit subtotal), daily figures (Dec 10: CAD 240 / 18 km; Dec 3: CAD 95 / 12 km), and CSV import idempotency all pass.
- **Navigation bugs (Bugs A and B)**: session-state key collision and delayed page navigation are fixed and verified by regression tests and an independent Streamlit AppTest run.

## What is not yet verified

The following are marked "not tested" in TEST_REPORT.md:

- Dashboard customization (add, remove, reorder shortcuts) with persistence after restart — requires a live browser.
- Technician calendar display for December 10.
- Knowledge base approval and retrieval during intake.
- Sample Offer Reader connector: connect and disconnect.
- Monthly subscription plan display.
- Field report entry and visit completion UI.
- **Live model call**: no model credentials were available. The `ai_generated` label path is confirmed by code inspection only. No live model call was tested.

## How IBM Bob was used

The following contributions are documented in TEST_REPORT.md section 5:

1. **Bug A fix** (`app/intake_agent.py`): one-line rename of the session-state key from `intake_` to `intake_state_` prefix to prevent collision with the dashboard button key.
2. **Bug B fix** (`app/dashboard.py`): added `st.rerun()` after seven `navigate_fn()` calls across five helper functions so page navigation takes effect on the first click.
3. **`bob-starter/test_navigation_bugs.py`** (153 lines): six regression tests documenting and verifying both navigation bugs.
4. **`bob-starter/test_paths.py`** (460+ lines): 43 programmatic path-verification tests covering all four demo paths and 14 full workspace checks.
5. **`.env.example`** (42 lines): nine environment variables with endpoint format and authentication comments.
6. **README.md "Run the prototype" section** (40 lines): Python version requirement, install/start/test commands, model configuration instructions, and no-model fallback description.

Two corrections were needed after Bob's initial output: a positional-argument mismatch in `regional_equipment_agent.lookup()` calls, and an incorrect site ID in the Birch Bungalow reference-case test. Both were corrected in the same session by reading the actual function signature and fixture data.

The verified outcome was `python -m pytest bob-starter -q` → **181 passed, 1 skipped** (up from a 132-test baseline, +49 new tests, all green).
