"""اختبارات luna_email_validate — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_email_validate import (
    canonical,
    domain_part,
    extract_emails,
    is_valid,
    local_part,
    mask_email,
    same_mailbox,
    split_address,
    suggestions,
)


def test_split_address():
    assert split_address("a.b@x.com") == ("a.b", "x.com")
    try:
        split_address("no-at-sign")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_valid_addresses():
    assert is_valid("user@example.com") is True
    assert is_valid("first.last+tag@sub.domain.org") is True
    assert is_valid("x@y.co") is True


def test_invalid_addresses():
    for bad in [
        "", "plain", "@x.com", "a@", ".dot@x.com", "dot.@x.com",
        "do..t@x.com", "a b@x.com", "a@x", "a@x..com", "a@-x.com",
    ]:
        assert is_valid(bad) is False, bad


def test_long_local_invalid():
    assert is_valid("a" * 70 + "@x.com") is False


def test_local_and_domain_parts():
    assert local_part("user@site.com") == "user"
    assert domain_part("USER@Site.COM") == "site.com"
    assert local_part("bad") is None


def test_gmail_canonical():
    assert canonical("U.S.E.r+tag@GMAIL.com") == "user@gmail.com"
    assert canonical("user@yahoo.com") == "user@yahoo.com"


def test_same_mailbox_gmail():
    assert same_mailbox("a.b+x@gmail.com", "ab@gmail.com") is True
    assert same_mailbox("a@gmail.com", "a@yahoo.com") is False


def test_suggestions():
    out = suggestions("user@gmial.com")
    assert "gmail.com" in out
    assert suggestions("user@gmail.com") == []


def test_suggestions_invalid():
    assert suggestions("not-an-email") == []


def test_extract_emails():
    text = "تواصل مع a@x.com أو b.y@z.org، وهذه ليست بريدًا: bad@@x.com"
    found = extract_emails(text)
    assert "a@x.com" in found
    assert "b.y@z.org" in found
    assert all(is_valid(f) for f in found)


def test_mask_email():
    assert mask_email("ahmed@gmail.com") == "ah***@gmail.com"
    assert mask_email("bad") == ""


def test_length_limits():
    long_domain = "a@" + "b" * 250 + ".com"
    assert is_valid(long_domain) is False
