# Prototype verification and recording continuity

The local Python and SQLite prototype was tested in Chrome on December 11, 2026. Maple Leaf Appliance Repair’s synthetic workspace uses December 10, 2026 as its operating date. Independent SQLite files were used for the rehearsal, blank-company test and pre-confirmation retakes. The team’s working database was left untouched.

## Results

| Test | Observed result |
| --- | --- |
| Automated suite | 148 passed, 1 skipped. All 3 reported subtests passed. The skipped legacy test looks for a site with exactly one washer. The seed fixture has no such site. |
| Fresh company and dashboard | A separate repair founder saved Phone and Email together, approved the suggested workflow, and opened a zero-order dashboard. The sample company’s repair request stayed in the sample workspace. Removing the daily figures from the dashboard persisted after reopening Customize dashboard. Restoring the pin restored the widget. |
| Intake and human review | For the original SMS, the appliance remained unselected. The draft cited NOTE-01, NOTE-02 and KB-01. After the resident’s reply, the reviewed fields showed the upstairs washer (AP-402) and 15:00 access. A model-label photo was still needed. |
| Workflow and dispatch | The owner assigned the photo rule to Jamie Lee. Saving created VISIT-v2. Confirming the reviewed request created one work order and one linked photo task. Opening the unassigned KPI led to that same work order. Booking Jamie from 15:30 to 16:30 removed it from the queue. |
| Field report and knowledge | A 45-minute field report was saved on the original work order, and the dispatched visit became complete. A reminder drawn from this new note was proposed, then approved by Alex Morgan. The saved knowledge entry retained its note ID and approver. |
| Regional equipment lookup | Cedar Court → Washer → Cedar Duplex · Washer · Upstairs returned four physical units, three with verified models, one unresolved. The selected upstairs unit remained unresolved. Its next action requested a readable photo of its own label. The basement model DEMO-B400 stayed attached to the basement unit. |
| Data import and daily figures | In the new company, a mapped CSV created one customer and one appliance. Confirming the same source twice left one import and no duplicates. On the sample operating date, saved receipts totalled CAD 240 and odometer differences totalled 18 km. |
| Browser execution | No runtime exceptions were observed in the core Chrome walkthrough. All stills and clips show the actual local application. |

The recorded intake used **Template extraction** and the regional query used **Local evidence lookup**. Provider URLs and names were disabled for this run. It verifies local retrieval, source handling, and the reviewed operating workflow. Live provider inference was not exercised in this recording. The team’s account of using IBM Bob to develop the original MVP is documented in the project-page copy.

## Replay the filmed work order

From the repository root, install the dependencies using Python 3.10 or later. Run the tests and start a fresh rehearsal. Keep the service running during the demo.

```sh
python -m pip install -r requirements.txt pytest
python -m pytest -q -rs -p no:cacheprovider bob-starter
rehearsal_dir="$(mktemp -d)"
env INTAKE_MODEL_URL= INTAKE_MODEL_NAME= REGIONAL_MODEL_URL= REGIONAL_MODEL_NAME= SETUP_MODEL_URL= SETUP_MODEL_NAME= python app/desk.py --port 8514 --db "$rehearsal_dir/demo.sqlite"
```

Open [the rehearsal dashboard](http://127.0.0.1:8514/w/COMP-01/). The IDs below identify the captured run. Each new confirmation generates its own work-order and follow-up IDs. For another full take, quit the rehearsal server, allocate a new temporary directory and launch with the new database.

| Sequence | Browser actions | Readout in the capture |
| --- | --- | --- |
| 1 | Open the sample Overview. Expand **Workspace tools**, open **Company workflows**, choose Jamie Lee as **Photo follow-up owner**, then **Save rule**. | Baseline 3 visits / 1 unassigned / 1 completed. VISIT-v2 is active. |
| 2 | Return to **Overview**, choose **Open request**, then **Open intake draft**. Read the original and its sources. Click **Use sample call reply**. | MSG-101, Washer · Upstairs, 15:00, model photo pending. |
| 3 | Click **Confirm work order** and return to **Overview**. | WO-FF9BAB. The dashboard shows 4 / 2 / 1. |
| 4 | Open the work order from the unassigned KPI. Click **Linked follow-ups**. | Open photo task FU-F4DC59 belongs to Jamie Lee. |
| 5 | Return to the work order. Choose Jamie Lee, 15:30–16:30, and **Save appointment**. Open the matching row on **Overview**. | 4 / 1 / 1. Calendar row and selected order agree. |
| 6 | In **Field report**, enter findings, 45 minutes and an outcome, then click **Complete visit**. | 4 / 1 / 2. The order retains NOTE-0CE2505B6158. No new receipt was recorded. |
| 7 | Open **Equipment lookup**. Choose the synthetic regional archive, Cedar Court, Washer, and Cedar Duplex · Washer · Upstairs. Click **Run lookup**. | 4 / 3 verified / 1 unresolved. Selected unit has no verified model. |

## Editor’s source clips

These seven source MP4 files are silent H.264 browser captures at 1920 × 1080, 15 fps. The pointer follows the browser input. Reading pauses and the last frames are intentional. The intake, confirmation and booking inserts use a second clean rehearsal of MSG-101, which generated WO-AF5DDF and reproduced the same counts and booking. The wide confirmed dashboard, follow-up screenshots and completed field report feature the first recorded work order, WO-FF9BAB. The two short inserts frame the real controls and counts.

| File | Duration | In-clip edit points |
| --- | --- | --- |
| [Founder guide](media/founder-guide.mp4) | 15.20 s | 0.00 profile and approved plan → 9.13 saved channels → 12.93 owner dashboard with baseline totals. |
| [Customize dashboard](media/customize-dashboard.mp4) | 6.53 s | 1.20 open **Customize dashboard** → 3.53 select **Knowledge base** → 4.73 click **Save dashboard**. The isolated run retained the original KPIs. |
| [Repair intake](media/intake-walkthrough.mp4) | 40.27 s | 0.00 dashboard → 4.80 incoming request → 9.47 source records → 15.07 ambiguity → 22.27 resident reply → 28.13 reviewed unit and 15:00 access → 36.07–40.27 pause over Confirm work order. Cut to the confirmation insert for the click and saved result. |
| [Regional equipment lookup](media/equipment-lookup.mp4) | 12.93 s | 0.00 choose target unit → 6.13 selected unit, sample counts and verification question. |
| [Completed field report](media/field-outcome.mp4) | 12.00 s | 0.00 completed work order → 5.33 saved 45-minute field report and note ID → 9.33 overview at 4 / 1 / 2. |
| [Confirm work order](media/confirm-proof.mp4) | 6.40 s | 0.00 reviewed fields → 2.27 click **Confirm work order** → 2.47 dashboard totals at 4 / 2 / 1. |
| [Save appointment](media/book-appointment.mp4) | 7.00 s | 0.00 date and 15:30–16:30 slot → 4.53 click **Save appointment** → 4.73 dashboard totals at 4 / 1 / 1. |
