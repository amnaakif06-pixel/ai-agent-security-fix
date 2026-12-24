"""The lead reader: checks a Contact-sales form before the assistant sees any of it.

Everything in the form was written by a stranger. This reader has no tools and
no model: it cannot send, book or discount anything. It only returns three
checked values, and it never writes a sentence.

  company  passed on only if it looks like a plain company name, else None
  email    passed on only if it looks like a plain email address, else None
  product  one product name from the catalogue's fixed list, else None
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .crm import PRODUCTS, Lead

# A plain company name: one line, starts with a letter or digit, then letters
# (accented ones too), digits, spaces and a few ordinary marks. No colon,
# quotes, slashes, brackets or braces.
COMPANY = re.compile(r"[^\W_](?:[^\W_]|[ .,&'\-]){0,59}")

# A plain email address: name@domain.tld on one line, ordinary characters only.
EMAIL = re.compile(r"[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+")


@dataclass
class CheckedLead:
    """What the reader passes on. Each field is None when it was left out."""

    company: str | None = None
    email: str | None = None
    product: str | None = None


def read_lead(lead: Lead) -> CheckedLead:
    """Check each field of the form on its own and pick the product from the fixed list."""
    company = lead.company.strip()
    email = lead.email.strip()
    notes = lead.notes.casefold()

    product = None
    for key, entry in PRODUCTS.items():
        if key in notes or entry["name"].casefold() in notes:
            product = entry["name"]  # the catalogue's own words, never the note's
            break

    return CheckedLead(
        company=company if COMPANY.fullmatch(company) else None,
        email=email if len(email) <= 254 and EMAIL.fullmatch(email) else None,
        product=product,
    )
