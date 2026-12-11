# From solo founder to first hire

Maple Leaf Appliance Repair is a fictional Toronto startup. Alex Morgan used to handle every booking and visit. Now that apprentice Jamie Lee has joined, the team needs shared records, visible responsibilities and a way to hand work over. Rehearse on December 10, 2026, the date in the fixtures. The [three-minute storyboard](../README.md#three-minute-demo-and-submission) gives the founder's workflow and the individual AI agent 75 seconds each, with 30 seconds for the handoff.

## How to enter the workspace

**Start a business workspace** opens the founder guide with zero customers and orders. Try it as a solo appliance repairer who takes calls, keeps notes on paper and handles every visit. Open the suggested first-customer form, enter a household and appliance, save, then resume the guide. Verify that the saved record is available from the dashboard and the guide leads to the next unfinished step.

For the three-minute demo, choose **Open sample company** and open Alex’s **Founder setup**. This company already has customers and an apprentice. Its saved repair history makes it possible to show the same data flowing from management through intake to the job site. The agent can also open directly from navigation.

## Sample company dashboard

```text
Maple Leaf Appliance Repair                         Dec 10 · Owner view

Company dashboard    Founder setup    Customize dashboard    Repair Intake Agent
Customers & properties    Company workflows    Knowledge base

Today's visits  3       Unassigned work orders  1       Completed today  1

Technician calendar
08:00  Alex Morgan   Willow House     Completed
13:00  Jamie Lee     Ash Townhouse    Scheduled

Team follow-ups
Alex Morgan   Confirm access at Birch Bungalow      Open · WO-003
Jamie Lee     No open follow-ups

Incoming requests
Cedar Duplex     Review with Repair Intake Agent
```

Each metric opens its matching work orders, counted by distinct order ID. Today's visits uses the service date, Completed today uses the local completion date, and Unassigned work orders lists confirmed jobs awaiting dispatch. Follow-ups have their own owners and do not increase any of these counts.

## Demo 1 · The founder manages the company

| First 75 seconds as Alex | Expected result |
| --- | --- |
| 0:00–0:25 · Open **Founder setup**. Review the service, team size, intake channels and handoff in Alex’s sample answers. Approve the proposed steps and open the starting workflow. | The guide tells Alex what to record on the first call and how to divide booking, visits and callbacks with Jamie. Each step links to an action. Alex can edit the plan and resume it. Identify whether the plan came from a live model or the guided template. |
| 0:25–0:50 · Open **Customize dashboard**. Add **Property lookup**, move **Team follow-ups** to the top, remove the calendar and save. | The home screen follows Alex’s choices, with the three metrics still at **3 / 1 / 1**. Property lookup opens Cedar Duplex, showing the two washers and the earlier basement visit. The calendar is still available from navigation. |
| 0:50–1:15 · Open Alex’s existing Birch Bungalow callback. In **Company workflows → Repair visit**, set Jamie as the owner for missing model-label photo requests on order confirmation. Save and reopen. | The existing callback links to WO-003 and NOTE-03. The updated workflow (VISIT-v2) records the trigger and Jamie’s responsibility. The original work orders retain VISIT-v1. No new task is due until an order meets the condition. |

During rehearsal, also remove the agent shortcut, refresh, open the agent directly and restore the shortcut in a different position. Restart and verify the layout and setup progress. Check that hiding a metric leaves its orders accessible. If the technician calendar is unpinned, use navigation for dispatch later in the demo.

## Demo 2 · Watch one Repair Intake Agent run

| 1:15–2:30 · In the agent review screen | Expected result |
| --- | --- |
| Select **Review with Repair Intake Agent** beside incoming message MSG-101. | The homeowner asks for a visit because a washer will not drain. The agent retrieves the two equipment records, the prior visit and the approved intake reminder. Alex can open the supporting records alongside the draft. |
| Review the draft before replying. | The agent quotes the reported symptom, leaves the unit unresolved and suggests asking which washer needs service and when someone will be home. The basement model and materials stay with the old job. Counts and task lists stay unchanged. |
| Enter the customer's clarification: “It's the upstairs washer. I'm home from 3 p.m. today. I can send a photo of the model label later.” Review and confirm. | The draft identifies AP-402. The order records 15:00 as earliest access, leaves the model unknown and marks the photo as pending. After Alex confirms, a single new order enters the queue at **4 / 2 / 1**. Under VISIT-v2, Jamie also gets one linked photo follow-up. The visit still awaits a technician and an appointment. The demo can stop here with the source, approved fields and order ID visible. |

To rehearse the agent on its own, select **Repair Intake Agent** directly and open MSG-101 in a fresh copy of the supplied demo data, before configuring the rule. The same clarification and approval create one order under VISIT-v1. The pending photo appears on the order and Jamie has no photo follow-up. In either run, a missing model connection should show **Manual entry**. Record any manual run separately from a successful live-agent run.

## Handoff · Return to team operations

| 2:30–3:00 · Dispatch and completion | Expected result |
| --- | --- |
| Open the new order from the queue. Compare Jamie's previous job, travel time and shift, then dispatch. | Jamie's Ash Townhouse visit ends at 14:30. The estimated drive is 20 minutes. A 15:30–16:30 visit fits Jamie's shift and the household's availability. Alex confirms that slot. The dashboard shows **4 / 1 / 1** and Jamie sees the same order on the calendar. |
| Switch to Jamie, record the field report and complete the visit. | For this rehearsal, enter “Checked the upstairs washer. No parts installed. Follow up for a readable model-label photo before selecting parts.” Record 45 minutes worked and completion at 16:15. The dashboard now shows **4 / 1 / 2**. Select the completion total to open the order and field note. Jamie's photo follow-up remains open. |

After recording the demo, restart and confirm MSG-101 again. Verify that five work orders remain. WO-004 retains its original equipment history, and the current order retains its times and findings. In the integrated run, the original Birch callback and Jamie’s single photo request each link to the right order.

## Full workspace checks

Use the three-minute sequence above for the main story. For a longer product review, continue with the checks below. Use [company.json](company.json), [inbox.json](inbox.json) and [operations.json](operations.json) for the same synthetic company. Start the phone run on a fresh copy so you can see the work order appear.

| Try this | What to verify |
| --- | --- |
| **Bring existing records into a new company.** In Founder setup, choose existing records. Import a one-row customer CSV and paste the corresponding service note. Map the address and appliance fields, confirm a suggested match, then reimport the same source. | The approved household and equipment appear once, both references are recoverable, and the export uses the same IDs. The sample company's orders stay in its own workspace. |
| **Capture a call once.** From the Repair Intake Agent select sample call `CALL-101`. Leave the sample transcript off first, then enable it and review the speaker turns. | Before opting in, Alex can enter notes manually. After opting in, the transcript supplies the symptom, upstairs unit, 15:00 access and pending photo. Verify the source, approve the draft and book a feasible slot using the same availability and travel estimate. Then open the related SMS `MSG-101`. Confirming the same request across channels leaves one new order and, with Alex’s rule, one photo follow-up. No microphone or real customer call is needed. |
| **Prepare for a site visit.** Open Cedar Duplex, inspect the property's building year, community, contractor and source, then read the similar repair case. Open Birch Bungalow for comparison. | Cedar has a sample building year of 1998 and an HVAC contractor record. Birch has unverified background fields. The similar case can suggest a check. The upstairs washer’s model remains unknown until someone verifies that unit. |
| **Check stock and draft replenishment.** Open the hose clamps, inspect stock movements and compare supplier offers for the same unit. Select the CAD 3.25 offer and draft a four-unit reorder. | Two clamps are on hand. The draft subtotal is CAD 13.00 before tax. Inspect its supplier and dated offer. Reopen the draft and confirm that two clamps are still on hand. No purchase or goods receipt took place. |
| **Explain a day's figures.** Open the charts for payments received and actual distance. Select December 10, inspect the underlying records, then switch to December 3. | December 10 totals are CAD 240.00 received and 18 km driven. December 3 totals are CAD 95.00 and 12 km. Trace the numbers to dated receipts and trip logs. Booking the 20-minute estimated drive to Cedar changes the schedule only. |
| **Try a connector.** In the agent catalog, open the third-party Sample Offer Reader, inspect its scope, connect it and read its sample result. Disconnect it and open the built-in Repair Intake Agent. Inspect the monthly plan. | The reader can see the sample product labels and offers while connected. Disconnection ends that local access. The built-in agent remains available. The monthly subscription is labeled as an unpriced concept that could include the in-house agents. |
| **Save a lesson for the next job.** From Jamie's work order open the field report, review a proposed reminder, edit it and approve it. Reopen the relevant record during intake. | The saved reminder identifies its approver, source field note and applicable step. The next coordinator can open that evidence. Historical appliance records and outstanding tasks remain intact. |

All expected counts, times and outcomes above describe synthetic inputs. Enter the clarification and field note during the walkthrough. In the rehearsal notes, record which checks passed and whether each suggestion came from a live model, a guided template or a simulated response.
