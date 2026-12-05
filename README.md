# AI Startup Assistant for Service Businesses

**IBM AI Builders Challenge – North America · AI for Business**  
**Project stage:** Concept and prototype plan

**We want to help service-business founders manage work from their first customer through their first hires.** A solo founder can answer a call and deliver the service from memory. When someone else starts taking calls, a spreadsheet of customer names tells the new hire little about past work, what to ask or what a colleague needs before starting the job. The proposed assistant brings these records and procedures together so a founder can delegate work and still see how it is progressing.

At setup, the founder imports any existing customer spreadsheets and past service notes. AI proposes customer and job records for review against their sources. The founder also describes how a job moves from intake to delivery, or starts from a template. They can add, remove or reorder steps, choose what to capture and assign each step to a role. Confirmed job details build the company's dataset. Lessons the founder approves go into its knowledge base with the records that explain them.

[中文项目说明](#中文项目说明)

## How a founder hands work to a team

The founder may initially fill every role. As people join, each person works from a different view of the same customer history and work order.

| Role | What they see and do |
| --- | --- |
| Intake coordinator | Looks up the customer's history, confirms the new request and passes a work order with the agreed details to the person doing the job. |
| Service worker | Opens the assigned order, checks the details already confirmed at intake and records the outcome or a follow-up on that same order. |
| Owner or manager | Sees the current assignee, status and missing information. Reviews recurring issues across orders and can turn a documented lesson into a step for future jobs. |

The intake coordinator can see the worker's update when the customer next calls. Customer IDs, work-order IDs and source links also give a future ERP or AI integration a way to map those same records.

## Commercial HVAC as a possible demo

The team will choose the demo industry after a founder walkthrough. One candidate is a commercial heating, ventilation and air conditioning (HVAC) company. The two work orders below are synthetic.

**First order.** A café reports that its air conditioning is not cooling. The dispatcher logs the site and symptom. On arrival, the technician finds three units and has to ask which one the caller meant. The technician records the omission in the visit note. The owner links a lesson to that note and adds **Confirm unit location or ID** before dispatch in the company workflow.

**Second order.** A new dispatcher follows the revised workflow and confirms that the restaurant needs the wall unit by the kitchen door serviced. The technician sees that location on the assigned order and adds the visit outcome. The owner sees the updated status. The café order still shows the original workflow and the note that prompted the change. An HVAC practitioner could help verify which details actually go missing before dispatch.

## Commercial office cleaning as a possible demo

This example follows a small cleaning company on two weekly visits to the same office. Both work orders are synthetic. The customer record lists the rooms covered by the agreement and the usual 6 p.m. start time. Each work order holds the instructions for that day's visit.

**First visit.** The client messages the owner to say the meeting rooms will be occupied until 7 p.m. The crew arrives at 6 with the usual instructions and has to call the owner. The crew lead records the delay. The owner links that note to the client's message and adds **Confirm this visit's access time before assigning the crew** to the intake workflow.

**Second visit.** A new coordinator opens the customer record, sees which rooms to clean and confirms with the client that the usual 6 p.m. start works this week. The crew lead sees the confirmed time on the assigned order and records completion there. The owner can check the outcome without calling the crew. The revised workflow carries forward, while the 7 p.m. exception stays on the first order.

## Proposed prototype architecture

| Capability | Proposed technology | Example |
| --- | --- | --- |
| Draft a company workflow | A language model API returning JSON | The owner describes a job. The model proposes ordered steps, responsible roles, fields to capture and a completion condition for each step. The team can use a model it already has access to, such as one served through [IBM watsonx.ai](https://www.ibm.com/products/watsonx-ai). |
| Edit and run the workflow | Python and Streamlit forms | The owner edits a step. The intake coordinator sees the new field on the next job, and their confirmed entry appears in the worker's view. [Streamlit forms](https://docs.streamlit.io/develop/concepts/architecture/forms) |
| Turn source material into draft records | Model extraction, Pydantic validation and user review | A customer spreadsheet and a service note can refer to the same job. The assistant proposes a match for review and leaves unknown values blank. Pydantic checks field types and constraints. [Pydantic models](https://docs.pydantic.dev/latest/concepts/models/) |
| Save progress, history and exports | Python and SQLite | Store each version of the company's workflow template separately from the jobs that use it. Each job references its template version and stores its own current step, confirmed values and source IDs. Python advances the steps, checks for duplicate imports and exports linked CSV tables. [SQLite](https://www.sqlite.org/about.html) |
| Reuse company knowledge | Knowledge notes retrievable by company and workflow step | A new hire can see why the team asks for a particular detail at intake. If the team wants AI to draft a handoff checklist, retrieve relevant notes and pass them to the model as evidence. That generation step uses retrieval-augmented generation (RAG). [IBM on RAG](https://www.ibm.com/think/topics/retrieval-augmented-generation) |

If reviewing a handoff becomes a repeatable task for an AI agent, the team could package its instructions and checklist as an Agent Skill. If an external AI assistant needs to read the company's workflow or look up a work order, the application could expose those operations through the Model Context Protocol (MCP). [Agent Skills](https://agentskills.io/home) · [MCP](https://modelcontextprotocol.io/docs/getting-started/intro)

## Resources for the first prototype

- [ ] **People.** Invite a service-business owner to show a recent handoff they usually coordinate. Ask someone who did not design the workflow to handle intake on the second order.
- [ ] **Two sample work orders.** Prepare anonymized or synthetic customer records, a request, a worker's service note and a second request. Document a detail missing from the first handoff and identify the source that can confirm it on the next order.
- [ ] **Development tools and model access.** Set up IBM Bob for development and a Python environment with Streamlit and Pydantic. Confirm the application can call a language model by sending a sample business description and checking the resulting workflow draft.
- [ ] **Storage and export.** Prepare a local SQLite database for workflow versions, job records and knowledge notes. Have a spreadsheet application available to open the CSV export and trace a note back to its source.
- [ ] **Challenge materials.** Each member needs their IBM SkillsBuild certificate before development. Keep the team details and one documented example of Bob's contribution ready for the project page, slides and narrated demo. [Submission checklist](#three-minute-demo-and-submission)

## What we need to build

1. **Choose a pilot handoff.** Ask a founder to show how a request reaches the person who delivers the service. Choose the sector based on access to a practitioner and a repeatable handoff with an observable cost, such as repeated entry or a call back to the owner.
2. **Try the sequence on paper.** Run one job, capture a missing detail as a lesson and ask a second person to use the updated process on the next job. Prepare a small CSV with hand-checked records to test missing details, similar customer names and repeat imports.
3. **Build the smallest working flow.** Draft the owner's steps from their description. Save the original workflow, edit it and open a second work order on the revised version. Verify that progress persists when either order is reopened.
4. **Connect the roles.** Show extracted facts beside their sources. Carry confirmed intake details into the worker's assignment, save the worker's update to the same order and show its status in the owner's view. Export records and knowledge notes as CSV tables with stable IDs and field descriptions.
5. **Test the second handoff.** Check whether a new coordinator can hand over a usable order unaided and find the reason for the added step. Verify that the worker's update reaches the owner, the first order keeps its original workflow and the export traces each note to its source. With comparable jobs, count questions referred to the founder and fields entered twice, and time the handoff from intake to a work order the worker can act on. Record setup time separately and report the sample size and observed results.

## How we plan to use IBM Bob

IBM Bob will be the **primary development tool** for the prototype. We plan to use it to implement the setup and review screens, connect the application to the model API and SQLite, and write regression tests for missing information, corrections and repeated imports. The team will select a runtime model after testing workflow drafts and field extraction on the sample jobs.

During development, keep a short record of one Bob-assisted change: the task given to Bob, the code or test it helped produce, what the team reviewed or corrected, and the verified outcome. Use this evidence when describing Bob’s actual contribution on the project page.

## Three-minute demo and submission

| Time | What to show |
| --- | --- |
| 0:00–0:30 | The founder imports existing records, reviews a proposed customer match and confirms the initial workflow. |
| 0:30–1:05 | Open the first work order and the worker's note about a detail they had to ask for again. |
| 1:05–1:45 | Save the lesson with its source. The owner adds a step to capture that detail earlier and assigns it to intake. |
| 1:45–3:00 | Follow the second order from a new coordinator to the worker. The worker records the outcome and the owner sees the update. Show one measured handoff result, a traceable export and a verified contribution from IBM Bob. |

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

### 从一个人接单，到团队共用一张工单

建档时，老板可以导入已有的客户表格，补充几条历史服务记录或客户消息。AI 提取客户、地点和服务事项，标出缺项及可能重复的记录。老板对照原文确认后，系统把它们关联到客户档案。老板再描述平时怎样做事，调整助手拟出的流程，决定每一步由哪个岗位负责、要记录什么、怎样算完成。刚创业的人也可以从空档案和起步模板开始。

| 谁在用 | 同一张工单在这个岗位上起什么作用 |
| --- | --- |
| 接单人员 | 按客户编号找到历史记录，确认本次需求。已核实的信息随工单交给执行人员。 |
| 服务执行人员 | 打开分配给自己的任务，看到客户的具体要求和相关历史。完工或遇到例外时，直接把结果写回工单。 |
| 老板或主管 | 在管理页看到负责人、进度和待协调事项。反复出现的遗漏可以追溯到原始记录，老板据此调整流程，交给下一位员工使用。 |

公司可以从同一个人承担这三个岗位开始，日后再分别交给不同员工或部门。工单保存本次业务的事实，知识库保存团队确认过的经验及其依据。以后接入 ERP 或其他 AI 工具时，客户编号、工单编号和字段说明可用来对应不同系统中的记录。

### 候选演示案例 · HVAC 服务公司

行业选择取决于哪家公司能提供两笔可比的业务，并让团队观察一次真实交接。暖通空调（HVAC）是一个候选，下面两张工单均为模拟数据。

**第一单 · 咖啡店。** 店员报修“空调不制冷”。师傅到场发现有三台空调，当班店员说不清是哪台。师傅把经过记入工单，老板在管理页看到这次遗漏，把经验连同现场记录存入知识库，并在派工前加入“确认设备位置或编号”。

**第二单 · 餐厅。** 新调度员按更新后的流程向客户确认，记下“后厨门口的壁挂机”。师傅打开分配给自己的工单就能看到位置，服务后回填结果。老板从同一张工单看到进度和结果，也能查到当初为什么改流程。第一单仍保留当时的记录和流程版本。

### 候选演示案例 · 商用办公室保洁公司

这个案例用两张模拟工单，跟随一家小型保洁公司连续两周服务同一间办公室。客户档案里存着约定的清洁区域和通常进场的时间（晚上六点），每次服务的临时安排记在当次工单上。

**第一次服务。** 客户发消息告诉老板，当晚会议室要用到七点。班组仍按原安排六点到场，只好打电话向老板确认。班组长把延误记入工单。老板将现场记录与客户原话关联起来，在接单流程里加入“排班前确认本次进场时间”这一步。

**第二次服务。** 新接单员打开客户档案，能看到要清洁哪些区域。按新增步骤核实后，客户确认本周六点可以进场。班组长在分配给自己的工单上看到时间，完工后在原单回填。老板打开管理页就能看到结果，省去一次电话跟进。团队沿用了上周的经验，而临时改到七点的安排只保留在第一张工单里。

### 原型技术方案

| 要实现的能力 | 拟用技术 | 如何使用 |
| --- | --- | --- |
| 根据公司做法拟出流程 | 大语言模型 API，以 JSON 返回草稿 | 模型提出步骤、负责岗位、要填的字段和完成条件，老板调整后保存。运行时模型依团队的访问权限和样例测试结果选定，IBM watsonx.ai 是候选平台之一。[IBM watsonx.ai](https://www.ibm.com/products/watsonx-ai) |
| 编辑流程并按岗位执行 | Python 和 Streamlit 表单 | 接单、执行和管理视图共用同一工单编号。执行人员回填结果后，管理页即可显示新的状态。[Streamlit 表单文档](https://docs.streamlit.io/develop/concepts/architecture/forms) |
| 从旧资料和新消息提取记录 | 模型提取、Pydantic 校验、用户确认 | 从表格或消息提取客户和服务事项。缺少的信息留空，名称相近的客户由用户核实后归档。[Pydantic 文档](https://docs.pydantic.dev/latest/concepts/models/) |
| 保存客户历史、进度和导出数据 | Python 和 SQLite | 每张工单关联客户、流程版本、负责人、当前步骤和来源。CSV 导出附上固定编号和字段说明，便于在其他工具中还原关联。[SQLite 说明](https://www.sqlite.org/about.html) |
| 让经验跟着工作走 | 按公司和流程步骤检索知识条目 | 新员工可以查看某一步的提醒和原始记录。需要 AI 起草检查表时，把检索到的经验交给模型作为依据，这一步用到检索增强生成（RAG）。[IBM 对 RAG 的说明](https://www.ibm.com/think/topics/retrieval-augmented-generation) |

未来可以把成熟做法封装成 Agent Skill，供 AI 助手重复执行。如果外部 AI 需要查询公司流程或工单，可以考虑通过 MCP 提供接口。[Agent Skills 说明](https://agentskills.io/home) · [MCP 说明](https://modelcontextprotocol.io/docs/getting-started/intro)

### 第一版要准备哪些资源

- [ ] **参与者。** 邀请一位服务公司的老板和实际接手工作的人复盘近期业务，再让未参与流程设计的人试办第二单。
- [ ] **两套业务样例。** 从选定行业准备一份脱敏或模拟的客户表，以及两笔同类业务的客户消息、交接记录和完成记录。预先标明一项长期有效的客户要求、一项每单都要核实的信息，以及各自的来源。
- [ ] **开发工具和模型访问权限。** 准备 IBM Bob 和装有 Streamlit、Pydantic 的 Python 环境。用应用实际调用一次语言模型，输入一段业务描述，确认能拿到流程草稿。
- [ ] **存储和导出工具。** 准备本地 SQLite 数据库，保存流程版本、工单和知识条目。准备一个能打开 CSV 的电子表格工具，用来核对导出的经验能否追溯到原始记录。
- [ ] **参赛材料。** 每位成员在开发前完成 IBM SkillsBuild 课程并保存证书。备好团队信息，开发时留下一例可核实的 Bob 使用记录，供项目页、幻灯片和带旁白的演示使用。[比赛交付清单](#比赛交付)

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

团队计划以 **IBM Bob 为主要开发工具**，用它实现界面、接入模型和 SQLite，并为信息缺失、人工修正和重复导入编写测试。产品运行时调用的模型将在样例业务上试过流程生成和字段提取后选定。开发时保留一个可复查的 Bob 使用实例，记录任务、产出、团队修正和验证结果。

### 比赛交付

每位成员先完成指定的 IBM SkillsBuild 课程并保存证书。团队需要交付可运行的原型、英文项目说明、带旁白的三分钟演示和幻灯片，在活动项目页填写成员信息、附上每位成员的证书并点击 **Publish**。演示从老板导入已有资料开始，跟随一张工单切换接单、执行和管理视图，再用第二单展示新员工如何沿用改进后的流程。结尾展示一项实测结果、可追溯的导出记录和 Bob 的实际贡献。[官方提交说明](https://aibuilderschallenge-na.bemyapp.com/) · [参赛平台](https://aibuilderschallenge-na.bemyapp.com/#/event)
