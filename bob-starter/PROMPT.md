# Build the first local prototype

Bob, act as the primary development tool for this project. Build, start, and verify the prototype in the current IBM-AI-BUILDERS repository. Work in English throughout. Use English for your replies, the interface, model instructions and outputs, sample data, code comments, setup instructions, and test reports. Read [The company dashboard](../README.md#the-company-dashboard) for context and [the walkthrough](WALKTHROUGH.md) for the first milestone.

## The product

Help a service-business founder keep useful customer records from the first booking, define how the company works, and hand jobs to a team. Use a fictional office-cleaning business for the demo. Open on a company-wide dashboard with **Today's visits**, **Unassigned work orders**, **Completed today**, and the crew schedule. Give the owner access to customer profiles, company workflows, and the knowledge base. Those three views can be read-only and should display the supplied records.

## The first working task

Let an intake coordinator open a customer message, review an AI draft, ask for clarification, and confirm a work order. When the coordinator saves it, the owner and coordinator should see the same new order ID in their unassigned queues.

- Use Python, Streamlit, SQLite, and Pydantic. On first launch, seed the company records from [company.json](company.json) and load pending messages from [inbox.json](inbox.json). Use the supplied demo date and time zone. Derive dashboard counts from saved orders and open the matching records when a user selects a count. Add an owner/coordinator view switch and preserve changes across refreshes and restarts.
- Give the runtime model the current message and the confirmed customer and site details. Ask it to propose fields, quote the supporting text, identify what each value applies to, and flag open questions. Validate its output with Pydantic. If a customer gives an access time for one room, keep the overall visit time open until the coordinator clarifies it.
- Let the coordinator enter the customer's reply, edit the draft, and confirm it. Link the order to its customer, site, workflow version, and source message. Keep the AI suggestion, the clarification, and the review decision. Store one-time changes on the visit. Confirming the same message again must return the existing order.
- Reuse any configured model provider. If setup is needed, make it configurable through environment variables and provide a configuration example. Display **Manual entry** when credentials are missing or a model call fails, and keep the workflow usable. Display an AI draft only after a successful model call. Load sample inputs from the two JSON files. The reply and expected results in the walkthrough are for the tester to enter and check.

## Delivery and verification

Provide runnable code, a dependency list, and the exact commands to start the application. Verify first-time import, repeat confirmation, and persistence after restart. Use the walkthrough to check the dashboard counts and the difference between this visit's confirmed time and the site's usual time. Report what actually passed, whether you tested a live model call, and which screen best shows a feature you helped implement.
