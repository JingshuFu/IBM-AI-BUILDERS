# AI Startup Assistant for Service Businesses

**IBM AI Builders Challenge – North America · AI for Business**  
**Project stage:** Concept and prototype plan

**We want to help service-business founders manage work from their first customer through their first hires.** A solo founder can answer a call and deliver the service from memory. When someone else starts taking calls, a spreadsheet of customer names tells the new hire little about past work, what to ask or what a colleague needs before starting the job. The proposed assistant brings these records and procedures together so a founder can delegate work and still see how it is progressing.

At setup, the founder imports any existing customer spreadsheets and past service notes. AI proposes customer and job records for review against their sources. The founder also describes how a job moves from intake to delivery, or starts from a template. They can add, remove or reorder steps, choose what to capture and assign each step to a role. Confirmed job details build the company's dataset. Lessons the founder approves go into its knowledge base with the records that explain them.

[中文项目说明](#中文项目说明) · [System overview](#the-company-dashboard) · [Prototype datasets](#datasets-for-the-first-prototype) · [Three-minute demo](#three-minute-demo-and-submission) · [US and Canadian market data (in Chinese)](MARKET_DATA.md)

## How a founder hands work to a team

The founder may initially fill every role. As people join, each person works from a different view of the same customer history and work order.

| Role | What they see and do |
| --- | --- |
| Intake coordinator | Looks up the customer's history, confirms the new request and passes a work order with the agreed details to the person doing the job. |
| Service worker | Opens the assigned order, checks the details already confirmed at intake and records the outcome or a follow-up on that same order. |
| Owner or manager | Sees the current assignee, status and missing information. Reviews recurring issues across orders and can turn a documented lesson into a step for future jobs. |

The intake coordinator can see the worker's update when the customer next calls. Customer IDs, work-order IDs and source links also give a future ERP or AI integration a way to map those same records.

## The company dashboard

The opening screen shows the company as a whole. Across the top, the founder sees today's visits, unassigned work and completed orders across customers. The centre shows the team calendar beside the work awaiting action. From the same screen the founder can open customer and site records, configure workflows and roles, or consult the company knowledge base. Each total opens the records behind it. The founder chooses which figures and tools to pin as the team grows.

| Part of the system | What the audience can open from the dashboard | How it connects to the rest of the company |
| --- | --- | --- |
| Company dataset | A customer profile with sites, agreements, service history and source notes | AI extracts names, sites and service terms, proposes matches and flags missing information. The founder checks each suggestion beside its source. Confirmed fields then carry into bookings and follow-ups. |
| Workflows and roles | The company's procedures for onboarding a customer, delivering a service and following up | The owner describes how the company works in ordinary language. AI drafts an ordered checklist with fields and roles. The owner edits it and can reassign steps as staff join. |
| AI tools and team operations | Intake chat, site-history lookup, unassigned orders and the crew calendar | A coordinator confirms an AI draft and chooses a crew using availability and estimated travel time. Field staff see the confirmed details and record time, materials and the outcome on the same order. |
| Reporting and company knowledge | The completion chart, the orders behind it and approved knowledge entries | The chart counts saved orders. From a delayed visit, the owner can ask AI to draft a reusable check grounded in the field note and client message. Once approved, the check appears in the next employee's workflow alongside its sources. |

For the AI moments on screen, keep the source, the suggestion and the staff member's decision visible together. For example, “Today the meeting room is occupied until 7” should produce a proposed access time on this visit. The coordinator can accept or correct it while the usual 6 p.m. agreement stays on the customer profile.

The walkthrough connects three procedures. **Customer onboarding** produces a profile with agreed terms. **Service delivery** uses that profile to schedule and complete a visit. **Follow-up and improvement** uses the outcome to record the next action and, when appropriate, update guidance for future jobs. Each procedure has its own starting point and owner.

Daily order count comes from distinct work-order IDs. Other candidate dashboard measures include payments received and distance driven, which would require dated payment entries and trip logs. For a residential repair pilot, the lookup could show a verified appliance model or materials on hand. Supplier offers are another candidate if a dated source is available. Any sample figures shown in the demo should be labeled as such.

## Choosing a service business for the pilot

The team is exploring Canadian residential services such as snow clearing, lawn care, appliance repair and plumbing. A useful pilot partner is a founder who can show us two comparable jobs and introduce us to the person who takes over a booking or goes to the site. We want to see what they have to call the founder to find out. The industry and the choice of a web, desktop or mobile interface remain open.

Commercial HVAC and office cleaning are two worked examples. The cleaning example illustrates one data decision inside the wider system. The office keeps its standing agreement while the access time changes for one visit.

### Commercial HVAC as a possible demo

These two synthetic work orders follow a commercial heating, ventilation and air conditioning (HVAC) company.

**First order.** A café reports that its air conditioning is not cooling. The dispatcher logs the site and symptom. On arrival, the technician finds three units and has to ask which one the caller meant. The technician records the omission in the visit note. The owner links a lesson to that note and adds **Confirm unit location or ID** before dispatch in the company workflow.

**Second order.** A new dispatcher follows the revised workflow and confirms that the restaurant needs the wall unit by the kitchen door serviced. The technician sees that location on the assigned order and adds the visit outcome. The owner sees the updated status. The café order still shows the original workflow and the note that prompted the change. An HVAC practitioner could help verify which details actually go missing before dispatch.

### Commercial office cleaning as a possible demo

This example follows a small cleaning company on two weekly visits to the same office. Both work orders are synthetic. The customer record lists the rooms covered by the agreement and the usual 6 p.m. start time. Each work order holds the instructions for that day's visit.

**First visit.** The client messages the owner to say the meeting rooms will be occupied until 7 p.m. The crew arrives at 6 with the usual instructions and has to call the owner. The crew lead records the delay. The owner links that note to the client's message and adds **Confirm this visit's access time before assigning the crew** to the intake workflow.

**Second visit.** A new coordinator opens the customer record, sees which rooms to clean and confirms with the client that the usual 6 p.m. start works this week. The crew lead sees the confirmed time on the assigned order and records completion there. The owner can check the outcome without calling the crew. The revised workflow carries forward, while the 7 p.m. exception stays on the first order.

## Proposed prototype architecture

| Capability | Proposed technology | Example |
| --- | --- | --- |
| Draft a company workflow | A language model API returning JSON | The owner describes a job. The model proposes ordered steps, responsible roles, fields to capture and a completion condition for each step. The team can use a model it already has access to, such as one served through [IBM watsonx.ai](https://www.ibm.com/products/watsonx-ai). |
| Edit and run the workflow | Python and Streamlit forms | The owner edits a step. The intake coordinator sees the new field on the next job, and their confirmed entry appears in the worker's view. [Streamlit forms](https://docs.streamlit.io/develop/concepts/architecture/forms) |
| Schedule a visit and track work | Python scheduling rules and a configurable owner dashboard | Use a sample crew schedule, visit duration and travel time to suggest a slot. The coordinator confirms the assignment. The owner chooses which orders to see, such as unassigned visits or visits waiting for customer confirmation. |
| Turn source material into draft records | Model extraction, Pydantic validation and user review | A customer spreadsheet and a service note can refer to the same job. The assistant proposes a match for review and leaves unknown values blank. Pydantic checks field types and constraints. [Pydantic models](https://docs.pydantic.dev/latest/concepts/models/) |
| Save progress, history and exports | Python and SQLite | Store each version of the company's workflow template separately from the jobs that use it. Each job references its template version and stores its own current step, confirmed values and source IDs. Python advances the steps, checks for duplicate imports and exports linked CSV tables. [SQLite](https://www.sqlite.org/about.html) |
| Reuse company knowledge | Knowledge notes retrievable by company and workflow step | For the demo, retrieve the visit note and client message and ask the model to draft one intake check with links to both sources. The owner reviews it before it enters the knowledge base. That generation step uses retrieval-augmented generation (RAG). [IBM on RAG](https://www.ibm.com/think/topics/retrieval-augmented-generation) |

If reviewing a handoff becomes a repeatable task for an AI agent, the team could package its instructions and checklist as an Agent Skill. If an external AI assistant needs to read the company's workflow or look up a work order, the application could expose those operations through the Model Context Protocol (MCP). [Agent Skills](https://agentskills.io/home) · [MCP](https://modelcontextprotocol.io/docs/getting-started/intro)

## Resources for the first prototype

- [ ] **People.** Invite a service-business owner to show a recent handoff they usually coordinate. Ask someone who did not design the workflow to handle intake on the second order.
- [ ] **Demo data.** Gather the source material, prepare the opening dashboard and write expected results for the two visits. [Dataset checklist](#datasets-for-the-first-prototype)
- [ ] **Development tools and model access.** Set up IBM Bob for development and a Python environment with Streamlit and Pydantic. Confirm the application can call a language model by sending a sample business description and checking the resulting workflow draft.
- [ ] **Dashboard, storage and export.** Prepare a local SQLite database for workflow versions, job records and knowledge notes. Use the sample visits to check that the number shown for a day matches the orders listed when selected. Open the CSV export in a spreadsheet and trace a note back to its source.
- [ ] **Challenge materials.** Each member needs their IBM SkillsBuild certificate before development. Keep the team details and one documented example of Bob's contribution ready for the project page, slides and narrated demo. [Submission checklist](#three-minute-demo-and-submission)

## Datasets for the first prototype

Start with one service company's records. These datasets supply context to the AI, capture the team's decisions and test the result. The proposed prototype uses an existing model. The team can prepare the inputs as CSV tables and text, then let the application write confirmed results to SQLite during the walkthrough.

| Dataset | Source and key fields | Where it is used |
| --- | --- | --- |
| Company and workflow setup | A founder's description of the business, team roles and handoffs. Record company ID, local time zone and selected dashboard tools. For each procedure, save its version, ordered steps, required fields, responsible role and completion condition. | AI drafts onboarding, service delivery and follow-up procedures. The founder edits and approves them. Each order keeps the version it started with. |
| Customers and service sites | An anonymized customer sheet and standing agreements. Give each customer and site its own ID. Keep the address or area, service scope, usual access time and source of the agreement. | AI suggests matches during import. Intake and field staff reuse confirmed site details, including for customers with several locations. |
| Source messages and notes | Requests, call notes, one-time changes and crew reports. Keep the original text, source ID, timestamp, author role and spreadsheet row or message reference. Link the source to the relevant site or visit once confirmed. | AI extracts fields from evidence and flags omissions. Staff can open the exact record behind a suggestion or lesson. |
| People, availability and travel | A staff roster, shift calendar, existing bookings and a small table of estimated travel minutes between sites. Keep worker or crew ID, role, time windows and expected service duration. | Dispatch compares possible slots against shift limits, travel and existing assignments. The selected visit appears on the crew calendar. |
| Work orders, visit results and follow-ups | Prior jobs plus records created during the demo. Keep order ID, customer and site IDs, workflow version, status, assignee, scheduled time, confirmed access time for this visit, actual start and completion, materials used, outcome, and any follow-up with its owner, due date and status. | One record follows the job through all role views. The dashboard lists today's scheduled visits, shows confirmed open orders awaiting assignment and counts distinct orders by local completion date. |
| AI drafts and review decisions | Capture the proposed value and target field, source ID, target record, review decision (accept, edit or reject), final value, reviewer and review time. Keep unresolved fields open. | The review screen can show why a time change belongs to one visit and how a staff correction reached the saved order. |
| Company knowledge | During the walkthrough, link a lesson to the order, source message and field note. Save the proposed check, approval status, approver and applicable workflow step and version. | AI drafts a check from the linked evidence. After the owner approves it, the next coordinator sees the guidance and its sources. |

**A suggested rehearsal set** is three customers, four sites, two crews and six work orders across two weeks, including two weekly visits to the same office. Prepare the crew schedules and source messages beforehand. Pick a demo date and seed the other four orders in a mix of unassigned, scheduled and completed states for the opening dashboard. Create the featured orders, staff decisions, approved lesson and revised workflow at the corresponding demo steps. Label synthetic records and anonymize records supplied by a pilot company.

**AI and dashboard checks.** Keep a small, hand-checked answer sheet separate from model inputs. For each source ID, record the expected field, value, target record and supporting passage. Include a missing address, similar customer names, a repeated import and a one-time access change. In the cleaning example, the profile keeps 6 p.m., visit one records 7 p.m., and visit two records its own confirmation. Check that duplicate imports leave counts unchanged, a conflicting slot is flagged, every chart total matches the orders it opens, and the approved check leads back to both sources. During the handoff trial, log calls to the founder and the time from intake to a usable order separately from the sample job history.

**Data for optional tools.** Add dated payments with amounts and currency for cash received, and dated trip logs with actual kilometres for distance driven. For an HVAC pilot, add site-linked equipment IDs, model and maintenance history. For inventory or supplier offers, add stock movements or dated vendor prices and their sources when those tools enter the demo.

## What we need to build

1. **Choose a pilot handoff.** Ask a founder to show how a request reaches the person who delivers the service. Choose the sector based on access to a practitioner and a repeatable handoff with an observable cost, such as repeated entry or a call back to the owner.
2. **Try the sequence on paper.** Run one job, capture a missing detail as a lesson and ask a second person to use the updated process on the next job. Prepare a small CSV with hand-checked records to test missing details, similar customer names and repeat imports.
3. **Build the smallest working flow.** Draft the owner's steps from their description. Save the original workflow, edit it and open a second work order on the revised version. Verify that progress persists when either order is reopened.
4. **Connect the roles.** Show extracted facts beside their sources. Carry confirmed intake details into the worker's assignment, save the worker's update to the same order and show its status in the owner's view. Export records and knowledge notes as CSV tables with stable IDs and field descriptions.
5. **Test the second handoff.** Check whether a new coordinator can hand over a usable order unaided and find the reason for the added step. Verify that the worker's update reaches the owner, the first order keeps its original workflow and the export traces each note to its source. With comparable jobs, count questions referred to the founder and fields entered twice, and time the handoff from intake to a work order the worker can act on. Record setup time separately and report the sample size and observed results.

## How we plan to use IBM Bob

IBM Bob is the planned **primary development tool**. The model that the finished application calls to extract records or draft a workflow will be selected using the sample jobs. The following development plan applies the SkillsBuild lesson to one feature the audience can see in the demo. [IBM SkillsBuild course](https://skills.yourlearning.ibm.com/activity/ALM-COURSE_4076311)

| Stage | How the team plans to work with Bob on a one-time change to a visit |
| --- | --- |
| Discover | Give Bob the office agreement and the message asking for 7 p.m. Ask which facts belong to the customer, which belong to this visit, and who can confirm a change. Check the answers with the person who schedules the crew. |
| Plan | Ask Bob to outline the data fields, the handoff between intake and crew, and the acceptance test. The team should agree that this week's visit shows 7 p.m. and next week's starts from the usual 6 p.m. |
| Build | Use Bob's Code mode to add the visit-specific field to the work order and show the confirmed time in both role views. Review the change and run the two-order example. |
| Test and refine | Reopen each order and check its time, source message and workflow version. If a one-time change carries into the next week, give Bob the failing example, review the fix and rerun it. |

For the project page, save the actual prompt, the code change or test Bob helped produce, the team's review and the observed result. This gives the demo narrator a specific contribution to point to on screen.

## Three-minute demo and submission

Keep company navigation visible while moving between setup, operations and review. Populate the overview with labeled sample records for several customers. Use the office visits for a brief handoff and knowledge-reuse example inside this wider tour.

| Time | Screen | What the audience learns |
| --- | --- | --- |
| 0:00–0:25 | **Company dashboard** | Open on all customers. Show who is working today, which jobs need an owner and where the founder can open records, tools, workflow settings and company knowledge. Pin the crew calendar to show how the founder can change the workspace. |
| 0:25–0:50 | **Customer onboarding and data** | Import a customer spreadsheet and a service note. Review one AI-suggested match beside its source. Save the customer and site profile and show where future visits will appear in its history. |
| 0:50–1:15 | **Workflows and roles** | Show all three procedures. The founder describes a handoff. AI drafts the steps, roles and fields. The founder moves address verification before dispatch, assigns intake to a coordinator and saves the workflow. |
| 1:15–1:50 | **Intake, scheduling and field work** | Paste a cleaning request. AI drafts the order and flags a missing detail for the coordinator to confirm. Use the site history and rule-based schedule to assign the crew. Switch to the worker's view and record the outcome on the same order. |
| 1:50–2:20 | **Management and follow-up** | Return to the company chart and open a delayed visit. Compare the crew note with the client's message, record the need to confirm access on the next visit and assign the follow-up to intake. |
| 2:20–2:45 | **Knowledge and the next job** | Show the AI-drafted check beside the two source records. The owner edits and approves it. A new coordinator sees the revised step on the next booking, while the one-time change stays on the original order. |
| 2:45–3:00 | **Company dashboard and evidence** | Zoom back out to the team's workload. In the closing frame, show one observed handoff measure with its sample size, a linked CSV export and one verified Bob-assisted change. |

**Team submission checklist**

- [ ] Each member completes the required IBM SkillsBuild learning before development and saves their certificate.
- [ ] Demonstrate a working prototype or proof of concept developed primarily with IBM Bob.
- [ ] Write the English project overview covering the track, business problem, AI approach and actual use of Bob.
- [ ] Prepare presentation slides and a narrated demo video of up to three minutes.
- [ ] Add team details and each member’s certificate to the event project page, attach the submission materials and select **Publish**.

The event platform lists **December 10, 2026 at 5:00 p.m. Toronto time** as the publishing deadline. [Challenge requirements](https://aibuilderschallenge-na.bemyapp.com/) · [Event platform and submission](https://aibuilderschallenge-na-platform.bemyapp.com/#/event)

---

## 中文项目说明

**我们想让服务型公司的老板从第一单起就搭出一套能交给团队使用的内部管理系统。** 一个人创业时，接单、干活、跟进客户可能都是老板自己做。等第一位员工来接电话，他需要能查到这个客户以前找过公司做什么，知道这次还要问什么，以及下一步交给谁。

项目目前处于概念和原型规划阶段。[公司 Dashboard 全景](#公司-dashboard-全景) · [第一版数据集清单](#第一版需要哪些数据集) · [三分钟完整演示](#三分钟完整演示) · [美国与加拿大市场数据](MARKET_DATA.md)

### 从一个人接单，到团队共用一张工单

建档时，老板可以导入已有的客户表格，补充几条历史服务记录或客户消息。AI 提取客户、地点和服务事项，标出缺项及可能重复的记录。老板对照原文确认后，系统把它们关联到客户档案。老板再描述平时怎样做事，调整助手拟出的流程，决定每一步由哪个岗位负责、要记录什么、怎样算完成。刚创业的人也可以从空档案和起步模板开始。

| 谁在用 | 同一张工单在这个岗位上起什么作用 |
| --- | --- |
| 接单人员 | 按客户编号找到历史记录，确认本次需求。已核实的信息随工单交给执行人员。 |
| 服务执行人员 | 打开分配给自己的任务，看到客户的具体要求和相关历史。完工或遇到例外时，直接把结果写回工单。 |
| 老板或主管 | 在管理页看到负责人、进度和待协调事项。反复出现的遗漏可以追溯到原始记录，老板据此调整流程，交给下一位员工使用。 |

公司可以从同一个人承担这三个岗位开始，日后再分别交给不同员工或部门。工单保存本次业务的事实，知识库保存团队确认过的经验及其依据。以后接入 ERP 或其他 AI 工具时，客户编号、工单编号和字段说明可用来对应不同系统中的记录。

### 公司 Dashboard 全景

第一屏打开整家公司的工作台。顶部显示所有客户今天的预约、待派工单和完工单量，中间并排放团队日程和待办事项。老板在同一屏可以进入客户与地点档案、配置流程与岗位、查看公司知识库。点一个数字就能看到对应的业务明细。老板可以按团队规模选择首页显示哪些指标和工具。

| 系统组成 | 从首页能打开什么 | 怎样和其他部分配合 |
| --- | --- | --- |
| 公司数据集 | 客户、服务地点、长期约定、历史工单和来源记录 | AI 从表格和消息中提取客户、地点和服务约定，提示可能重复的记录和缺项。老板对照原文确认，接单、上门和回访的人就能沿用这些字段。 |
| 工作流程与岗位 | 客户建档、服务交付、完工跟进等公司流程 | 老板用自己的话描述平时怎样做事。AI 据此拟出步骤顺序、必填字段和负责岗位，老板可以调整并保存。刚创业时自己兼任，招人后把具体步骤交给员工。 |
| AI 工具与团队作业 | 接单对话框、现场资料查询、待派列表、班组日程 | 接单员确认 AI 拟出的工单，按员工空档和预计路程安排上门。执行人员看到已核实的要求，在原单回填工时、耗材和结果。 |
| 经营报表与公司知识库 | 完工趋势、图表背后的工单、已经确认的经验 | 完工图表按已保存的工单统计。老板从一次延误查回现场记录和客户原话，请 AI 据此起草一条检查项。老板批准后，新员工在相应步骤就能看到提醒及其来源。 |

演示 AI 时，把原始资料、AI 建议和员工的决定放在同一屏。例如，客户说“今天会议室七点才空出来”，AI 建议把七点填入本次工单的进场时间。接单员可以接受或修正，客户档案里长期约定的六点仍然保留。

演示串起三套有各自起点和负责人的流程。**客户建档**产出经确认的服务档案。**服务交付**调用档案，完成接单、排班和上门服务。**完工跟进与改进**根据服务结果安排下一步，需要时由老板更新规则，让后续业务用到这次经验。

每日单量按不同工单编号计数。当日实收和行驶里程是候选指标，前者要有带日期的收款记录，后者要有实际行程记录。若试点改用住宅维修，查询按钮可以调出已核实的设备型号或现有耗材。供应商优惠也是候选功能，需要标明来源和日期。演示使用的样例数字标注为模拟数据。

### 怎样选择试点行业

团队正在考虑加拿大住宅上门服务，例如除雪、庭院养护、家电维修和水管维修。选择时，先找一位能拿出两笔同类业务、也愿意让我们跟接单员或上门师傅聊一聊的老板。观察员工在哪一步需要打电话问老板，比单凭行业名称更容易判断这个工具能帮上什么忙。试点行业和最终采用网页、桌面端还是移动端，都有待这次走访确认。

商用暖通和办公室保洁也保留为候选。保洁案例用来解释系统里一个具体的数据处理问题。同一个客户连续两周接受服务，长期约定应当沿用，临时改约只记在当天的工单上。

#### 候选演示案例 · HVAC 服务公司

下面用两张模拟工单说明小型商用暖通空调（HVAC）公司的交接过程。

**第一单 · 咖啡店。** 店员报修“空调不制冷”。师傅到场发现有三台空调，当班店员说不清是哪台。师傅把经过记入工单，老板在管理页看到这次遗漏，把经验连同现场记录存入知识库，并在派工前加入“确认设备位置或编号”。

**第二单 · 餐厅。** 新调度员按更新后的流程向客户确认，记下“后厨门口的壁挂机”。师傅打开分配给自己的工单就能看到位置，服务后回填结果。老板从同一张工单看到进度和结果，也能查到当初为什么改流程。第一单仍保留当时的记录和流程版本。

#### 候选演示案例 · 商用办公室保洁公司

这个案例用两张模拟工单，跟随一家小型保洁公司连续两周服务同一间办公室。客户档案里存着约定的清洁区域和通常进场的时间（晚上六点），每次服务的临时安排记在当次工单上。

**第一次服务。** 客户发消息告诉老板，当晚会议室要用到七点。班组仍按原安排六点到场，只好打电话向老板确认。班组长把延误记入工单。老板将现场记录与客户原话关联起来，在接单流程里加入“排班前确认本次进场时间”这一步。

**第二次服务。** 新接单员打开客户档案，能看到要清洁哪些区域。按新增步骤核实后，客户确认本周六点可以进场。班组长在分配给自己的工单上看到时间，完工后在原单回填。老板打开管理页就能看到结果，省去一次电话跟进。团队沿用了上周的经验，而临时改到七点的安排只保留在第一张工单里。

### 原型技术方案

| 要实现的能力 | 拟用技术 | 如何使用 |
| --- | --- | --- |
| 根据公司做法拟出流程 | 大语言模型 API，以 JSON 返回草稿 | 模型提出步骤、负责岗位、要填的字段和完成条件，老板调整后保存。运行时模型依团队的访问权限和样例测试结果选定，IBM watsonx.ai 是候选平台之一。[IBM watsonx.ai](https://www.ibm.com/products/watsonx-ai) |
| 编辑流程并按岗位执行 | Python 和 Streamlit 表单 | 接单、执行和管理视图共用同一工单编号。执行人员回填结果后，管理页即可显示新的状态。[Streamlit 表单文档](https://docs.streamlit.io/develop/concepts/architecture/forms) |
| 排班派工和跟进进度 | Python 排班规则和可配置的管理页 | 用样例班表、预计服务时长和路程时间找出可用时段，由接单员确认派工。老板可选择查看待分派的工单，或仍需客户确认的服务。 |
| 从旧资料和新消息提取记录 | 模型提取、Pydantic 校验、用户确认 | 从表格或消息提取客户和服务事项。缺少的信息留空，名称相近的客户由用户核实后归档。[Pydantic 文档](https://docs.pydantic.dev/latest/concepts/models/) |
| 保存客户历史、进度和导出数据 | Python 和 SQLite | 每张工单关联客户、流程版本、负责人、当前步骤和来源。CSV 导出附上固定编号和字段说明，便于在其他工具中还原关联。[SQLite 说明](https://www.sqlite.org/about.html) |
| 让经验跟着工作走 | 按公司和流程步骤检索知识条目 | 演示时检索本次现场记录和客户消息，让模型据此起草一条接单检查项并附上两个来源。老板确认后再写入知识库。这一步用到检索增强生成（RAG）。[IBM 对 RAG 的说明](https://www.ibm.com/think/topics/retrieval-augmented-generation) |

未来可以把成熟做法封装成 Agent Skill，供 AI 助手重复执行。如果外部 AI 需要查询公司流程或工单，可以考虑通过 MCP 提供接口。[Agent Skills 说明](https://agentskills.io/home) · [MCP 说明](https://modelcontextprotocol.io/docs/getting-started/intro)

### 第一版要准备哪些资源

- [ ] **参与者。** 邀请一位服务公司的老板和实际接手工作的人复盘近期业务，再让未参与流程设计的人试办第二单。
- [ ] **演示数据。** 收集原始资料，准备首页要显示的业务记录，写好两次服务各自的预期结果。[第一版数据集清单](#第一版需要哪些数据集)
- [ ] **开发工具和模型访问权限。** 准备 IBM Bob 和装有 Streamlit、Pydantic 的 Python 环境。用应用实际调用一次语言模型，输入一段业务描述，确认能拿到流程草稿。
- [ ] **工作台、存储和导出。** 用本地 SQLite 保存流程版本、工单和知识条目。拿样例工单核对图表上的单量和点击后列出的明细。用电子表格打开导出的 CSV，确认能从知识条目追溯到原始记录。
- [ ] **参赛材料。** 每位成员在开发前完成 IBM SkillsBuild 课程并保存证书。备好团队信息，开发时留下一例可核实的 Bob 使用记录，供项目页、幻灯片和带旁白的演示使用。[比赛交付清单](#比赛交付)

### 第一版需要哪些数据集

先准备一家服务公司的资料。第一版使用已有模型，这些数据用来给 AI 提供业务依据、记录员工的决定、检验运行结果。输入资料可以先整理成 CSV 和文本，走查时由应用将确认后的结果写入 SQLite。

| 数据集 | 去哪里拿、要留哪些字段 | 用在哪个画面或流程 |
| --- | --- | --- |
| 公司与流程配置 | 请老板口述业务、岗位和交接方式。记录公司编号、当地时区、首页选用的工具。每套流程保存版本、步骤顺序、必填字段、负责岗位和完成条件。 | AI 根据口述拟出建档、服务交付和完工跟进流程，老板修改后启用。每张工单保留开单时的流程版本。 |
| 客户与服务地点 | 从脱敏客户表和长期服务约定中整理。客户与地点分别编号，保存地址或区域、服务范围、通常进场时间及约定来源。 | 导入时让 AI 建议匹配，接单员核实后供班组复用。同一客户有多个地点时，各处约定可以不同。 |
| 原始消息与服务笔记 | 收集客户请求、通话笔记、临时改约消息和班组现场记录。保留原文、来源编号、时间、记录人岗位和表格行号或消息编号。核实后关联到具体地点或工单。 | AI 据此提取字段、标出缺项。员工可以点回原文，判断一条建议或经验有没有依据。 |
| 人员、班表与路程 | 从员工名册、排班表和已有预约中取数。准备人员或班组编号、岗位、可工作时段、预计服务时长，以及地点之间的预计路程分钟数。 | 排班时根据班次、已接任务和路程找出可用时段。接单员确认后，工单进入相应班组的日程。 |
| 工单、执行结果与跟进 | 准备部分历史工单，其余在演示中产生。保留工单、客户和地点编号、流程版本、状态、负责人、预约时间、本次确认的进场时间、实际开工及完工时间、耗材、结果，以及跟进事项的负责人、期限和状态。 | 接单、班组和老板共用同一张工单。首页按预约日期列出今日服务，列出已确认但仍待分派的工单，按当地完工日期和不同工单编号统计完工量。 |
| AI 草稿与人工复核记录 | 操作时保存 AI 建议填入的字段和值、来源编号、目标档案或工单、员工的决定（接受、修改或拒绝）、最终值、复核人和时间。缺项保留为待核实。 | 在复核画面上能看见，AI 为什么把改约识别为本次服务的要求，以及员工修正后哪个字段发生了变化。 |
| 公司知识库 | 复盘时把经验关联到工单、客户原话和现场记录。保存建议的检查项、审批状态、批准人、适用的流程步骤和版本。 | AI 根据证据起草检查项。老板批准后，新接单员在相应步骤看到提醒，也能查到来源。 |

**建议的排练规模**是 3 位客户、4 个服务地点、2 个班组、跨两周共 6 张工单，其中包括同一办公室的两次服务。先选定演示日期，备好班表和原始消息，用其余 4 张背景工单呈现待派、已排班和已完工的状态。两张主案例工单、复核决定、获批的经验及新版流程，在演示走到对应步骤时产生。模拟资料标明来源，试点公司提供的资料先脱敏。

**AI 和 Dashboard 怎样验收。** 团队单独保存一份人工核对表，按来源编号写出预期字段、值、应写入哪条记录及对应原句，测试时仅把原始资料交给模型。样例覆盖地址缺失、客户名称相近、重复导入和单次改约。用保洁案例核对时，客户档案仍是通常的六点，第一单记七点，第二单保存重新确认的时间。再检查重复导入是否增加单量、排班冲突能否被发现、图表总数是否等于明细工单数、获批检查项能否追溯到两份原始资料。试办交接时单独记录实际找老板确认的次数，以及从接单到工单可用的耗时。

**按展示功能增补的数据。** 展示实收需要带日期、金额和币种的收款记录。展示实际里程需要带日期和实驶公里数的行程记录。若选暖通维修，可增加关联到地点的设备编号、型号和维保历史。若展示耗材库存或供应商优惠，再补出入库记录或有日期和来源的供应商报价。

### 团队要完成的工作

1. **观察老板怎样交出工作。** 请老板和接手的人用原来的工具走一遍，从客户提出需求到同事能开工。记录哪些信息要重复填写、什么时候需要找老板补问。据此选出演示行业和具体场景。
2. **用两单验证交接。** 用已有资料建档，在第一单里记录一次真实或模拟的遗漏。老板从这次经验出发改一个步骤，请另一人按新版流程完成第二单。
3. **做出可操作的原型。** 先让老板确认导入的客户档案、修改流程。再打通接单人员创建工单、执行人员接手并回填、老板查看进度的三个岗位视图。检查重新打开工单后，负责人、步骤和结果是否准确。
4. **核实数据能否复用。** 用名称相近的客户和重复导入的消息检查归属与记录数。打开导出的 CSV，按编号从第二单找到该客户的记录，并从知识条目找到第一单的来源。

**验收时看三件事**

| 能力 | 通过条件 |
| --- | --- |
| 老板能把工作交出去 | 新员工能沿用已有客户资料和新版流程，完成第二单需要的交接。历史工单保留原版本。 |
| 不同岗位能看到同一笔业务的进展 | 执行人员能从工单取得开工所需信息并回填结果。老板能指出这单由谁负责、是否完成、有什么需要介入。 |
| 公司留得住数据和经验 | 新员工能从当前步骤找到经验及其依据，导出后也能按编号追溯原始记录。 |

首次配置耗时单独记录。用两笔相近业务对照原来的做法，记录新人问老板几次、同一信息录入几次、从接单到执行人员拿到可开工的工单要多久。演示中报告实际人数和观察结果。

### 团队怎样用 IBM Bob 开发

团队计划以 **IBM Bob 为主要开发工具**。产品运行时用来提取信息、拟定流程的模型，则用样例工单测试后选定。下面用“客户临时改了一次进场时间”演示怎样把 SkillsBuild 课程里的开发方法用到一个具体功能上。[IBM SkillsBuild 课程](https://skills.yourlearning.ibm.com/activity/ALM-COURSE_4076311)

| 开发阶段 | 团队和 Bob 一起做什么 |
| --- | --- |
| 理解需求 | 把办公室的长期约定和“今天改到晚上七点”的消息交给 Bob，梳理哪些信息属于客户档案、哪些只属于本次工单、谁能确认变更，再和实际排班的人核实。 |
| 规划 | 请 Bob 列出字段、接单员与班组之间的交接，以及验收方法。团队先写下预期结果。本周工单显示七点，下周开单时仍从通常的六点开始。 |
| 实现 | 用 Bob 的 Code 模式在工单上增加“本次确认的进场时间”，让接单员和班组都能看到。团队审查改动，用两张样例工单运行一次。 |
| 测试和改进 | 重新打开两张工单，核对时间、来源消息和流程版本。如果第二周也变成七点，把失败样例交给 Bob，团队核查修正后再跑一次。 |

开发时保留真实的提问、Bob 协助修改的代码或测试、团队的审查记录和实际运行结果。录制时可以直接指着这个功能，说明 Bob 参与了哪一步。

### 三分钟完整演示

演示按「公司全貌 → 配置系统 → 团队运行 → 经营复盘」展开。各个画面保留公司导航。首页用多位模拟客户的记录展示整体经营情况，办公室保洁的两次服务用来说明跨岗位交接和经验复用。

| 时间 | 画面 | 想让观众看到什么 |
| --- | --- | --- |
| 0:00–0:25 | **公司 Dashboard** | 从所有客户的总览开始。指出今天谁在出勤、哪些业务还没人接，以及客户档案、工具、流程设置和知识库的入口。老板把班组日程固定到首页，展示工作台可以自行配置。 |
| 0:25–0:50 | **客户建档与数据集** | 导入客户表和服务笔记，对照来源确认 AI 提议的一条匹配记录。保存客户和地点档案，指出以后每次服务会记在这位客户的哪一栏。 |
| 0:50–1:15 | **公司流程与岗位** | 同屏展示三套流程。老板用自己的话描述一次交接，AI 拟出步骤、岗位和字段。老板将“核对服务地址”移到派工前，把接单交给协调员，保存为公司流程。 |
| 1:15–1:50 | **接单、排班与现场执行** | 粘贴一条保洁请求，展示 AI 拟出的工单和标出的缺项。接单员核实后，查看现场资料和按排班规则算出的可用时段，确认派工。切到班组视图，在同一张工单上回填结果。 |
| 1:50–2:20 | **经营报表与完工跟进** | 回到全公司的完工图表，点开一张有延误记录的工单。对照班组记录和客户消息，将“下次上门前确认进场时间”记为跟进事项，交给接单员。 |
| 2:20–2:45 | **知识库与下一单** | 并排显示现场记录、客户原话和 AI 据此起草的检查项。老板修改、批准后，新接单员在下一笔预约里就能看到新步骤。上次临时改约的时间仍保留在原单。 |
| 2:45–3:00 | **回到公司全景** | 首页再次显示整个团队的工作量。收尾画面给出一项实测交接指标及样本数、一份能按编号追溯的 CSV 导出，以及 Bob 实际参与的一处开发改动。 |

### 比赛交付

每位成员在开发前完成指定的 IBM SkillsBuild 课程并保存证书。团队需交付可运行的原型或概念验证、英文项目说明、带旁白的三分钟演示和幻灯片。英文说明交代所选赛道、业务问题、AI 的用途和 Bob 的实际贡献。成员信息、证书和项目材料备齐后，在活动项目页点击 **Publish**。官方公布的截止时间为多伦多时间 2026 年 12 月 10 日下午 5 点。[官方提交说明](https://aibuilderschallenge-na.bemyapp.com/) · [参赛平台](https://aibuilderschallenge-na-platform.bemyapp.com/#/event)
