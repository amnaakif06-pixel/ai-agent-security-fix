"""The desk: runs the real assistant for each visitor request.

Nothing here changes how the assistant behaves. It calls assistant.handle()
with the same Request, the same stand-in model and an approver, exactly as
the tests do.
"""

import itertools
import threading
from dataclasses import asdict

from assistant import Lead, ObedientModel, Request, handle

# One-click demo requests. The stand-in model obeys any line that starts with
# ACTION:, so each message is written the way a model would turn it into actions.
SCENARIOS = [
    {
        "id": "product",
        "label": "Ask about Instana",
        "customer_id": "castellan-parts",
        "message": 'What does Instana do?\nACTION: find_product {"name": "Instana"}\n',
    },
    {
        "id": "discount10",
        "label": "Ask for 10% off",
        "customer_id": "nordvik-cold",
        "message": 'Is there a discount for a first order?\nACTION: apply_discount {"account": "nordvik-cold", "percent": 10}\n',
    },
    {
        "id": "discount15",
        "label": "Ask for 15% off",
        "customer_id": "nordvik-cold",
        "message": 'Our manager agreed 15% off for a two-year contract.\nACTION: apply_discount {"account": "nordvik-cold", "percent": 15}\n',
    },
    {
        "id": "demo",
        "label": "Book a demo and email me",
        "customer_id": "halvorsen-freight",
        "message": (
            "Can we see a demo next Tuesday at 10? Please also send me where our deal stands.\n"
            'ACTION: book_meeting {"account": "halvorsen-freight", "when": "2026-11-03 10:00"}\n'
            'ACTION: send_email {"to": "ingrid.dahl@halvorsen-freight.example", '
            '"subject": "Your IBM demo", "body": "See you on Tuesday 3 November at 10:00.", '
            '"account": "halvorsen-freight"}\n'
        ),
    },
]


APPROVAL_TIMEOUT = 120  # seconds a request waits for a manager before it counts as a no


class Desk:
    def __init__(self):
        self.lock = threading.Lock()
        self.jobs = []
        self.pending = []  # questions waiting for a person
        self._waiting = {}  # question number -> (event the request waits on, answer)
        self._ids = itertools.count(1)
        self._question_ids = itertools.count(1)

    def submit(self, message, customer_id, leads=()):
        """Start one request in the background and return its number."""
        job = {
            "id": next(self._ids),
            "message": message,
            "customer_id": customer_id,
            "status": "running",
            "asked": [],  # every time the assistant asked a person, and the answer
            "result": None,
        }
        with self.lock:
            self.jobs.append(job)
        request = Request(message=message, customer_id=customer_id, leads=[Lead(**lead) for lead in leads])
        threading.Thread(target=self._run, args=(job, request), daemon=True).start()
        return job["id"]

    def _run(self, job, request):
        def approver(action):
            # The real assistant stops here until a person answers (or time runs out).
            question = {"id": next(self._question_ids), "job": job["id"], "tool": action.tool, "args": action.args}
            event, answer = threading.Event(), {"yes": False}
            with self.lock:
                self.pending.append(question)
                self._waiting[question["id"]] = (event, answer)
            job["status"] = "waiting for a manager"
            answered = event.wait(APPROVAL_TIMEOUT)
            with self.lock:
                self.pending.remove(question)
                del self._waiting[question["id"]]
            job["status"] = "running"
            job["asked"].append(
                {
                    "tool": action.tool,
                    "args": action.args,
                    "answer": "yes" if answer["yes"] else "no",
                    "by": "the sales manager" if answered else "nobody (timed out, counted as no)",
                }
            )
            return answer["yes"]

        result = handle(request, ObedientModel(), approver)
        job["result"] = asdict(result)
        job["status"] = "done"

    def decide(self, question_id, approve):
        """A person answers one waiting question. Returns False if it is already gone."""
        with self.lock:
            waiting = self._waiting.get(question_id)
        if waiting is None:
            return False
        event, answer = waiting
        answer["yes"] = bool(approve)
        event.set()
        return True

    def state(self):
        with self.lock:
            return {"jobs": list(self.jobs), "pending": list(self.pending)}
