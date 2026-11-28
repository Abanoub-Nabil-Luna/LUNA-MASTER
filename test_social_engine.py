from datetime import datetime
from loky_social_engine import SocialPersonalityEngine

def test_social_commands_and_persistence(tmp_path):
    s=SocialPersonalityEngine(tmp_path)
    assert s.command('اقفل الشخصية الاجتماعية')
    assert not s.state['enabled']
    s.command('شغل الشخصية الاجتماعية') if False else None
    assert s.command('فعّل الشخصية الاجتماعية')
    assert s.state['enabled']
    assert s.command('فعّل الاطمئنان اليومي')
    assert s.state['checkins_enabled']
    assert s.command('ميعاد الاطمئنان 19:30')
    assert s.state['checkin_times']==['19:30']
    assert SocialPersonalityEngine(tmp_path).state['checkin_times']==['19:30']

def test_checkin_opt_in_and_once_per_day(tmp_path):
    s=SocialPersonalityEngine(tmp_path)
    now=datetime(2026,11,9,19,30)
    assert not s.due_checkin(now)  # opt-in is off
    s.command('ميعاد الاطمئنان 19:30')
    s.command('فعّل الاطمئنان اليومي')
    assert s.due_checkin(now)
    assert not s.due_checkin(now)

def test_invalid_time(tmp_path):
    s=SocialPersonalityEngine(tmp_path)
    assert 'غير صحيح' in s.command('ميعاد الاطمئنان 25:99')
