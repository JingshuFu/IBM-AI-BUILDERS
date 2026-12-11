# From solo founder to first hire

Maple Leaf Appliance Repair is a fictional Toronto startup. Alex Morgan used to handle every booking and visit. Now that apprentice Jamie Lee has joined, the team needs shared records, visible responsibilities and a way to hand work over. Rehearse on December 10, 2026, the date in the fixtures. The [three-minute storyboard](../README.md#three-minute-demo-and-submission) gives the founder's workflow and the individual AI agent 75 seconds each, with 30 seconds for the handoff.

## Opening screen

```text
Maple Leaf Appliance Repair                         Dec 10 · Owner view

Company dashboard    Repair Intake Agent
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

Each card opens its matching work orders, counted by distinct order ID. Today's visits uses the service date, Completed today uses the local completion date, and Unassigned work orders lists confirmed jobs awaiting dispatch. Follow-ups have their own owners and do not increase any of these counts.

## Demo 1 · The founder manages the company

| Try this as Alex | Expected result |
| --- | --- |
| Start with the supplied data. Pin or unpin the calendar, refresh, then open team follow-ups. | The dashboard shows **3 / 1 / 1** across all customers. The calendar preference persists. Alex can open the outstanding Birch Bungalow callback from the task list and see its work order (WO-003) and source (NOTE-03). |
| Show Jamie the Cedar Duplex property record. Open the previous job and the approved reminder. | Both employees can find two washers. The basement unit (AP-401) has a model verified on WO-004. The upstairs washer (AP-402) has an unknown model. The reminder links to the note explaining why staff ask which floor the washer is on. |
| Open **Company workflows → Repair visit** (VISIT-v1). Set the step: when a newly confirmed order is waiting for a model-label photo, assign the photo request to Jamie. Save and reopen. | The new repair workflow version (VISIT-v2) shows the trigger and Jamie as the owner. Earlier jobs still reference VISIT-v1. Jamie's task list is still empty; the existing callback belongs to Alex. This completes the founder demo before running the agent. |

## Demo 2 · Watch one Repair Intake Agent run

| Try this in the review screen | Expected result |
| --- | --- |
| Select **Review with Repair Intake Agent** beside incoming message MSG-101. | The homeowner asks for a visit because a washer will not drain. The agent retrieves the two equipment records, the prior visit and the approved intake reminder. Alex can open the supporting records alongside the draft. |
| Review the draft before replying. | The agent quotes the reported symptom, leaves the unit unresolved and suggests asking which washer needs service and when someone will be home. The basement model and materials stay with the old job. Counts and task lists stay unchanged. |
| Enter the customer's clarification: “It's the upstairs washer. I'm home from 3 p.m. today. I can send a photo of the model label later.” Review and confirm. | The draft identifies AP-402. The order records 15:00 as earliest access, leaves the model unknown and marks the photo as pending. After Alex confirms, a single new order enters the queue at **4 / 2 / 1**. Under VISIT-v2, Jamie also gets one linked photo follow-up. The visit still awaits a technician and an appointment. The demo can stop here with the source, approved fields and order ID visible. |

To rehearse the agent on its own, select **Repair Intake Agent** directly and open MSG-101 in a fresh copy of the supplied demo data, before configuring the rule. The same clarification and approval create one order under VISIT-v1. The pending photo appears on the order and Jamie has no photo follow-up. In either run, a missing model connection should show **Manual entry**. Record any manual run separately from a successful live-agent run.

## Handoff · Return to team operations

| Try this | Expected result |
| --- | --- |
| Open the new order from the queue. Compare Jamie's previous job, travel time and shift, then dispatch. | Jamie's Ash Townhouse visit ends at 14:30. The estimated drive is 20 minutes. A 15:30–16:30 visit fits Jamie's shift and the household's availability. Alex confirms that slot. The dashboard shows **4 / 1 / 1** and Jamie sees the same order on the calendar. |
| Switch to Jamie, record the field report and complete the visit. | For this rehearsal, enter “Checked the upstairs washer. No parts installed. Follow up for a readable model-label photo before selecting parts.” Record 45 minutes worked and completion at 16:15. The dashboard now shows **4 / 1 / 2**. Select the completion total to open the order and field note. Jamie's photo follow-up remains open. |
| Restart and confirm MSG-101 again. | Five work orders remain, WO-004 keeps its original equipment history, and the current order keeps its times and findings. In the integrated run, the original Birch callback and Jamie's single photo request remain linked to their respective orders. |

All expected counts, times and outcomes above describe synthetic inputs. Enter the clarification and field note during the walkthrough. After running the prototype, record which actions passed and whether a live model produced the draft.
