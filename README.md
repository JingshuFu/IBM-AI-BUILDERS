# AI Workspace for Service Startups

**IBM AI Builders Challenge – North America · AI for Business**  
**Project stage** · Interactive preview with synthetic records and simulated agent responses. The Bob development brief specifies the next build, a local Streamlit application backed by SQLite with a configurable model provider. [Preview source](.previews/repair-workspace.html) · [Bob development brief](bob-starter/PROMPT.md)

**We guide service founders through setting up operations before their first customer arrives.** Founders choose what to record, how a job moves between roles and which tools belong on their dashboard. As the company grows, employees and AI agents can use the same customer records and approved company knowledge. The demo follows Alex Morgan, a Toronto appliance repair founder, from setting up alone to handing work to apprentice Jamie Lee.

The demo follows the founder through **Founder setup → Company dashboard → Repair Intake Agent → Team follow-up**. Alex decides how to run the company and what to delegate. The agent then handles a specific request using the records and rules Alex chose. An existing business can open its dashboard or the agent directly.

At setup, the founder imports any existing customer spreadsheets and past service notes. AI proposes customer and job records for review against their sources. The founder also describes how a job moves from intake to delivery, or starts from a template. They can add, remove or reorder steps, choose what to capture and assign each step to a role. Confirmed job details build the company's dataset. Lessons the founder approves go into its knowledge base with the records that explain them.

