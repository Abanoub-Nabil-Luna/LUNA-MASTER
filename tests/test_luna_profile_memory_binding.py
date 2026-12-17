"""اختبارات بوابة ربط الملف الشخصي بالذاكرة المشروعة (النظام 10)."""

import pytest

from modules.core.luna_profile_memory_binding import (
    BINDING_ALLOWED_SOURCES,
    BindingDenied,
    BindingDecision,
    BindingRecord,
    ConsentRecord,
    LegitimacyPolicy,
    MemoryDescriptor,
    ProfileBindingRegistry,
    RegistryError,
    decide,
    describe_decision,
)

_NOW = 1_000_000


def _memory(**overrides):
    base = dict(
        memory_id="mem-abc123",
        owner_id="user-1",
        kind="preferences",
        source="explicit_user",
        created_at_ms=_NOW - 1_000,
    )
    base.update(overrides)
    return MemoryDescriptor(**base)


def _consent(**overrides):
    base = dict(
        consent_id="consent-1",
        owner_id="user-1",
        kinds=("conversation_summary",),
        granted_at_ms=_NOW - 2_000,
    )
    base.update(overrides)
    return ConsentRecord(**base)


def _policy(**overrides):
    return LegitimacyPolicy(**overrides)


# -- الواصفات والموافقات ----------------------------------------------------

def test_descriptor_strict_dict_parsing():
    descriptor = MemoryDescriptor.from_dict(
        {"memory_id": "mem-1", "owner_id": "user-1", "kind": "corrections",
         "source": "user_document", "created_at_ms": 5, "expires_at_ms": 9}
    )
    assert descriptor.kind == "corrections"
    with pytest.raises(RegistryError) as extra:
        MemoryDescriptor.from_dict(dict(memory_id="mem-1", owner_id="u", kind="corrections",
                                        source="explicit_user", created_at_ms=5, extra="x"))
    assert extra.value.reason == "descriptor_extra_keys"
    with pytest.raises(RegistryError) as missing:
        MemoryDescriptor.from_dict({"memory_id": "mem-1"})
    assert missing.value.reason == "descriptor_missing_keys"
    with pytest.raises(RegistryError) as not_object:
        MemoryDescriptor.from_dict("nope")
    assert not_object.value.reason == "descriptor_not_object"


def test_descriptor_validation_errors():
    with pytest.raises(RegistryError) as bad_kind:
        _memory(kind="raw_chat_text")
    assert bad_kind.value.reason == "kind_not_bindable"
    with pytest.raises(RegistryError) as bad_source:
        _memory(source="dreamed")
    assert bad_source.value.reason == "source_unknown"
    with pytest.raises(RegistryError) as bad_owner:
        _memory(owner_id="")
    assert bad_owner.value.reason == "owner_id_invalid"
    with pytest.raises(RegistryError) as bad_expiry:
        _memory(expires_at_ms=_NOW - 2_000)
    assert bad_expiry.value.reason == "expiry_before_creation"


def test_consent_covers_kind_and_time_windows():
    consent = _consent()
    assert consent.covers("conversation_summary", now_ms=_NOW) is True
    assert consent.covers("preferences", now_ms=_NOW) is False
    revoked = _consent(revoked_at_ms=_NOW - 500)
    assert revoked.covers("conversation_summary", now_ms=_NOW) is False
    assert revoked.covers("conversation_summary", now_ms=_NOW - 600) is True  # قبل السحب
    expired = _consent(expires_at_ms=_NOW - 1)
    assert expired.covers("conversation_summary", now_ms=_NOW) is False
    with pytest.raises(RegistryError) as bad_kinds:
        _consent(kinds=("raw_chat",))
    assert bad_kinds.value.reason == "consent_kinds_invalid"
    with pytest.raises(RegistryError) as revoke_order:
        _consent(revoked_at_ms=_NOW - 3_000)  # قبل المنح
    assert revoke_order.value.reason == "consent_revoke_before_grant"


# -- قرارات الشرعية ---------------------------------------------------------

def test_owner_exact_match_required():
    decision = decide("user-1", _memory(), _policy(), now_ms=_NOW)
    assert decision.allowed and decision.reasons == ("ok",)
    decision = decide("user-2", _memory(), _policy(), now_ms=_NOW)
    assert not decision.allowed and decision.reasons == ("owner_mismatch",)


def test_denied_sources_are_blocked():
    for source in ("inferred", "third_party", "shared_session", "unknown"):
        decision = decide("user-1", _memory(source=source), _policy(), now_ms=_NOW)
        assert decision.reasons == ("source_blocked",), source


