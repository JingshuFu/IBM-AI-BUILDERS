# AI Startup Assistant for Service Businesses

**IBM AI Builders Challenge – North America · AI for Business**  
**Project stage:** Concept and prototype plan

We want to help founders answer a question that comes before most business dashboards: **“What should I start recording today so I can make a better decision next week?”**

A new service business can have a quote in one file, a client’s change request in a message, and hours worked in someone’s notes. Each tells part of the story. Our proposed AI assistant guides a founder through setting up their first records, connects new information to the right client and engagement, and asks for missing facts when they matter. As the business grows, the same records can support pricing, workload planning and handoffs.

[中文项目说明](#中文项目说明)

## Who we are building for

Our first users are founders and small teams starting a **service business**. They sell time, expertise or work delivered to clients. Some charge a fixed fee, others bill by the hour or on a recurring basis. The assistant should learn how a founder works before suggesting what to track. The prototype will use a generic client engagement so the team can test the workflow across service industries.

## The first experience we want to build

| Moment | What the founder does | What the assistant should deliver |
| --- | --- | --- |
| Day one | Describes the service, how clients pay and one question they want to answer. | Proposes a short list of fields to track, explains why each matters and lets the founder edit it. |
| First engagement | Pastes a client message or imports a CSV of work records. | Drafts a record for the relevant client and engagement. Shows the source beside each proposed value for review. |
| First decision | Asks whether the work is still within the original estimate. | Compares confirmed figures, asks one focused question if a required value is missing, and shows the calculation. |
| Next visit | Reopens the engagement or hands it to a teammate. | Retrieves the last confirmed record, the outstanding question and the source of the latest change. |

**A simple test case.** A founder quotes 12 hours for an engagement. The time log shows 9 hours worked. The client asks for an additional revision. The assistant should surface the request and ask how much work remains. If the founder estimates 5 more hours in total, the projected effort is **14 hours, 2 above the original estimate**. The answer should identify the 9 hours as recorded and the 5 as estimated. The founder can then discuss scope, timing or price with the client. This is a proposed demo using synthetic data.

## What we need to build

1. **Validate the problem.** Ask service-business founders to walk through their first engagement. Find out which missing record later cost them time or led to a poor decision. Select one recurring question and document how a founder answers it today.
2. **Prepare the data.** Start with a business profile, client, engagement, quote, time entry and source note. Give each item an identifier. Prepare synthetic messages and a CSV with a hand-checked expected result. Include a missing value, two similarly named clients and a repeated import.
3. **Build three screens.** A guided setup, an inbox for reviewing proposed records, and an engagement view for questions and answers. Let founders correct values and reopen the saved record in a later session.
4. **Implement the AI and the application logic.** Use a language model to interpret the founder’s goal, propose fields, extract facts and formulate a follow-up question. Use application code to validate units, detect duplicate inputs, persist confirmed records and calculate totals. Show the source and confirmation status of each fact used in an answer.
5. **Evaluate the workflow.** Compare manual entry with the prototype on the same task. Record completion time, fields extracted correctly, missing facts caught and agreement with the hand-calculated answer. Report the sample size and observed results when testing is complete.

## How we plan to use IBM Bob

IBM Bob will be the **primary development tool** for the prototype. We plan to use it to implement the setup and review screens, connect the model to the records database, and write regression tests for missing information, corrections and repeated imports. The application’s runtime model and storage technology are still to be selected.

During development, keep a short record of one Bob-assisted change: the task given to Bob, the code or test it helped produce, what the team reviewed or corrected, and the verified outcome. Use this evidence when describing Bob’s actual contribution on the project page.

## Three-minute demo and submission

| Time | What to show |
| --- | --- |
| 0:00–0:30 | Introduce the founder and the decision they struggle to make. |
| 0:30–1:15 | Set up the business and review a record extracted from a client message. |
| 1:15–2:15 | Ask the business question, resolve the missing estimate and inspect the calculation and its sources. |
| 2:15–3:00 | Reopen the saved result. Show one measured outcome and one verified contribution from IBM Bob. |

**Team submission checklist**

- [ ] Each member completes the required IBM SkillsBuild learning before development and saves their certificate.
- [ ] Demonstrate a working prototype or proof of concept developed primarily with IBM Bob.
- [ ] Write the English project overview covering the track, business problem, AI approach and actual use of Bob.
- [ ] Prepare presentation slides and a narrated demo video of up to three minutes.
- [ ] Add team details and each member’s certificate to the event project page, attach the submission materials and select **Publish**.

The event platform lists **December 10, 2026 at 5:00 p.m. Toronto time** as the publishing deadline. [Challenge requirements](https://aibuilderschallenge-na.bemyapp.com/) · [Event platform and submission](https://aibuilderschallenge-na-platform.bemyapp.com/#/event)

---

## 中文项目说明

**AI 创业助手面向刚起步的服务型公司。** 创业者先告诉助手自己提供什么服务、如何收费，以及最想弄清楚的一个经营问题。助手据此建议从第一天就该记录哪些信息，帮助创始人整理分散的客户消息、报价和工时记录。随着公司积累项目，这些记录还可以用来改进报价、安排工作和交接客户。首版暂不限定细分行业。

### 创业者第一次使用时会得到什么

| 使用环节 | 创业者的操作 | 助手交付的结果 |
| --- | --- | --- |
| 建立经营档案 | 描述服务方式、收费方式和当前问题。 | 生成一份可修改的记录清单，并说明每项信息将用于哪个决定。 |
| 记录第一项业务 | 粘贴客户消息，或导入工时 CSV。 | 把提取出的信息对应到客户和项目，展示原文，让创始人确认或纠正。 |
| 回答第一个问题 | 询问这项工作是否会超过最初预计的工时。 | 对照报价和已记录工时，找出影响判断的缺项。补齐后显示计算依据，并标明哪些是估算值。 |
| 下次继续使用 | 再次打开同一项目，或交给同事跟进。 | 恢复已确认的信息、待回答的问题，以及最新变更的来源。 |

**演示案例使用模拟数据。** 某项服务原预计需要 12 小时，已经投入 9 小时，客户又提出一次修改。助手可以从消息里识别修改要求，并追问创始人“算上这次修改，全部剩余工作预计需要几小时？”如果回答是 5 小时，系统就能说明预计总投入为 14 小时，比最初估算多 2 小时。创始人据此与客户讨论范围、时间或报价。

### 团队要完成的工作

1. **确认需求。** 请服务型公司的创业者复盘第一项业务，找出当时漏记、后来又需要补查的信息，选出一个值得做进原型的经营问题。
2. **准备数据。** 建立企业、客户、项目、报价、工时和来源记录。制作模拟消息、CSV 和人工核对过的答案，加入字段缺失、客户同名或近似、重复导入三个测试场景。
3. **实现原型。** 做出创业引导、记录审核、项目问答三个页面。AI 负责理解目标、提取信息和追问；程序负责保存已确认的数据、校验单位、识别重复和计算结果。
4. **验证效果。** 用同一组资料比较人工操作和助手辅助操作的耗时、字段准确性、遗漏识别和计算结果。保留用户修正及其来源，验证重新打开项目后还能继续使用。
5. **记录 IBM Bob 的实际贡献。** 计划以 Bob 为主要开发工具，实现界面、数据连接和测试。在开发过程中保留一个可复查的例子，说明团队给了什么任务、Bob 产出了什么、团队做了哪些修正以及如何验证。

### 比赛交付

每位成员先完成指定的 IBM SkillsBuild 课程并保存证书。团队需要交付可运行的原型、英文项目说明、带旁白的三分钟演示和幻灯片，在活动项目页填写成员信息、附上每位成员的证书并点击 **Publish**。演示围绕一个完整决定展开：建立经营档案、导入记录、发现缺项、追问并回答，最后展示实际测试结果及 Bob 的开发贡献。[官方提交说明](https://aibuilderschallenge-na.bemyapp.com/) · [参赛平台](https://aibuilderschallenge-na-platform.bemyapp.com/#/event)