[Start with the English Bob prompt](bob-starter/PROMPT.md) · [中文项目说明](#中文项目说明) · [System overview](#the-company-dashboard) · [Prototype datasets](#datasets-for-the-first-prototype) · [Three-minute demo](#three-minute-demo-and-submission) · [US and Canadian market data (in Chinese)](MARKET_DATA.md)

## Founder setup before the first customer

| Founder’s step | What the founder takes into the next step |
| --- | --- |
| Describe the business | Alex enters “I repair household appliances in Toronto and handle calls and visits myself.” The guide suggests the jobs the company needs someone to do, including intake, field service and follow-up. Alex can own all three today and hand one over later. |
| Decide what to record | The guide proposes a customer, service address, appliance, work order and source note. It explains why each matters. Two washers at one address need separate equipment records so the next person can tell which model a previous visit verified. Alex can edit the fields and start with empty records or import existing ones. |
| Design the first workflow | Alex reviews a suggested sequence from first call to visit and follow-up. For each step, the founder chooses its owner, required fields and completion condition. Approving it saves a version the team can use. |
| Choose a working dashboard | The guide suggests tools, agents and information based on the founder’s setup. Alex decides what to keep, saves the selection and opens the resulting workspace. A new workspace begins with empty lists and zero orders. Use the separate, labeled sample company to rehearse the later stage with Jamie and historical jobs. |

## How a founder hands work to a team

A solo founder can start with the first customer's message and a simple workflow. As the team grows, the founder assigns work to other people and keeps track of who owns each follow-up. The dashboard shows the current owner, shared records and open tasks across all customers.

| Role | What they see and do |
| --- | --- |
| Intake coordinator | Looks up the customer's history, confirms the new request and passes a work order with the agreed details to the person doing the job. |
| Service worker | Opens the assigned order, checks the details already confirmed at intake and records the outcome or a follow-up on that same order. |
| Owner or manager | Sees the current assignee, status and missing information. Reviews recurring issues across orders and can turn a documented lesson into a step for future jobs. |

The intake coordinator can see the worker's update when the customer next calls. Customer IDs, work-order IDs and source links also give a future ERP or AI integration a way to map those same records.

## The company dashboard

**Opening line for the demo** “Before Alex takes the first repair call, what should the company be ready to record? Let’s set up Alex’s workspace, then follow a request that the first employee can take over.”

In **Customize dashboard**, Alex can add, remove and reorder tools (technician calendar, property lookup), agent shortcuts (Repair Intake Agent) and information (order totals, team follow-ups). Alex can reopen the saved selection and revise it as the team grows. Removing a shortcut keeps the underlying records and direct access to the agent. In the sample company, selecting a total opens its orders. The same workspace supports conversational intake, address lookup and a chart of order activity.

| From the dashboard | How it helps the team |
| --- | --- |
| Repair Intake Agent | Alex opens a request from the dashboard. The agent looks up the property's appliances, prior service and approved intake guidance, then asks for the missing details. Alex sees the customer message, the cited records and an editable draft together. Confirming the draft adds the order to the dispatch queue. |
| Property and appliance lookup | Open the service address to see its appliances by room or floor, verified model details, visit history, materials used and source notes. A model number from a previous visit stays attached to the unit it came from. |
| Company workflows and team follow-ups | Alex edits **Repair visit** to specify who will request a missing model-label photo. Saving publishes a version for future orders. The team follow-ups view lists actual tasks by owner and opens their source orders. |
| Technician calendar | Alex compares the customer's availability with each worker's commitments, travel time and expected visit length, then confirms who will make the visit. |
| Work reports and knowledge | The technician records time, materials and the outcome on the assigned order. Alex can open a chart total, follow it to a visit and approve an AI-drafted reminder supported by a field note. The next person taking a report can retrieve it. |

The management demo can run before any new message is processed. In **Team follow-ups**, Alex can open an existing task and its order. In **Company workflows**, Alex changes the rule on **Repair visit**. The separate **Post-visit follow-up** procedure (`FOLLOWUP-v1`) covers review after field work. To show the agent on its own, open the seeded SMS directly and use the current workflow even if the founder has not configured the photo rule.

The initial dashboard counts saved orders. During setup, the owner can see which additional tools need data. A module with no records shows an empty state and names the source it needs.

### Features raised in the recorded discussion

These landmarks refer to the December 10 discussion in *Clegg Rd 9*. Explore the sample paths alongside the main repair case. Each uses local records, so Alex can try out a decision before connecting the company to outside services.

| Recording time | What to try with the sample company | What would need a live connection or pilot |
| --- | --- | --- |
| 01:40–02:05, 14:10–15:44 | Choose dashboard tools, agents and information. Use conversation for intake and address search for property records. In **Operating results**, find the CAD 240 collected and 18 km driven on Dec 10, then check the underlying payments and actual trips. | A pilot can import payment exports and trip logs from the company's tools. Estimates used for dispatch are a separate measure. |
| 02:30–03:15, 09:30–10:27 | Look up Cedar Duplex and inspect its building year (1998), contractor, neighborhood, appliances and visit history. A similar case suggests a question to ask. The verified model and repair outcome stay attached to the original appliance. | Verify property and contractor data against sources the business is permitted to use and record the date of each observation. |
| 04:23–05:15 | Open **Stock & supplier offers**. The sample company has two hose clamps. Compare offers and draft a purchase of four more at CAD 3.25 each, CAD 13 before tax. The two on hand remain available. | A purchasing integration could check current availability and submit an authorized order. |
| 05:25–06:28 | Opt in to read the simulated call transcript or enter notes manually. Follow the notes through a reviewed order, a suggested slot and dispatch. The call and SMS describe the same service request. | Live calling and transcription require an opted-in phone connection. Scheduling integrations would need the team's real availability. |
| 06:30–07:55, 13:20–14:15 | Set up company roles, a workflow and shared records before the first job. In **Agent catalog**, enable the simulated external **Sample Offer Reader** to read supplier offers and disable it again. The in-house Repair Intake Agent stays available. Inspect the proposed, unpriced monthly subscription. | Using a third-party API requires provider access. A paid platform subscription and its price are hypotheses to validate with founders. |

## Residential appliance repair demo

The dashboard also opens a second, read-only **Regional Equipment Model Agent**. A technician can select an area and equipment type to see which models appear in company records, then narrow the lookup to one address and one appliance. Cedar Court has four recorded washers across three properties. Two units have verified model DEMO-B400, one has DEMO-C210 and one has an unknown model. Two visits to the same unit count once. At Cedar Duplex, the prior label identifies the basement washer. The upstairs washer needs its own label photo. The lookup shows dated evidence and leaves orders and equipment records unchanged.

Run the local evidence lookup from the repository root:

```bash
python3 bob-starter/regional_equipment_agent.py --area AREA-CEDAR --type Washer --site S-04 --unit AP-402
```

The browser preview runs the sample lookup locally. The Python command also supports an optional model review with `--live`. Configure `REGIONAL_MODEL_URL` with the full chat-completions endpoint, `REGIONAL_MODEL_NAME` with its model name and, if required, `REGIONAL_MODEL_KEY` in the environment. The model selects a verification question and supporting observations from the retrieved records. Local code checks those selections. The result reports `execution_mode` so a tester can distinguish a provider response from local lookup or fallback.

The synthetic Toronto example follows two visits to **Cedar Duplex**, a property with two washers.

1. **Look up the previous visit.** Work order `WO-004` records the basement washer, its verified model and the technician's field report. An approved reminder tied to the note asks staff to confirm which appliance the customer means when a property has several of the same kind.
2. **Receive today's report.** In the SMS, the household writes, “Our washer won't drain. Could someone come by today?” AI can capture the symptom. Given two units at the address, it asks which washer needs service and when someone can let the technician in. The household confirms the upstairs unit and availability from 3 p.m. The upstairs model remains unknown pending a photo of its label.
3. **Hand the job to the apprentice.** Alex reviews the SMS and clarification and confirms a new work order. The workflow Alex configured gives Jamie a task to obtain the photo. The visit is still unassigned. Alex checks Jamie's calendar, the estimated drive and visit duration. Jamie's Ash Townhouse job ends at 2:30 p.m. The estimated drive is 20 minutes. Alex selects the 3:30–4:30 p.m. slot after the household's 3 p.m. availability. Jamie sees the correct appliance, the reported symptom and the outstanding photo on the same order. The planned follow-up view records the actual work and any further visit or parts request.

The team will validate this handoff with a residential repair practitioner using anonymized records or synthetic stand-ins. The Canadian figures describe small service-sector employers. The US figures cover young employers in personal and household goods repair, a broader category than home appliance repair. [Market research](MARKET_DATA.md)

## Proposed prototype architecture

| Capability | Proposed technology | Example |
| --- | --- | --- |
| Draft a company workflow | A language model API returning JSON | The owner describes a job. The model proposes ordered steps, responsible roles, fields to capture and a completion condition for each step. The team can use a model it already has access to, such as one served through [IBM watsonx.ai](https://www.ibm.com/products/watsonx-ai). |
| Edit and run the workflow | Python and Streamlit forms | Alex saves the photo follow-up rule as a new version of Repair visit. Confirmation evaluates the saved rule and creates one linked task for its designated owner when the label photo is pending. [Streamlit forms](https://docs.streamlit.io/develop/concepts/architecture/forms) |
| Schedule a visit and track work | Python scheduling rules and a configurable owner dashboard | Use technician shifts, existing appointments, visit duration and estimated travel to suggest a slot. The owner confirms the assignment. The owner chooses which orders to see, such as unassigned visits or visits waiting for customer confirmation. |
| Turn source material into draft records | Model extraction, Pydantic validation and user review | A customer spreadsheet and a service note can refer to the same job. The assistant proposes a match for review and leaves unknown values blank. Pydantic checks field types and constraints. [Pydantic models](https://docs.pydantic.dev/latest/concepts/models/) |
| Save progress, history and exports | Python and SQLite | Store each version of the company's workflow template separately from the jobs that use it. Each job references its template version and stores its own current step, confirmed values and source IDs. Python advances the steps, checks for duplicate imports and exports linked CSV tables. [SQLite](https://www.sqlite.org/about.html) |
| Reuse company knowledge | Knowledge notes retrievable by company and workflow step | Retrieve relevant visit notes by property, appliance and workflow step. For a new reminder, ask the model to propose an intake check with links to its evidence. The owner reviews it before it enters the knowledge base. That generation step uses retrieval-augmented generation (RAG). [IBM on RAG](https://www.ibm.com/think/topics/retrieval-augmented-generation) |

If reviewing a handoff becomes a repeatable task for an AI agent, the team could package its instructions and checklist as an Agent Skill. If an external AI assistant needs to read the company's workflow or look up a work order, the application could expose those operations through the Model Context Protocol (MCP). [Agent Skills](https://agentskills.io/home) · [MCP](https://modelcontextprotocol.io/docs/getting-started/intro)

## Resources for the first prototype

- [ ] **People.** Invite a service-business owner to show a recent handoff they usually coordinate. Ask someone who did not design the workflow to handle intake on the second order.
- [ ] **Demo data.** Gather the source material, prepare the opening dashboard and write expected results for the two visits. [Dataset checklist](#datasets-for-the-first-prototype)
- [ ] **Development tools and model access.** Set up IBM Bob for development and a Python environment with Streamlit and Pydantic. Use the sample repair request to check that a live model can produce a draft, cite a source and flag the ambiguous appliance. Manual-entry runs can test the workflow separately.
- [ ] **Dashboard, storage and export.** Prepare a local SQLite database for workflow versions, job records and knowledge notes. Use the sample visits to check that the number shown for a day matches the orders listed when selected. Open the CSV export in a spreadsheet and trace a note back to its source.
- [ ] **Challenge materials.** Each member needs their IBM SkillsBuild certificate before development. Keep the team details and one documented example of Bob's contribution ready for the project page, slides and narrated demo. [Submission checklist](#three-minute-demo-and-submission)

## Datasets for the first prototype

The [regional equipment evidence dataset](bob-starter/regional-equipment.json) links service area, property, physical unit, model observation, date and source. Its two extra archived properties support the regional comparison only. For a pilot, ask a repair partner for de-identified service records or a property manager for an equipment register with model-label or installation evidence. A manufacturer catalog can help normalize a model string once it has been observed. Keep a separate set of previously unseen properties and requests for evaluation, including unknown models, repeated visits and conflicting evidence. The lookup uses an existing model when configured and requires no fitting on these records. Run the [independent synthetic checks](bob-starter/test_regional_equipment_agent.py) with `python3 -B -m unittest discover -s bob-starter -p 'test_regional_equipment_agent.py' -v`. These exercise the lookup with separate test properties. Real-world accuracy still requires a field evaluation.

Start with one service company's records. The starter package supplies [company records](bob-starter/company.json), a [sample SMS and call](bob-starter/inbox.json) and [supplementary operating records](bob-starter/operations.json). All are synthetic. These datasets supply evidence to the agent, capture decisions and make outcomes checkable. The proposed Bob-built application will write confirmed results to SQLite.

| Dataset | Source and key fields | Where it is used |
| --- | --- | --- |
| Founder setup and dashboard choices | Business description, current team and roles, confirmed fields to capture, and the tools, agents and information selected for the homepage with their display order. Link the setup to a company ID, its timezone and a saved step. | Resume setup and reopen the founder’s chosen dashboard after restart. The new-company path begins with zero work orders. |
| Company workflows | Keep the confirmed workflow version, ordered steps, required fields, responsible roles and completion conditions. For a follow-up rule, keep its trigger, condition, action and responsible person. | The founder edits Repair visit, chooses the follow-up owner and saves a new version. Earlier orders retain their original versions. |
| Households, properties and appliances | From intake records and field notes, keep separate customer, property and appliance IDs, the service address, unit location, and each verified model with its source. | Open the property by address and see the correct unit's previous jobs and materials. Request a label photo when the model is missing. |
| Source messages and notes | Customer texts, call notes, clarifications and technician reports. Keep the original text, source ID, timestamp, author role and spreadsheet row or message reference. Link the source to the relevant site or visit once confirmed. | AI extracts fields from evidence and flags omissions. Staff can open the exact record behind a suggestion or lesson. |
| People, availability and travel | A staff roster, shift calendar, existing bookings and a small table of estimated travel minutes between sites. Keep technician ID, role, available time windows and expected visit duration. | Dispatch compares possible slots against shift limits, travel and existing assignments. The selected visit appears on the assigned technician’s calendar. |
| Work orders, visit results and follow-ups | Prior jobs plus records created during the demo. Keep order, customer, property and appliance IDs, the reported symptom, workflow version, earliest access, booked slot, technician, status, actual times, materials used and outcome. Each follow-up has its own ID, work-order link, owner and status. | One record follows the job through all role views. The dashboard lists confirmed orders with today's service date, shows confirmed open orders awaiting assignment and counts distinct orders by local completion date. |
| AI drafts and review decisions | Capture the proposed value and target field, source ID, target record, review decision (accept, edit or reject), final value, reviewer and review time. Keep unresolved fields open. | Show which unit the customer confirmed, which model data is still missing and the evidence behind the saved order. |
| Company knowledge | Link an approved reminder to its supporting field note and work order. Save the proposed check, approval status, approver and applicable workflow step and version. | AI drafts a check from the linked evidence. After the owner approves it, the next coordinator sees the guidance and its sources. |

**Rehearsal data.** The fixtures contain three household customers, four residential properties, an owner-technician and an apprentice. Four orders are already saved. Alex has an existing follow-up on `WO-003`. The earlier basement washer visit is `WO-004`. The December 10 opening totals are 3 visits today, 1 unassigned order and 1 completion today. Reviewing a draft leaves those figures alone. Confirming the new request creates a fifth order and changes the totals to 4, 2 and 1. After assignment the totals are 4, 1 and 1. When Jamie records the outcome and completes the order, they are 4, 1 and 2.

**AI and dashboard checks.** Keep expected answers separate from runtime inputs. The unqualified report should produce a symptom, a request to identify the washer and an open model field. After clarification, check that the order references the upstairs washer, preserves the 3 p.m. availability and records 3:30 p.m. only after dispatch. Compare Jamie's shift, prior appointment, travel and visit duration. Reopen the order and verify that the basement record retains its model and prior service history, duplicate confirmation creates no extra order, and each chart total matches its underlying orders. On a fresh independent agent run, confirmation creates an order under `VISIT-v1`. The photo stays pending on that order and no delegated photo task is generated. With the new rule enabled, confirmation also creates one photo task for the selected person. Reconfirming the same message or completing the visit preserves that task and its status. During a real handoff trial, measure time to a usable work order and calls back to the owner.

| Supplemental records for the local demo | Link and check |
| --- | --- |
| Property context and comparable cases | Link the building year, contractor, area and comparable case to the relevant property and source. A case from another home can suggest a check. It cannot establish a fact about the current unit. |
| Parts, inventory and supplier offers | Join inventory and offers by item. Compare prices using the offer’s date, units and currency. Save the chosen offer and quantity on the restock draft so a reviewer can check them. |
| Example call and dispatch | Keep the call ID, consent status, speakers, source text, confirmed details and suggested appointment. Review the call notes before creating an order. Confirming the same request by SMS and phone should return the same order. |
| Payments and trip logs | Sum dated receipts in CAD and actual trip distances in km for the selected day. An open work order contributes no receipt until a payment is recorded. Estimates in minutes belong to scheduling. |
| Agent catalog and sample plans | Keep the provider and capabilities with each agent, plus the owner’s enabled selection and the proposed plan’s monthly cadence. Connecting the sample reader demonstrates read-only access. The subscription is unpriced. |

## What we need to build

1. **Walk through setup with a founder.** Start before their first customer. Verify that they can describe the service, confirm the suggested roles, fields and workflow, add and remove dashboard tools, and reopen their saved selection. With a first hire, check which records and responsibilities an employee needs to take a job over.
2. **Make company management usable on its own.** Open Alex’s existing follow-up on `WO-003`, inspect its owner and source, then edit **Repair visit** (`VISIT-v1`) in **Company workflows**. Add the rule to assign missing model-label photos to Jamie (`TECH-02`) on confirmation. Save it as `VISIT-v2` and reopen it. Existing jobs stay on their recorded versions.
3. **Make an agent run usable on its own.** Starting from the seeded company and `MSG-101`, open the Repair Intake Agent. Show the original text, cited records, clarification and editable work-order draft. Run with the original workflow as well as the saved rule. The person reviewing the order decides when to confirm it.
4. **Verify the connection.** In the combined demo, confirm one job under `VISIT-v2`, then open the linked photo task from Jamie's follow-ups. The visit awaits its own dispatch decision. Check for duplicate orders and tasks on retry, check that completing the visit keeps outstanding tasks visible, and trace the records after restart and CSV export.
5. **Test the other tools against the records.** Compare a similar property case with its source. Repeat a restock draft and verify the stock balance. Review a sample call, then confirm and dispatch one order. Recalculate daily cash and distance from underlying entries. Disable the external agent and check that the internal intake agent still opens. Real supplier orders, live calls and payments require separate integrations.

During a pilot, measure founder setup time separately. For comparable handoffs, count calls to the founder and repeated entries, and time how long it takes to produce a usable order. Report the sample size with the observed results.

## How we plan to use IBM Bob

IBM Bob is the planned **primary development tool**. The model that the finished application calls to extract records or draft a workflow will be selected using the sample jobs. The following development plan applies the SkillsBuild lesson to one feature the audience can see in the demo. [IBM SkillsBuild course](https://skills.yourlearning.ibm.com/activity/ALM-COURSE_4076311)

| Stage | How the team plans to work with Bob on a repair handoff |
| --- | --- |
| Discover | Compare the household's SMS with the two appliance records. Ask which facts are confirmed by the customer and which require a question or a label photo. Verify the handoff with a repair practitioner. |
| Plan | Specify customer, property, appliance and order as separate records. Agree on how to represent an unknown model, a customer's earliest availability, an appointment and a technician assignment. |
| Build | Use Bob to implement a versioned delegation rule and a separate intake review screen. Apply the saved rule when Alex confirms the order, show the task in Jamie's follow-ups and keep appointment booking in the calendar. |
| Test and refine | Run each demo against the seed data, then run them together. Reopen the saved rule, compare the agent's draft with the SMS, and verify the linked task, order, slot and totals after a restart and a repeat confirmation. |

Use the [English development prompt](bob-starter/PROMPT.md) and [walkthrough](bob-starter/WALKTHROUGH.md) in Bob. A [Chinese translation](bob-starter/PROMPT.zh-CN.md) is available for the team.

For the project page, save the actual prompt, the code change or test Bob helped produce, the team's review and the observed result. This gives the demo narrator a specific contribution to point to on screen.

## Three-minute demo and submission

Give the founder's management workflow and the individual agent 75 seconds each. Use the last 30 seconds for their handoff. The dashboard overview introduces the other tools. Property context, purchasing, phone intake, daily figures and the agent catalog each have an interactive sample path for a longer walkthrough.

| Time | Screen | What to show |
| --- | --- | --- |
| 0:00–0:25 | **Founder setup** | Show the start options. Open the labeled sample company and Alex’s guide. Review what to record from the first customer and how to share intake, visits and callbacks now that Jamie has joined. Approve the suggested steps and open the starting workflow. |
| 0:25–0:50 | **Customize dashboard** | Alex pins the Regional Equipment Model Agent, moves Team follow-ups up and saves. Check the washers at Cedar Duplex. The upstairs unit has no verified model. The sample’s three counts stay at 3 / 1 / 1. |
| 0:50–1:15 | **Delegate a step** | Open Alex’s existing callback on `WO-003`. In **Company workflows**, Alex opens **Repair visit**, selects Jamie to request any missing model-label photo on confirmation, and saves the new version. Reopen it to show the saved owner. |
| 1:15–1:40 | **Agent input and lookup** | Open **Review with Repair Intake Agent** on the homeowner's SMS. Show the message beside the two equipment records, field note and intake reminder the agent retrieved. |
| 1:40–2:10 | **Agent asks about missing details** | The SMS says the washer will not drain. Alex relays the agent's question and enters the homeowner's reply. The draft now identifies the upstairs washer and availability from 3 p.m. The model is still unknown. |
| 2:10–2:30 | **Agent output and human approval** | Compare the draft with the reply. Alex confirms the order. Show its ID in the unassigned queue and the photo task assigned to Jamie by the saved company rule. |
| 2:30–3:00 | **Back to team operations** | Alex checks the travel estimate and books Jamie at 3:30 p.m. Show Jamie's field report and select the completion total on the dashboard to open the same order. Keep its photo follow-up visible. Caption the relevant feature with Bob's verified development contribution and report a handoff measure once observed. |

**Team submission checklist**

- [ ] Each member completes the required IBM SkillsBuild learning before development and saves their certificate.
- [ ] Demonstrate a working prototype or proof of concept developed primarily with IBM Bob.
- [ ] Write the English project overview covering the track, business problem, AI approach and actual use of Bob.
- [ ] Prepare presentation slides and a narrated demo video of up to three minutes.
- [ ] Add team details and each member’s certificate to the event project page, attach the submission materials and select **Publish**.

The event platform lists **December 10, 2026 at 5:00 p.m. Toronto time** as the publishing deadline. [Challenge requirements](https://aibuilderschallenge-na.bemyapp.com/) · [Event platform and submission](https://aibuilderschallenge-na-platform.bemyapp.com/#/event)

---

## Run the prototype

**Python 3.10 or newer is required** (the code uses `int | None` union type syntax
introduced in Python 3.10).

### Install

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt pytest
```

### Start

```bash
streamlit run app/main.py
```

The app opens in your browser at `http://localhost:8501`.

### Configure a model (optional)

Copy [`.env.example`](.env.example) to `.env`, fill in your credentials and
source the file before starting:

```bash
cp .env.example .env
# edit .env — set INTAKE_MODEL_URL, INTAKE_MODEL_NAME and INTAKE_MODEL_KEY
set -a && source .env && set +a
streamlit run app/main.py
```

Each agent reads its own pair of `*_MODEL_URL` / `*_MODEL_NAME` variables
(and an optional `*_MODEL_KEY`).  See `.env.example` for the full list and the
exact endpoint format expected (OpenAI-compatible `/v1/chat/completions`).

### Without a model

When no credentials are set the agents still work: the Repair Intake Agent
shows **Manual entry** / **📋 Template-based draft**, the Founder Setup uses
its **Guided template** and the Regional Agent runs in
**🔍 Local evidence lookup** mode. All four demo paths can be completed
without a live model connection.

### Run the tests

```bash
python -m pytest bob-starter -q
```

Expected: **138 passed, 1 skipped** (or more as tests are added).

---

## 中文项目说明

**我们帮助服务型创业者在第一位客户到来前，把公司怎样运转想清楚、搭起来。** 创始人决定从第一天记录什么、每一步归谁、哪些工具值得放上首页。等第一位员工加入，人和 AI 都能使用同一份客户资料和公司确认过的经验。演示跟随多伦多的家电维修创业者 Alex Morgan，从独自开业到把工作交给学徒 Jamie Lee。

演示按 **创业引导 → 公司 Dashboard → 报修接单助手 → 团队跟进** 展开。先看 Alex 怎样搭建自己的公司工作台，再看一个 Agent 怎样按 Alex 定下的规则处理一条具体报修。已有团队也能直接进入 Dashboard 或单独打开 Agent。

目前可在交互预览中使用模拟公司资料，体验创业引导、工作台和接单助手的预设回应。给 Bob 的开发指令面向下一步可运行的 Streamlit 应用，采用 SQLite 存储并可配置真实模型。[预览源文件](.previews/repair-workspace.html) · [Bob 英文开发指令](bob-starter/PROMPT.md) · [中文翻译](bob-starter/PROMPT.zh-CN.md) · [公司 Dashboard 全景](#公司-dashboard-全景) · [第一版数据集清单](#第一版需要哪些数据集) · [三分钟完整演示](#三分钟完整演示) · [美国与加拿大市场数据](MARKET_DATA.md)

### 第一位客户来之前，怎样开始

| 老板走到哪一步 | 这一步交付什么 |
| --- | --- |
| 描述业务 | Alex 填写“我在多伦多做住宅家电维修，电话和上门都由我负责”。系统引导他认出接单、现场维修、跟进这几项职责。开业时可以一人兼任，招人后再移交。 |
| 决定从第一天记什么 | AI 建议分别建住户、地址、设备、工单和原始服务笔记，并解释用途。例如同一地址有两台洗衣机，分别建档，第二次接单的人才能知道上次查过的是哪一台。老板可调整字段，从空表开始，也可导入旧资料。 |
| 搭第一套工作流程 | AI 按业务描述拟出从接电话、上门到完工跟进的顺序。Alex 为每一步选择负责人、需记录的信息和完成条件，确认后保存成公司自己的流程版本。 |
| 配置首页，开始营业 | 引导页按公司情况推荐可用工具、Agent 和经营信息。Alex 确认选择后进入自己的工作台。空白公司从零张工单起步。演示转到招人后的阶段时，明确切换到带历史业务的样例公司。 |

### 从一个人接单，到团队共用一张工单

建档时，老板可以导入已有的客户表格，补充几条历史服务记录或客户消息。AI 提取客户、地点和服务事项，标出缺项及可能重复的记录。老板对照原文确认后，系统把它们关联到客户档案。老板再描述平时怎样做事，调整助手拟出的流程，决定每一步由哪个岗位负责、要记录什么、怎样算完成。刚创业的人也可以从空档案和起步模板开始。

| 谁在用 | 同一张工单在这个岗位上起什么作用 |
| --- | --- |
| 接单人员 | 按客户编号找到历史记录，确认本次需求。已核实的信息随工单交给执行人员。 |
| 服务执行人员 | 打开分配给自己的任务，看到客户的具体要求和相关历史。完工或遇到例外时，直接把结果写回工单。 |
| 老板或主管 | 在管理页看到负责人、进度和待协调事项。反复出现的遗漏可以追溯到原始记录，老板据此调整流程，交给下一位员工使用。 |

公司可以从同一个人承担这三个岗位开始，日后再分别交给不同员工或部门。工单保存本次业务的事实，知识库保存团队确认过的经验及其依据。以后接入 ERP 或其他 AI 工具时，客户编号、工单编号和字段说明可用来对应不同系统中的记录。

### 公司 Dashboard 全景

**演示开场白**　“第一通报修电话来之前，Alex 应该先准备记录什么？我们一起把工作台搭出来，再看第一位员工怎样接过一张工单。”

在 **Customize dashboard** 中，老板可添加、移除和调整首页项目的顺序。可选项包括工具（技师日历、住宅查询）、Agent 快捷入口（报修接单助手）和经营信息（单量、团队待办）。保存后重新打开，公司仍看到自己的布局。移除首页快捷入口会保留原始数据，员工仍可单独打开 Agent。样例公司既能对话接单，也能输入地址查询、从单量图表点进底层工单。

| 从首页打开什么 | 怎样帮助团队做事 |
| --- | --- |
| 报修接单助手（Repair Intake Agent） | Alex 从首页打开一条报修。助手查该住宅的设备、上次维修记录和已批准的接单提醒，据此追问缺失信息。Alex 在同一屏看到客户原话、引用的记录和可编辑的草稿。确认后，工单进入待派列表。 |
| 住宅和设备查询 | 按服务地址查这栋住宅有哪些设备、分别在哪一层、哪些型号已经核实，以及历次上门用过的材料和现场记录。每个型号关联到实际核实过的那台设备。 |
| 公司流程与团队待办 | Alex 编辑「上门维修」流程，选择谁来索取缺失的铭牌照片。保存的新版用于未来的工单。团队待办页按负责人显示已产生的任务，点开就能看原工单。 |
| 技师日程 | Alex 根据住户在家时间、员工已有预约、预计路程和服务时长找出空档，再确认由谁上门。 |
| 工单报告与公司知识库 | 师傅或学徒在原单回填用时、实际使用的材料、处理结果和跟进事项。老板从完工图表点回原单，复核 AI 根据现场记录拟出的提醒。批准后的提醒会出现在下一位员工接单时。 |

即使还没接到新报修，老板也可以演示内部管理。在「团队待办」可以查看已有任务及其原单，在「公司流程」编辑「上门维修」规则。「完工跟进」（`FOLLOWUP-v1`）另用于现场工作后的复盘。要单独演示 Agent，可以直接打开样例短信，按当时有效的流程处理。

首屏单量按已保存的工单编号计算。老板配置首页时可以了解扩展工具各需要什么数据。模块尚无记录时显示空白状态，并说明从哪里补起。

### 讨论录音中的功能和开发范围

下表时间对应 12 月 10 日的《Clegg Rd 9》。除了完整报修案例，各条路径都用本地样例演示。老板可以先看清每个功能怎样运作，再决定是否连接公司的实际工具。

| 录音时间 | 样例公司里可以怎样体验 | 实际接入或试点需要什么 |
| --- | --- | --- |
| 01:40–02:05、14:10–15:44 | 自选首页工具、Agent 和经营信息。对话接单，输入地址查资料，打开 **Operating results**，核对 12 月 10 日实收的 240 加元和实际行驶的 18 公里，点开收款与行程明细。 | 试点可从公司的收款工具和行程日志导入数据。排班使用的预计车程单独保存。 |
| 02:30–03:15、09:30–10:27 | 查 Cedar Duplex 的建筑年份（1998 年）、承包商、社区、设备和历史维修。附近相似案例可提示这次该问什么，上次核实的型号和维修结论仍关联到当时的设备。 | 核实住宅和承包商资料的使用权限、来源及记录日期。 |
| 04:23–05:15 | 打开 **Stock & supplier offers**，看到库存里有 2 个软管卡箍。比较不同供应商的报价，按每个 3.25 加元拟购 4 个，草稿税前合计 13 加元。此时手头仍是 2 个。 | 接入供应商后可核对实时供货情况、提交经授权的订单。 |
| 05:25–06:28 | 主动选择显示模拟通话的逐句记录，也可以手记。复核笔记、工单和建议时段，再派给技师。示例电话和短信用于同一项报修。 | 实时通话与转写需要经同意的电话接入，实际预约需要读取团队真实班表。 |
| 06:30–07:55、13:20–14:15 | 在首单前设好岗位、协作流程、数据和知识库。在 **Agent catalog** 中启用模拟第三方 **Sample Offer Reader** 查供应商报价，再关闭它。内部接单助手始终可用。老板还能查看尚未定价的平台月度订阅设想。 | 真实第三方 Agent 需要供应商接口及相应权限。按月订阅的意愿和可接受价格需要向创业者验证。 |

### 住宅家电维修演示

第二个可独立打开的工具是 **Regional Equipment Model Agent（区域设备型号查询助手）**。维修师傅可以先看片区里实际记录过哪些型号，再查这次要修的具体设备。样例片区 Cedar Court 的三处住宅共记录四台洗衣机，两台核实为 DEMO-B400，一台为 DEMO-C210，一台型号未知。同一台机器维修两次仍只算一台。查 Cedar Duplex 时，地下室的铭牌可以核实地下室那台；楼上那台仍需客户提供自己的铭牌照片。每条观察都有来源和日期，查询不会改写设备档案或工单。

在仓库根目录运行 `python3 bob-starter/regional_equipment_agent.py --area AREA-CEDAR --type Washer --site S-04 --unit AP-402` 即可复现。网页预览走本地查询；Python 版本还可以用 `--live` 让已配置的模型选择有依据的追问和引用。输出中的 `execution_mode` 标明本次是本地检索、真实模型复核，还是模型不可用后的本地回退。

用多伦多虚构公司 Maple Leaf Appliance Repair 的两次上门，说明同一地址、不同设备之间怎样交接工作。Cedar Duplex 这处住宅楼上和地下室各有一台洗衣机。

1. **查上次来修的设备。** 已完成的工单 `WO-004` 保存了地下室洗衣机、核实过的型号和现场记录。老板批准的提醒引用了这份记录，要求同一住宅有多台同类设备时，派工前先问清客户说的是哪一台。
2. **接今天的报修。** 客户发短信说洗衣机不排水，希望今天有人上门。AI 可以从原文提取“不排水”，查到同一地址有两台洗衣机后，提示接单人确认楼层和客户在家的时间。客户补充说是楼上的，下午三点起有人在家。楼上设备的型号仍待客户提供铭牌照片。
3. **把工单交给学徒。** Alex 对照原话和补充答复确认新工单。刚才配置的规则把补照片待办交给 Jamie，此时上门任务仍待派。Jamie 在 Ash Townhouse 的上一单下午两点半结束，预计开车二十分钟可到。结合客户时间和预计维修时长，Alex 选下午三点半至四点半的时段。Jamie 打开自己的日程，能看到是楼上设备、客户报告的不排水现象，以及待补的照片。上门后再在原单记录实际工作和后续安排。

团队将找一位住宅维修从业者，用脱敏资料或模拟记录核实这次交接。现有市场研究中，加拿大数据描述广义服务业的小型雇主，美国数据覆盖个人及家庭用品维修行业的年轻雇主企业。住宅家电维修的细分市场规模还需更具体的数据。[美国与加拿大市场数据](MARKET_DATA.md)

### 原型技术方案

| 要实现的能力 | 拟用技术 | 如何使用 |
| --- | --- | --- |
| 根据公司做法拟出流程 | 大语言模型 API，以 JSON 返回草稿 | 模型提出步骤、负责岗位、要填的字段和完成条件，老板调整后保存。运行时模型依团队的访问权限和样例测试结果选定，IBM watsonx.ai 是候选平台之一。[IBM watsonx.ai](https://www.ibm.com/products/watsonx-ai) |
| 编辑流程并按岗位执行 | Python 和 Streamlit 表单 | Alex 将补照片规则保存为「上门维修」的新版本。确认工单时，系统按已保存的规则判断是否缺照片，并为指定负责人生成一条关联待办。[Streamlit 表单文档](https://docs.streamlit.io/develop/concepts/architecture/forms) |
| 排班派工和跟进进度 | Python 排班规则和可配置的管理页 | 结合维修员工班表、已有预约、预计服务时长和路程找出可用时段，由老板确认派工。老板可选择查看待分派的工单，或仍需客户确认的服务。 |
| 从旧资料和新消息提取记录 | 模型提取、Pydantic 校验、用户确认 | 从表格或消息提取客户和服务事项。缺少的信息留空，名称相近的客户由用户核实后归档。[Pydantic 文档](https://docs.pydantic.dev/latest/concepts/models/) |
| 保存客户历史、进度和导出数据 | Python 和 SQLite | 每张工单关联客户、流程版本、负责人、当前步骤和来源。CSV 导出附上固定编号和字段说明，便于在其他工具中还原关联。[SQLite 说明](https://www.sqlite.org/about.html) |
| 让经验跟着工作走 | 按公司和流程步骤检索知识条目 | 按住宅、设备和流程步骤检索相关现场记录。起草新提醒时，让模型依据这些记录提出检查项，并附上来源。老板确认后再写入知识库。这一步用到检索增强生成（RAG）。[IBM 对 RAG 的说明](https://www.ibm.com/think/topics/retrieval-augmented-generation) |

未来可以把成熟做法封装成 Agent Skill，供 AI 助手重复执行。如果外部 AI 需要查询公司流程或工单，可以考虑通过 MCP 提供接口。[Agent Skills 说明](https://agentskills.io/home) · [MCP 说明](https://modelcontextprotocol.io/docs/getting-started/intro)

### 第一版要准备哪些资源

- [ ] **参与者。** 邀请一位服务公司的老板和实际接手工作的人复盘近期业务，再让未参与流程设计的人试办第二单。
- [ ] **演示数据。** 收集原始资料，准备首页要显示的业务记录，写好两次服务各自的预期结果。[第一版数据集清单](#第一版需要哪些数据集)
- [ ] **开发工具和模型访问权限。** 准备 IBM Bob 和装有 Streamlit、Pydantic 的 Python 环境。用样例报修消息实际调用模型，检验草稿能否引用来源、指出设备不明。手动路径可单独验证工单和待办的保存。
- [ ] **工作台、存储和导出。** 用本地 SQLite 保存流程版本、工单和知识条目。拿样例工单核对图表上的单量和点击后列出的明细。用电子表格打开导出的 CSV，确认能从知识条目追溯到原始记录。
- [ ] **参赛材料。** 每位成员在开发前完成 IBM SkillsBuild 课程并保存证书。备好团队信息，开发时留下一例可核实的 Bob 使用记录，供项目页、幻灯片和带旁白的演示使用。[比赛交付清单](#比赛交付)

### 第一版需要哪些数据集

[片区设备样例台账](bob-starter/regional-equipment.json)保存片区、物业、具体设备、型号、核实日期和来源。额外两处历史物业只参与区域统计。真实试点优先收集维修公司的脱敏历史工单，或物业的设备台账和安装、铭牌记录。产品目录可用来规范型号拼写；某台设备实际装在哪户则需要该户证据。保留一批未参与开发的物业案例作独立评估，检查型号、来源、去重，以及资料不足时是否正确追问。第一版使用现有模型和检索，业务台账不用于更新模型参数。[独立合成测试](bob-starter/test_regional_equipment_agent.py)另设虚构物业，检查重复记录、矛盾铭牌和无依据引用。真实准确率还要用维修团队留出的真实案例评估。

启动包提供一家虚构公司的[公司档案](bob-starter/company.json)、[客户短信和模拟电话](bob-starter/inbox.json)和[补充经营记录](bob-starter/operations.json)。这些样例用来给 AI 提供可追溯的依据，并检验建议与实际记录是否一致。规划中的 Bob 应用会把员工确认后的结果写入 SQLite。

| 数据集 | 去哪里拿、要留哪些字段 | 用在哪个画面或流程 |
| --- | --- | --- |
| 创业引导与首页偏好 | 保存业务描述、团队现状和岗位、老板确认的记录字段、选中的工具、Agent、指标及排列顺序。关联公司编号、当地时区和引导进度。 | 中途退出后继续引导，重启后打开自己配置的首页。全新公司的工单数从零起步。 |
| 公司流程 | 保存公司确认的流程版本、步骤顺序、必填字段、负责岗位和完成条件。跟进规则还需要触发条件、动作和负责人。 | 老板编辑「上门维修」流程，选择跟进人并保存新版本。已有工单保留开单时使用的规则。 |
| 住户、住宅与设备 | 从客户资料和现场记录整理。住户、住宅、设备分别编号，保存地址、设备所在楼层或位置，以及核实过的型号及其来源。 | 输入地址查到具体设备的历史工单和用料记录。缺少型号时，提出补充铭牌照片的请求。 |
| 原始消息与服务笔记 | 收集住户短信、通话笔记、补充答复和维修人员的现场记录。保留原文、来源编号、时间、记录人岗位和表格行号或消息编号。核实后关联到具体地点或工单。 | AI 据此提取字段、标出缺项。员工可以点回原文，判断一条建议或经验有没有依据。 |
| 人员、班表与路程 | 从员工名册、排班表和已有预约中取数。准备维修人员编号、岗位、可工作时段、预计服务时长，以及住宅之间的预计路程分钟数。 | 排班时根据班次、已接任务和路程找出可用时段。老板确认派工后，预约进入相应员工的日程。 |
| 工单、执行结果与跟进 | 准备部分历史工单，其余在演示中产生。保留工单、住户、住宅和设备编号、客户报告的现象、流程版本、客户最早可接待时间、预约时段、员工、状态、实际起止时间、用料和结果。每条跟进待办有独立编号、原工单、负责人和状态。 | 接单、上门和复盘时，团队共用同一张工单。首页按服务日期列出今天的已确认工单，列出已确认但仍待分派的工单，按当地完工日期和不同工单编号统计完工量。 |
| AI 草稿与人工复核记录 | 操作时保存 AI 建议填入的字段和值、来源编号、目标档案或工单、员工的决定（接受、修改或拒绝）、最终值、复核人和时间。缺项保留为待核实。 | 复核画面显示住户确认的是哪台设备、哪个型号仍待核实，以及最终工单中各项信息的来源。 |
| 公司知识库 | 复盘时把获批的提醒关联到作为依据的现场记录和工单。保存建议的检查项、审批状态、批准人、适用的流程步骤和版本。 | AI 根据证据起草检查项。老板批准后，新接单员在相应步骤看到提醒，也能查到来源。 |

**演示数据规模。** 3 户客户、4 处住宅、1 位老板兼维修师傅、1 位学徒。开场已有 4 张工单，Alex 有一条来自 `WO-003` 的待办，Cedar Duplex 的历史维修单为 `WO-004`。12 月 10 日首页显示今日服务 3 单、待派 1 单、今日完工 1 单。打开 AI 草稿时计数保持原值。人工确认报修后产生第 5 张工单，三项数字变为 4、2、1。老板确认派给 Jamie 后是 4、1、1。Jamie 提交现场报告并标记完工后是 4、1、2。

**AI 和 Dashboard 怎样验收。** 将人工核对表与模型输入分开。仅凭初始短信，应提取客户报告的现象，追问是哪台洗衣机，把型号留待核实。补充答复后分别核对楼上设备、住户三点起在家，以及老板派工后确认的三点半预约。核查学徒班次、上一单结束时间、车程和预计服务时长。重新打开工单，确认地下室设备的型号和历史记录仍属于原设备，重复确认同一消息只生成一单，图表数字与明细一致。从初始数据单独演示 Agent 时，确认的工单使用 `VISIT-v1`，照片记为待补，系统暂不生成委派给员工的照片待办。老板启用新版后，同一次确认还会为指定负责人生成一条补照片待办。重复确认或将上门标为完工，都应保留原待办及其状态。实际走查另行记录交接耗时和学徒打电话问老板的次数。

| 本地演示的补充资料 | 关联与核对方法 |
| --- | --- |
| 住宅信息与相似案例 | 把建造年份、承包商、社区和参考案例关联到相关住宅和来源。其他住户的案例用来建议检查什么，当前设备的事实仍要核实。 |
| 工具、配件、库存及供应商报价 | 按品项编号关联库存和报价，按报价日期、单位和币种比较。补货草稿记录所选报价和采购数量，以便复核。 |
| 模拟电话和派工 | 保留通话编号、记录同意状态、说话人、原文、确认后的业务信息及建议预约。人工复核后确认工单。通过电话和短信确认同一报修时，应定位到同一张工单。 |
| 收款与实际行程 | 按当地日期合计加元实收和实际行驶公里数。开了工单且尚未收款时，账上没有相应收入记录。排班用的预计分钟数单独保存。 |
| Agent 目录与示例月费方案 | 每个 Agent 记录提供方、能力及启用状态。示例报价助手只有读取权限。产品方案记录拟议中的月度订阅周期，价格尚未确定。 |

### 团队要完成的工作

1. **陪创业者走一遍开业准备。** 在第一位客户到来前，检验老板能否描述服务、确认建议的岗位、字段和流程、添加或移除首页工具并重新打开保存的布局。再请第一位员工接手一单，核实他需要哪些资料和分工信息。
2. **单独跑通内部管理。** 打开 Alex 已有的 `WO-003` 待办，核对负责人和原单。进入「公司流程」，编辑「上门维修」`VISIT-v1`，设置新单确认时若缺铭牌照片则交 Jamie（`TECH-02`）跟进。保存为 `VISIT-v2` 并重新打开，核实原有工单仍关联旧版本。
3. **单独跑通 Agent。** 从初始数据和短信 `MSG-101` 开始，展示客户原话、引用记录、追问和可编辑的草稿。分别在原流程和已配置规则的条件下试办，由接单员决定何时确认。
4. **核实两个演示的交接。** 按 `VISIT-v2` 确认新单后，从 Jamie 的待办打开补照片事项和原工单。上门仍由 Alex 另行派工。检查重复确认后工单与待办的数量、完工后尚待补的照片、重启后的关联以及 CSV 导出的可追溯性。
5. **逐项核对经营工具。** 从相似住宅案例回到来源。重复操作补货草稿并核对库存。审核一次模拟来电，再确认工单并派工。用收款、行程明细复算当天指标。关闭外部 Agent 后，检查内部接单助手仍可打开。真实采购、电话与扣款另需接入服务商。

试点时单独记录老板配置流程的耗时。用同类交接比较补问老板的次数、重复录入的次数，以及拿到可开工工单要多久。记录样本数和实际观察结果。

### 团队怎样用 IBM Bob 开发

团队计划以 **IBM Bob 为主要开发工具**，用样例工单选择产品运行时负责提取信息和拟定流程的模型。以下是维修工单从报修到交给学徒时，开发团队怎样应用课程方法。[IBM SkillsBuild 课程](https://skills.yourlearning.ibm.com/activity/ALM-COURSE_4076311)

| 开发阶段 | 团队和 Bob 一起做什么 |
| --- | --- |
| 理解需求 | 对照住户短信和两台洗衣机档案，列明哪些信息有现场记录、哪些需要向客户提问或索取铭牌照片。请维修从业者复核。 |
| 规划 | 将住户、住宅、设备和工单分别建档。约定如何保存未知型号、客户最早可接待时间、已确认预约及负责员工。 |
| 实现 | 用 Bob 实现带版本的分工规则和可单独打开的接单助手页面。Alex 确认工单后按已保存的规则生成跟进待办，在 Jamie 的待办里可查。老板从日程中另行确认上门。 |
| 测试和改进 | 用初始数据分别演示内部管理和 Agent，再连贯操作一次。重新打开规则，对照短信查看草稿，核实重启及重复确认后的待办、工单、预约和汇总数。 |

在 Bob 中使用[英文开发指令](bob-starter/PROMPT.md)和[英文验收脚本](bob-starter/WALKTHROUGH.md)。团队可以对照[开发指令中文翻译](bob-starter/PROMPT.zh-CN.md)阅读。

开发时保留真实的提问、Bob 协助修改的代码或测试、团队的审查记录和实际运行结果。录制时可以直接指着这个功能，说明 Bob 参与了哪一步。

### 三分钟完整演示

前 75 秒从创始人的角度演示公司内部管理，接下来的 75 秒单独演示一个 Agent，最后 30 秒看两者怎样交接。讲解 Dashboard 时展示其他工具的入口。住宅背景、采购、电话接单、每日经营指标和 Agent 目录都可在更长的演示中逐项打开操作。

| 时间 | 画面 | 想让观众看到什么 |
| --- | --- | --- |
| 0:00–0:25 | **创业引导** | 展示新建与打开样例两个入口。进入标注了“样例公司”的 Alex 创业引导，核对该从第一位客户开始记录什么、招到 Jamie 后接单、上门和回电应该怎样分工。确认建议的步骤并打开首个流程。 |
| 0:25–0:50 | **定制 Dashboard** | Alex 把区域设备型号 Agent 放上首页，将团队待办移到前面并保存。在区域查询里选 Cedar Duplex 的楼上洗衣机，看到型号仍待核实。样例公司的三项指标仍为 3、1、1。 |
| 0:50–1:15 | **老板亲自分工** | 打开 Alex 在 `WO-003` 上已有的回电待办。再从「公司流程」打开「上门维修」，指定新工单确认后由 Jamie 索取缺少的铭牌照片。保存并重新打开新版，让观众看见这一步归谁负责。 |
| 1:15–1:40 | **Agent 接收输入、查找依据** | 在住户短信旁打开 **Review with Repair Intake Agent**，并排展示客户原话、助手查到的两台设备、上次维修记录和接单提醒。 |
| 1:40–2:10 | **Agent 提出追问** | 客户只说洗衣机不排水。Alex 按助手的提示追问，录入客户答复。观众看到草稿更新为“楼上洗衣机、下午三点起有人在家”，型号仍待核实。 |
| 2:10–2:30 | **Agent 交付草稿，员工确认** | Alex 对照答复确认工单。待派列表出现新工单编号，Jamie 名下出现由公司规则生成的补照片任务。 |
| 2:30–3:00 | **回到团队运营** | Alex 核对路程，给 Jamie 约好三点半上门。展示 Jamie 的现场回填，再从首页完工数字点回同一张单，看仍待跟进的照片。Bob 的实际开发贡献可贴在对应画面，交接指标在走查后填入。 |

### 比赛交付

每位成员在开发前完成指定的 IBM SkillsBuild 课程并保存证书。团队需交付可运行的原型或概念验证、英文项目说明、带旁白的三分钟演示和幻灯片。英文说明交代所选赛道、业务问题、AI 的用途和 Bob 的实际贡献。成员信息、证书和项目材料备齐后，在活动项目页点击 **Publish**。官方公布的截止时间为多伦多时间 2026 年 12 月 10 日下午 5 点。[官方提交说明](https://aibuilderschallenge-na.bemyapp.com/) · [参赛平台](https://aibuilderschallenge-na-platform.bemyapp.com/#/event)