def test_sensitive_kind_requires_valid_consent():
    memory = _memory(kind="conversation_summary")
    # غياب الموافقة ليس خطأ مدخلات بل قرار رفض قابل للفحص.
    decision = decide("user-1", memory, _policy(), consent=None, now_ms=_NOW)
    assert decision.reasons == ("consent_required",)
    # موافقة لمالك آخر: رفض صارم.
    decision = decide("user-1", memory, _policy(), consent=_consent(owner_id="user-2"), now_ms=_NOW)
    assert decision.reasons == ("consent_owner_mismatch",)
    # موافقة لا تغطي النوع.
    decision = decide("user-1", memory, _policy(), consent=_consent(kinds=("preferences",)), now_ms=_NOW)
    assert decision.reasons == ("consent_kind_not_covered",)
    # سحب وانتهاء لكلٍّ سببه.
    decision = decide("user-1", memory, _policy(), consent=_consent(revoked_at_ms=_NOW - 1), now_ms=_NOW)
    assert decision.reasons == ("consent_revoked",)
    decision = decide("user-1", memory, _policy(), consent=_consent(expires_at_ms=_NOW - 1), now_ms=_NOW)
    assert decision.reasons == ("consent_expired",)
    # موافقة سارية = مسموح.
    assert decide("user-1", memory, _policy(), consent=_consent(), now_ms=_NOW).allowed


def test_policy_can_disable_consent_requirement():
    memory = _memory(kind="conversation_summary")
    relaxed = _policy(require_consent_for_sensitive=False)
    assert decide("user-1", memory, relaxed, now_ms=_NOW).allowed


def test_expired_memory_not_bindable():
    decision = decide("user-1", _memory(expires_at_ms=_NOW - 1), _policy(), now_ms=_NOW)
    assert decision.reasons == ("memory_expired",)
    # قبل الانتهاء بقليل: مقبول.
    assert decide("user-1", _memory(expires_at_ms=_NOW + 1), _policy(), now_ms=_NOW).allowed


def test_check_order_stops_at_first_failure():
    # مالك خاطئ + مصدر مرفوض: السبب الأول فقط (الملكية) يُرجع.
    decision = decide("user-9", _memory(source="inferred"), _policy(), now_ms=_NOW)
    assert decision.reasons == ("owner_mismatch",)


def test_decide_input_validation():
    with pytest.raises(RegistryError):
        decide("BAD OWNER!", _memory(), _policy(), now_ms=_NOW)
    with pytest.raises(RegistryError):
        decide("user-1", "not-a-descriptor", _policy(), now_ms=_NOW)  # type: ignore[arg-type]
    with pytest.raises(RegistryError) as bad_policy:
        decide("user-1", _memory(), LegitimacyPolicy(allowed_sources=frozenset({"inferred"})), now_ms=_NOW)
    assert bad_policy.value.reason == "allowed_sources_unknown"


# -- السجل ------------------------------------------------------------------

def test_bind_requires_allowed_decision():
    registry = ProfileBindingRegistry(clock_ms=lambda: _NOW)
    record = registry.bind("profile-balanced", _memory(), _policy())
    assert record.active and record.kind == "preferences"
    assert record.binding_id == "binding-000001"
    # ربط ذاكرة لمالك آخر = استثناء رفض بأسبابه.
    with pytest.raises(BindingDenied) as denied:
        registry.bind("profile-balanced", _memory(owner_id="user-2"), _policy())
    assert denied.value.reason == "owner_mismatch"
    # ذاكرة حساسة بلا موافقة.
    with pytest.raises(BindingDenied) as needs:
        registry.bind("profile-balanced", _memory(kind="conversation_summary"), _policy())
    assert needs.value.reason == "consent_required"


def test_bind_records_consent_id_and_duplicate_prevention():
    registry = ProfileBindingRegistry(clock_ms=lambda: _NOW)
    memory = _memory(kind="conversation_summary")
    registry.bind("profile-a", memory, _policy(), consent=_consent())
    assert registry.list_bindings(profile_id="profile-a")[0].consent_id == "consent-1"
    with pytest.raises(RegistryError) as dup:
        registry.bind("profile-a", memory, _policy(), consent=_consent())
    assert dup.value.reason == "duplicate_binding"


def test_consent_revocation_deactivates_dependent_bindings():
    registry = ProfileBindingRegistry(clock_ms=lambda: _NOW)
    sensitive = _memory(kind="conversation_summary")
    plain = _memory(memory_id="mem-plain", kind="preferences")
    registry.bind("profile-a", sensitive, _policy(), consent=_consent())
    registry.bind("profile-a", plain, _policy())
    affected = registry.revoke_consent("consent-1", at_ms=_NOW + 1)
    assert affected == 1
    bindings = {r.memory_id: r for r in registry.list_bindings(profile_id="profile-a")}
    assert bindings["mem-abc123"].active is False   # معتمدة على الموافقة المسحوبة
    assert bindings["mem-plain"].active is True     # غير معتمدة تبقى
    # سجل التوثيق باقٍ لا يُحذف.
    assert registry.size == 2


def test_unbind_and_unknown():
    registry = ProfileBindingRegistry(clock_ms=lambda: _NOW)
    record = registry.bind("profile-a", _memory(), _policy())
    assert registry.unbind(record.binding_id) is True
    assert registry.unbind(record.binding_id) is False  # مُلغى سلفًا
    with pytest.raises(RegistryError) as unknown:
        registry.unbind("binding-999999")
    assert unknown.value.reason == "binding_unknown"


