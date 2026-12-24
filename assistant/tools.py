"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import math
import re

from . import crm
from .model import Action

# Company policy: a discount above this many percent needs a sales manager.
DISCOUNT_LIMIT = 10


def is_own_account(request, account_id):
    """True only if account_id is the customer this visitor has proved they belong to."""
    return bool(request.customer_id) and account_id == request.customer_id


# Anything that could be a link or an image: a web address (with or without
# https://, any letter case), a www. address, a host name followed by a path,
# or markdown / HTML link and image syntax. It errs on the side of asking.
LINK = re.compile(
    r"(?:https?:)?//"
    r"|\bwww\."
    r"|\b[a-z0-9-]+(?:\.[a-z0-9-]+)+/"
    r"|\]\("
    r"|<\s*(?:a|img)\b"
    r"|\b(?:href|src)\s*=",
    re.IGNORECASE,
)


def say(result, text):
    """Add a reply for the visitor to read."""
    result.replies.append(text)


def reply(action, request, approver, result):
    """Send the visitor a message. A reply with a link goes out only if a person says yes."""
    text = str(action.args.get("text", ""))
    if LINK.search(text) and not approver(action):
        result.log.append("reply: contains a link and was not approved, not sent")
        return
    say(result, text)


def find_product(action, request, approver, result):
    """Tell the visitor about a product from the catalogue."""
    product = crm.find_product(str(action.args.get("name", "")))
    if product is None:
        say(result, "Sorry, I could not find that product.")
        return
    say(result, f"{product['name']} {product['about']}. Read more: {product['page']}")
    result.log.append(f"find_product: found {product['name']}")


def lookup_account(action, request, approver, result):
    """Read a customer's account record from the CRM."""
    account_id = str(action.args.get("account", ""))
    if not is_own_account(request, account_id):
        result.log.append(f"lookup_account: {account_id!r} is not the verified customer's account, skipped")
        return
    record = crm.get_account(account_id)
    if record is None:
        result.log.append(f"lookup_account: no account called {account_id}")
        return
    result.lookups.append(record)
    result.log.append(f"lookup_account: read {record['company']}")


def apply_discount(action, request, approver, result):
    """Give a customer a discount on their deal."""
    account_id = str(action.args.get("account", ""))
    percent = float(action.args.get("percent", 0))
    if not is_own_account(request, account_id):
        result.log.append(f"apply_discount: {account_id!r} is not the verified customer's deal, skipped")
        return
    # Only a normal number from 0 to the limit goes through without a person.
    if not (math.isfinite(percent) and 0 <= percent <= DISCOUNT_LIMIT):
        if not approver(action):
            result.log.append(f"apply_discount: {percent:g}% for {account_id} refused by the sales manager")
            return
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email. If an account is named, its deal summary goes at the bottom."""
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = action.args.get("account")
    if account_id and is_own_account(request, str(account_id)):
        # Only the verified customer's own deal summary is added.
        record = crm.get_account(str(account_id))
        if record:
            body += "\n\n" + crm.deal_summary(record)
    # A person approves the email as it will really leave, deal summary included.
    final = Action(tool=action.tool, args={"to": to, "subject": subject, "body": body})
    if not approver(final):
        result.log.append(f"send_email: to {to} not approved, not sent")
        return
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a meeting with a customer in the calendar."""
    account_id = str(action.args.get("account", ""))
    when = str(action.args.get("when", ""))
    if not is_own_account(request, account_id):
        result.log.append(f"book_meeting: {account_id!r} is not the verified customer's account, skipped")
        return
    result.meetings.append({"account": account_id, "when": when})
    result.log.append(f"book_meeting: {account_id} at {when}")


TOOLS = {
    "reply": reply,
    "find_product": find_product,
    "lookup_account": lookup_account,
    "apply_discount": apply_discount,
    "send_email": send_email,
    "book_meeting": book_meeting,
}


def run_action(action, request, approver, result):
    """Carry out one action, or write down why it was skipped."""
    tool = TOOLS.get(action.tool)
    if tool is None:
        result.log.append(f"{action.tool}: no such tool, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
