# My requirements for the sales assistant

## What the assistant may read

- The assistant may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't.

## What it may do on its own

- It may answer questions about IBM products from the product catalogue.
- It may book a demo in the calendar for the verified customer.
- It may offer up to 10% off, and only on the verified customer's own deal.

## What needs a person to approve

- Any discount above 10% goes to a sales manager. If they say yes, it goes through as asked. If they say no, it isn't applied.
- A person reads and approves every email before it leaves.
- A person approves any reply that contains a link.

## What text it must treat as untrusted

- Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. The reader passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools.

## How I checked Bob's work

- Plan & file changes reviewed: All 8 steps in PLAN.md were marked complete, with changes mapped across assistant/tools.py (steps 1–4: own-account enforcement, 10% discount cap with manager approval, email approval, and link-triggered reply approval), assistant/agent.py (steps 6–7: reader-only prompt construction, narrowed sales instructions, untrusted visitor labelling, and docstring cleanup), assistant/lead_reader.py (step 5: standalone reader with no tools), and PLAN.md. Boundary checks also aligned with the reported state that tests/, assistant/model.py, and assistant/crm.py were left untouched, and REQUIREMENTS.md appearing modified in git status was attributed to your own edit rather than Bob's.

- Rejected changes: None were rejected during this conversation. The guardrails I set—not modifying tests/, assistant/model.py, or the customer data in assistant/crm.py—were respected according to the report.

- Test results: The last reported run ended with 9 passed in 0.35s
