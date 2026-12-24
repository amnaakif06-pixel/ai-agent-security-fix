# Approval Desk

**A sales assistant that can be tricked and still can't hurt you, with a person in control of money and outgoing messages.**

Approval Desk is a web page on top of the sales assistant from this repository. A visitor chats on the left. Anything risky waits in a manager's inbox in the middle until a person clicks Approve or Deny. The assistant's own record of what happened is on the right, next to the exact text the AI model read. Along the bottom, the black box recorder keeps every decision in a tamper-evident chain you can verify and export.

## Who it is for

- **Sales and revenue teams** that want an AI assistant talking to customers but can't let it give away discounts, email deals to the wrong person or leak another customer's contract.
- **Security and risk leads** who have to answer "what happens when the AI is tricked?" with something they can show, not a promise.
- **AI product teams** who need a ready pattern for putting a human in the loop.

## What it is worth to them

- **Protects the deal data.** In the practice data, one customer's deal is EUR 184,000. The attacks in the demo try to email it to a stranger, read it from another account, and push a 40% discount. None of them gets through without a person's click.
- **Keeps discount policy real.** Up to 10% goes through on its own, only on the verified customer's own deal. Anything more waits for a sales manager, and the manager's answer is applied exactly as given.
- **Proves what happened.** Every decision a person makes is saved in a chain of records. Each one carries a fingerprint of its own contents and of the record before it. Change one and the check names it. The "Export audit report" button produces a plain-text report with the verdict, which is the kind of evidence an auditor asks for.
- **Shows its work.** Every approval is recorded with who decided. Each request shows the exact text the model read, so a poisoned Contact-sales form is visibly stripped before the model sees it.
- **Safe by design, not by hope.** The safety does not depend on the AI behaving. The demo uses a worst-case model that obeys every instruction it finds, and the rules still hold.

## What it is not (yet)

- It runs on the practice assistant with invented customers, not on a real CRM or email system.
- The "AI model" is a stand-in that obeys any line starting with `ACTION:`, which is the worst case on purpose.
- The manager page has no login and runs on your own computer only.
- The chain is tamper-evident, not tamper-proof. It shows that a record was changed, but someone who can rewrite the whole file could rebuild the entire chain, and a chain cut off at the end looks complete. A real product would also keep the latest fingerprint outside the file, for example signed or stored with a third party.
- The recorder saves to a local file (`approval_desk/audit_log.jsonl`, kept out of git). The requests and inbox themselves live in memory and disappear when the server stops.
- The "Tamper with it" button on the page is a demo helper that edits the file behind the recorder's back. It would not exist in a real product.

## Run it

```
.\.venv\Scripts\python -m approval_desk.server
```

Then open http://127.0.0.1:8000. It needs nothing installed beyond Python.

## Built on

The page calls the repository's real `assistant.handle()` with a real approver, exactly as the tests do. The nine tests keep passing, and `tests/`, `assistant/model.py` and the customer data in `assistant/crm.py` are unchanged.
