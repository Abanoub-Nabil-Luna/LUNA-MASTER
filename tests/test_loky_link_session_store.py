# -*- coding: utf-8 -*-
"""اختبارات مخزن الجلسات (pytest)."""

import pytest

from modules.core.loky_link_session_store import SessionStore


def test_create_validate():
    st = SessionStore(ttl_seconds=60)
    s = st.create("dev1", now=100.0)
    assert st.validate(s.token, "dev1", now=120.0) is True
    assert st.validate(s.token, "other", now=120.0) is False
    assert st.validate(s.token, "dev1", now=160.0) is False  # انتهت


def test_create_revokes_previous():
    st = SessionStore()
    s1 = st.create("dev1", now=0.0)
    s2 = st.create("dev1", now=10.0)
    assert st.validate(s1.token, "dev1", now=20.0) is False
    assert st.validate(s2.token, "dev1", now=20.0) is True


def test_revoke():
    st = SessionStore()
    s = st.create("dev1", now=0.0)
    assert st.revoke(s.token) is True
    assert st.revoke(s.token) is False
    assert st.validate(s.token, "dev1", now=1.0) is False


def test_revoke_device():
    st = SessionStore()
    a = st.create("dev1", now=0.0)
    b = st.create("dev1", now=1.0)  # يستبدل a
    c = st.create("dev2", now=1.0)
    assert st.revoke_device("dev1") == 1
    assert st.active_count() == 1
    assert st.devices() == ["dev2"]


def test_sweep_and_cap():
    st = SessionStore(ttl_seconds=10, max_sessions=3)
    for i in range(3):
        st.create("dev%d" % i, now=0.0)
    # انتهت كلها عند 20
    st.create("devX", now=20.0)
    assert st.active_count() == 1


def test_cap_evicts_soonest_expiry():
    st = SessionStore(ttl_seconds=100, max_sessions=2)
    st.create("a", now=0.0)
    st.create("b", now=50.0)   # ينتهي عند 150
    st.create("c", now=60.0)   # الجلسة الأقرب انتهاءً هي a (100)
    assert st.active_count() == 2
    assert st.devices() == ["b", "c"]


def test_empty_device_rejected():
    with pytest.raises(ValueError):
        SessionStore().create("")


def test_bad_config():
    with pytest.raises(ValueError):
        SessionStore(ttl_seconds=0)
    with pytest.raises(ValueError):
        SessionStore(max_sessions=0)
