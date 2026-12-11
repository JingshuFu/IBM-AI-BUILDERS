# Demo Script — 3-Minute Narrated Demo

**Company**: Maple Leaf Appliance Repair (sample company, synthetic data)
**Date in fixtures**: December 10, 2026
**Total runtime**: 3 minutes

---

## 0:00–0:25 · Founder setup

**Screen**: Founder setup page, opened via "Open sample company"

**Say**:
"Before Alex takes the first repair call, what should the company be ready to record? We'll set up Alex's workspace, then follow a request that the first employee can take over.

Here's Alex's founder guide. It describes the service — household appliance repair in Toronto — the team size, and how intake, field work, and callbacks are divided now that apprentice Jamie has joined. Alex reviews the proposed steps, approves the plan, and opens the starting workflow. The guide tells Alex what to record on the first call and which responsibilities to keep or hand over."

---

## 0:25–0:50 · Customize dashboard and regional lookup

**Screen**: Customize dashboard → pin Regional Equipment Model Agent → open agent → select Cedar Court / Washer / Cedar Duplex / upstairs washer (AP-402)

**Say**:
"Alex pins the Regional Equipment Model Agent and saves the dashboard layout. Opening it and selecting Cedar Court with Washer as the type shows four recorded washers across three properties — three verified models and one unknown. Selecting Cedar Duplex and the upstairs washer shows that this unit has no verified model on file. The agent recommends obtaining a label photo. The dashboard counts stay at 3 today, 1 unassigned, 1 completed — the lookup changes nothing."

---

## 0:50–1:15 · Delegate a step in the workflow

**Screen**: Team follow-ups (open Alex's existing Birch Bungalow callback on WO-003) → Company workflows → Repair visit → add photo follow-up rule → save as VISIT-v2 → reopen

**Say**:
"Alex's existing follow-up links to WO-003 and the original service note. In Company workflows, Alex opens Repair visit and adds a rule: when a confirmed order has a pending model-label photo, assign the retrieval task to Jamie. Saving publishes this as VISIT-v2. Reopening the workflow shows the saved rule and Jamie's name. The original work orders WO-001 through WO-004 still reference VISIT-v1 — the change applies only to future orders."

---

## 1:15–1:40 · Agent input and record lookup

**Screen**: Dashboard incoming requests → "Review with Repair Intake Agent" for Cedar Duplex / MSG-101

**Say**:
"Back on the dashboard, Alex selects 'Review with Repair Intake Agent' beside the Cedar Duplex message. The agent displays the homeowner's original SMS alongside the two appliance records for the property, the prior service note from the basement washer visit, and the approved intake reminder. Alex can open any of these source records directly."

---

## 1:40–2:10 · Clarification and draft update

**Screen**: Intake agent — draft shows appliance unresolved, clarification form → enter reply → updated draft shows AP-402, 15:00, model pending

**Say**:
"The draft notes the symptom — washer will not drain — but leaves the appliance unresolved because Cedar Duplex has two washers. The agent suggests asking which one and when someone will be home. Alex relays that question and enters the homeowner's reply: 'It's the upstairs washer. I'm home from 3 p.m. today. I can send a photo of the model label later.'

The draft now identifies the upstairs washer, AP-402. Earliest access is recorded as 15:00. The model is still unknown, so the photo is marked as pending."

*Note: the draft label reads "Template-based draft (Manual entry)" when no model is configured. The label reads "AI-generated draft" only when a model endpoint is configured and returns a successful response. This segment is **optional, only if a model is configured**.*

---

## 2:10–2:30 · Confirm the order

**Screen**: Confirm and hand off form — selectbox showing AP-402 pre-selected → Confirm order → success message with order ID → dashboard metrics update to 4 / 2 / 1

**Say**:
"Alex reviews the editable draft — symptom, appliance, access time — and confirms the order. The order enters the unassigned queue. The dashboard now shows 4 visits today, 2 unassigned, 1 completed. Because Alex saved VISIT-v2 with the photo rule, Jamie also has one new linked task to obtain the model-label photo. The visit itself is still unassigned and awaits a dispatch decision."

---

## 2:30–3:00 · Dispatch and completion

**Screen**: New order in unassigned queue → dispatch → technician calendar showing 15:30–16:30 slot for Jamie → field report entry → completion → dashboard metric 4 / 1 / 2 → open order showing photo follow-up still open

**Say**:
"Alex opens the new order. Jamie's Ash Townhouse visit ends at 14:30 and the estimated drive to Cedar Duplex is 20 minutes. Alex selects the 15:30–16:30 slot, which fits Jamie's shift and the household's 15:00 availability, and confirms the dispatch. The dashboard changes to 4 today, 1 unassigned, 1 completed.

Switching to Jamie's view: the order shows the upstairs washer, the reported symptom, and the outstanding photo task. Jamie records the field report — 45 minutes worked, no parts installed, completion at 16:15. The dashboard now shows 4 / 1 / 2. Selecting the completion count opens the same order and field note. Jamie's photo follow-up remains open."

---

## Notes for the narrator

- All counts, times, and outcomes above use the synthetic fixtures supplied with the sample company.
- No live customer data, real phone connection, or real supplier integration is used.
- Dispatch booking and calendar figures are from the sample data; actual scheduling integrations are not implemented.
- The "AI-generated draft" label and the `⚡` indicator appear **only when a model endpoint is configured and returns a successful response**. All other segments run without a model connection.
