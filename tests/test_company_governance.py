import pytest
from luna_company.governance import ApprovalRequest, DEPARTMENTS, Risk

def test_company_departments_are_unique():
    keys = [item.key for item in DEPARTMENTS]
    assert len(keys) == len(set(keys))
    assert len(keys) >= 8

def test_sensitive_actions_require_ceo_approval():
    request = ApprovalRequest("delete_customer_data", "support", Risk.DESTRUCTIVE)
    assert request.requires_ceo
    with pytest.raises(PermissionError):
        request.approve("engineering")
    approved = request.approve("CEO")
    assert approved.approved_by == "CEO"

def test_low_risk_action_does_not_require_ceo():
    request = ApprovalRequest("draft_summary", "research", Risk.LOW)
    assert not request.requires_ceo
