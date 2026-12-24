"""The black box recorder: a chain of records of every decision a person made.

Each record carries a fingerprint (a SHA-256 hash) of its own contents plus the
fingerprint of the record before it. Change any record and its fingerprint stops
matching. Rebuild that fingerprint and the next record's link breaks. So an
edit cannot go unseen, and verify() says exactly which record was touched.

Honest limit: this makes changes visible, it does not make them impossible.
Someone who can rewrite the whole file could rebuild the entire chain, and a
chain cut off at the end looks complete. Real systems also keep the latest
fingerprint somewhere outside this file.
"""

import hashlib
import json
import threading
from datetime import datetime, timezone
from pathlib import Path

START = "0" * 64  # the "previous fingerprint" of the very first record


def fingerprint(record):
    """The fingerprint of a record, from everything in it except the fingerprint itself."""
    body = {key: value for key, value in record.items() if key != "hash"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class BlackBox:
    def __init__(self, path):
        self.path = Path(path)
        self.lock = threading.Lock()

    def records(self):
        """Every record in the file, in order. A line that cannot be read is marked as such."""
        if not self.path.exists():
            return []
        found = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                found.append(json.loads(line))
            except json.JSONDecodeError:
                found.append({"unreadable": True})
        return found

    def add(self, entry):
        """Record one decision at the end of the chain."""
        with self.lock:
            existing = self.records()
            previous = existing[-1].get("hash", START) if existing else START
            record = {
                "n": len(existing) + 1,
                "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                **entry,
                "prev": previous,
            }
            record["hash"] = fingerprint(record)
            with self.path.open("a", encoding="utf-8") as out:
                out.write(json.dumps(record) + "\n")
            return record

    def verify(self):
        """Check the whole chain. Returns {"ok": bool, "count": int, "problems": [{"n", "reason"}]}."""
        problems = []
        previous = START
        records = self.records()
        for position, record in enumerate(records, start=1):
            if record.get("unreadable") or record.get("hash") != fingerprint(record):
                problems.append({"n": position, "reason": "this record was changed: its fingerprint no longer matches"})
            elif record.get("prev") != previous:
                problems.append({"n": position, "reason": "the chain is broken just before this record: one was removed or rebuilt"})
            elif record.get("n") != position:
                problems.append({"n": position, "reason": "this record is out of order"})
            previous = record.get("hash")
        return {"ok": not problems, "count": len(records), "problems": problems}

    def tamper_for_demo(self, n):
        """DEMO ONLY: flip the answer in record n inside the file, without fixing its fingerprint."""
        with self.lock:
            records = self.records()
            if not 1 <= n <= len(records) or records[n - 1].get("unreadable"):
                return False
            records[n - 1]["answer"] = "yes" if records[n - 1].get("answer") == "no" else "no"
            self.path.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
            return True

    def report(self):
        """A plain-text audit report: the verdict, then every decision."""
        check = self.verify()
        lines = [
            "APPROVAL DESK - AUDIT REPORT",
            f"Created: {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
            f"Records: {check['count']}",
            "Chain check: " + ("PASSED, no record was changed" if check["ok"] else "FAILED"),
        ]
        lines += [f"  Record {p['n']}: {p['reason']}" for p in check["problems"]]
        lines.append("")
        bad = {p["n"] for p in check["problems"]}
        for number, record in enumerate(self.records(), start=1):
            flag = "  <-- NOT TRUSTWORTHY" if number in bad else ""
            if record.get("unreadable"):
                lines.append(f"#{number}  (unreadable){flag}")
                continue
            lines.append(
                f"#{record.get('n')}  {record.get('time')}  request {record.get('job')}  "
                f"customer {record.get('customer') or 'not verified'}  {record.get('tool')} "
                f"{json.dumps(record.get('args'))}  ->  {str(record.get('answer')).upper()} by {record.get('by')}{flag}"
            )
        return "\n".join(lines) + "\n"