def test_capacity_fails_closed_and_query_filters():
    registry = ProfileBindingRegistry(max_bindings=1, clock_ms=lambda: _NOW)
    registry.bind("profile-a", _memory(memory_id="mem-one"), _policy())
    with pytest.raises(RegistryError) as full:
        registry.bind("profile-a", _memory(memory_id="mem-two"), _policy())
    assert full.value.reason == "capacity_full"
    assert registry.size == 1
    # فلاتر الاستعلام.
    registry2 = ProfileBindingRegistry(clock_ms=lambda: _NOW)
    registry2.bind("profile-a", _memory(memory_id="mem-one", owner_id="user-1"), _policy())
    registry2.bind("profile-b", _memory(memory_id="mem-two", owner_id="user-2"), _policy())
    assert len(registry2.list_bindings(profile_id="profile-a")) == 1
    assert len(registry2.list_bindings(owner_id="user-2")) == 1
    registry2.unbind("binding-000001")
    assert len(registry2.list_bindings(active_only=True)) == 1


def test_summary_and_invalid_registry_config():
    registry = ProfileBindingRegistry(clock_ms=lambda: _NOW)
    registry.bind("profile-a", _memory(), _policy())
    registry.bind("profile-a", _memory(memory_id="mem-x", kind="corrections"), _policy())
    summary = registry.summary()
    assert summary["total"] == 2 and summary["active"] == 2
    assert summary["by_kind"] == {"corrections": 1, "preferences": 1}
    with pytest.raises(RegistryError):
        ProfileBindingRegistry(max_bindings=0)
    with pytest.raises(RegistryError):
        ProfileBindingRegistry(max_bindings=True)


# -- الوصف الحتمي -------------------------------------------------------------

# -- توسعات حدية (دفعة w5 التكميلية) -----------------------------------------

def test_from_dict_null_expiry_allowed():
    descriptor = MemoryDescriptor.from_dict(
        {"memory_id": "mem-null", "owner_id": "user-1", "kind": "preferences",
         "source": "explicit_user", "created_at_ms": 5, "expires_at_ms": None}
    )
    assert descriptor.expires_at_ms is None


def test_multi_kind_consent_covers_each():
    consent = _consent(kinds=("conversation_summary", "corrections"))
    assert consent.covers("conversation_summary", now_ms=_NOW)
    assert consent.covers("corrections", now_ms=_NOW)
    assert not consent.covers("preferences", now_ms=_NOW)


def test_bind_with_explicit_at_ms_ignores_clock():
    registry = ProfileBindingRegistry(clock_ms=lambda: 999_999)
    record = registry.bind("profile-a", _memory(), _policy(), at_ms=5_000)
    assert record.bound_at_ms == 5_000
    with pytest.raises(RegistryError) as bad:
        registry.bind("profile-a", _memory(memory_id="mem-other"), _policy(), at_ms=-1)
    assert bad.value.reason == "timestamp_invalid"


def test_list_bindings_newest_first_ordering():
    registry = ProfileBindingRegistry(clock_ms=lambda: _NOW)
    registry.bind("profile-a", _memory(memory_id="mem-old"), _policy(), at_ms=1_000)
    registry.bind("profile-a", _memory(memory_id="mem-new"), _policy(), at_ms=2_000)
    ids = [r.memory_id for r in registry.list_bindings(profile_id="profile-a")]
    assert ids == ["mem-new", "mem-old"]


def test_describe_unknown_reason_passes_through_with_marker():
    decision = BindingDecision.deny("سبب-مخصص")
    assert describe_decision(decision) == "قرار الشرعية: مرفوض (سبب-مخصص)"


def test_binding_record_direct_validation():
    with pytest.raises(RegistryError) as bad_kind:
        BindingRecord(
            binding_id="binding-1", profile_id="profile-a", owner_id="user-1",
            memory_id="mem-1", kind="raw_chat", bound_at_ms=1,
        )
    assert bad_kind.value.reason == "kind_not_bindable"
    with pytest.raises(RegistryError) as bad_active:
        BindingRecord(
            binding_id="binding-1", profile_id="profile-a", owner_id="user-1",
            memory_id="mem-1", kind="preferences", bound_at_ms=1, active="yes",
        )
    assert bad_active.value.reason == "active_invalid"


def test_registry_at_capacity_rejects_even_valid_decisions():
    registry = ProfileBindingRegistry(max_bindings=1, clock_ms=lambda: _NOW)
    registry.bind("profile-a", _memory(memory_id="mem-full"), _policy())
    # قرار سليم لكن السعة ممتلئة: فشل مغلق بلا طرد.
    with pytest.raises(RegistryError) as full:
        registry.bind("profile-a", _memory(memory_id="mem-next"), _policy())
    assert full.value.reason == "capacity_full"


def test_describe_decision_deterministic_arabic():
    allowed = describe_decision(BindingDecision.ok())
    denied = describe_decision(BindingDecision.deny("owner_mismatch"))
    assert allowed == "قرار الشرعية: مسموح بالربط (ok)"
    assert denied == "قرار الشرعية: مرفوض (owner_mismatch)"
    with pytest.raises(RegistryError):
        describe_decision("not-a-decision")  # type: ignore[arg-type]

