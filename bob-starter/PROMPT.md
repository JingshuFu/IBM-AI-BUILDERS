# Build an operations workspace for a startup founder and their first hires

Bob, act as the primary development tool in this IBM-AI-BUILDERS repository. Build, start, and verify a local prototype. Use English throughout, including your replies, interface, runtime model instructions and outputs, sample records, setup instructions and test reports. Read [the company dashboard](../README.md#the-company-dashboard) and [the acceptance walkthrough](WALKTHROUGH.md).

The product helps founders organize company data from day one, define how work moves between people, and see what needs their attention as they hire. Demonstrate it through a Toronto residential repair startup. Alex founded Maple Leaf Appliance Repair and recently took on Jamie as an apprentice. Provide two independently usable entry points: **Company dashboard** for internal operations and **Repair Intake Agent** for reviewing a request. Both read and write the company's records. Show a founder making a management decision, a separate agent session and the resulting handoff to the team.

## Demo 1. Alex manages the company

Open the owner dashboard across all households. Show **Today's visits**, **Unassigned work orders**, **Completed today**, team follow-ups and the technician calendar. Allow Alex to pin or unpin the calendar and save the choice. From the dashboard, open customer and property records, company workflows and approved knowledge. On the Cedar Duplex profile, show the two washers, their locations, verified model details, prior work and materials used. Keep the source of each confirmed fact available and show an unknown model as unknown.

Make the dashboard usable on its own from the first launch, including when no model provider is configured. Alex can open team follow-ups, filter by owner, and open the existing task linked to `WO-003`. In **Company workflows**, let Alex edit **Repair visit** (`VISIT-v1`), enable a step that requests an outstanding model-label photo on order confirmation, and select its owner from the team. For the demo Alex selects Jamie (`TECH-02`). Save this edit as `VISIT-v2` and show the rule and its owner when the founder reopens it. The four existing orders keep `VISIT-v1`.

## Demo 2. Run the Repair Intake Agent

Give the agent its own review screen for the pending message, also reachable via **Review with Repair Intake Agent** from the dashboard. It must work from the initial data before the founder has configured a photo rule. Show a complete run using one customer message. Keep the original message, the linked records used and the editable draft visible.

1. **Read and retrieve.** Start from the incoming SMS or a pasted call note. Retrieve the property's appliance records, relevant service notes and approved intake guidance. Have the runtime model extract the reported symptom, cite the supporting text and identify missing information.
2. **Clarify and revise.** The homeowner says the washer will not drain. Two washers are registered at Cedar Duplex. Let Alex see the suggested question, enter the homeowner's reply and watch the draft update to the upstairs washer. Keep the 3 p.m. access time and the outstanding label photo. The verified model from the basement visit belongs to that washer. A diagnosis or a required part needs a technician's finding.
3. **Confirm and hand off.** Let Alex correct and confirm the draft. Save the order's customer, site, appliance, reported symptom, access time, source, workflow version, AI suggestion and review decision. Show the resulting order ID in the unassigned queue. Use the active repair workflow version when the coordinator confirms. With `VISIT-v1`, keep the outstanding photo on the order and leave the team's follow-ups unchanged. With the photo step enabled in `VISIT-v2`, create a task only if the photo is outstanding. Link it to the order and saved step and use the configured owner. A draft leaves both lists unchanged. Save the confirmed order and any resulting task together so retrying confirmation returns the same records.

## Follow the handoff back to the team

Owning a photo follow-up gives the named employee responsibility for that task. The service visit remains unassigned until Alex books it. Alex compares existing bookings, shifts, estimated travel time, expected visit duration and homeowner availability. Use scheduling rules to check feasibility. Alex chooses and confirms the appointment. Jamie opens the same order on the technician calendar and records time worked, findings, materials actually used and any further action. The dashboard reflects completion. Alex can review a checklist item grounded in the field note and approve it for future work. Preserve earlier visits and appliance records. Inventory, supplier offers, revenue and actual distance driven are possible later modules once their supporting records are available.

## Implementation and verification

Use Python, Streamlit, SQLite and Pydantic. Seed [company.json](company.json) once and load the pending message from [inbox.json](inbox.json). Use the supplied local demo date and time zone. Count distinct saved order IDs and let each total open the matching orders. Use stable IDs across roles and keep updates across refreshes and restarts.

Reuse a configured model provider or provide an environment-variable configuration example. Validate model output with Pydantic. When credentials are missing or the call fails, show **Manual entry** so the coordinator can continue. Label output as AI-generated only after a successful call. Load sample business inputs from the two JSON files. Keep example replies and expected results in the walkthrough for the tester to enter and check.

Deliver runnable code, dependencies, startup commands and walkthrough results. Verify the following three paths.

- **Founder only.** Filter the seeded follow-up by Alex, save the new rule for Jamie, restart, and show the saved configuration. The original task and dashboard counts remain the same.
- **Agent only.** Use a fresh demo database with `VISIT-v1`. Start with the pending message, review the evidence, enter the clarification and confirm. Expect one new unassigned order with its photo outstanding and zero new photo follow-ups.
- **Combined demo.** Start with a separate fresh database, save Alex's rule, then confirm the same request. Expect one unassigned order and one photo follow-up for Jamie. Verify both are preserved on repeat confirmation and restart. Assign the visit, record the field report, and check that the order counts update while the photo follow-up remains open.

Report the steps actually tested, whether a live model call succeeded, and one feature or test Bob helped produce.
