# Dashboard sketch and acceptance walkthrough

The demo uses a fictional cleaning company in Toronto on December 10, 2026. Start in the owner's company-wide view, then switch to the intake coordinator to process an incoming request.

## Opening screen

```text
Maple Leaf Cleaning                              Dec 10 · Owner view ▾

Home         Customer profiles        Company workflows       Knowledge base

Today's visits  3        Unassigned work orders  1        Completed today  1

Crew schedule
08:00  Blue Crew    North Shore Office           Completed
15:00  Green Crew   North Shore Training Room    Scheduled

Needs attention
Riverside Clinic      Review incoming message
Maple Bridge Store    Assign a crew
```

**Today's visits** counts confirmed orders with today's service date. **Unassigned work orders** lists confirmed orders awaiting a crew. **Completed today** counts orders by their local completion date. Each total counts distinct order IDs. Unreviewed messages appear under **Needs attention**. Open a customer profile to see its sites and agreements, a workflow to see its steps and roles, or a knowledge entry to see its approved guidance and source.

## Walk through a booking

| Action | Expected result |
| --- | --- |
| Start with an empty database and open the dashboard. | There are four existing work orders. Three have today's service date, one awaits assignment, and one was completed today. One customer message is waiting for review. |
| Open the message from Riverside Clinic. | The site agreement gives the usual access time as 6 p.m. The message says the meeting room becomes available at 7 p.m. Access to the lobby and hallway still needs confirmation for this visit. |
| Generate and review a draft. | Check that the model cites the relevant sentence and asks whether work can start elsewhere at the usual time. Equivalent wording is fine. Dashboard counts stay the same while the draft is open. If the model is unavailable, test **Manual entry** and record the live-model check as pending. |
| Enter the customer's clarification. | Type “Please have the whole crew start at 7 p.m. this time. Next week, 6 p.m. as usual.” As the coordinator, set the confirmed time for this visit to 19:00 and save the order. |
| Return to the dashboard and switch roles. | There are now five work orders. **Today's visits** rises from 3 to 4, **Unassigned work orders** rises from 1 to 2, and **Completed today** stays at 1. Both roles see the same new order ID. The crew can be assigned later. |
| Open the new order and the site profile, refresh, and restart. | The order retains the 19:00 confirmation, the source message, the reply, and the workflow version. The site's usual access time remains 18:00. Confirming the same message again returns the existing order and leaves the counts unchanged. |

These are expected results. Record observations and screenshots after running the prototype.
