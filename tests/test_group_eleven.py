# -*- coding: utf-8 -*-
"""اختبارات المجموعة الحادية عشرة — نوى محلية صادقة لآخر ست ميزات مرتبطة بالجهاز."""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
for p in (str(REPO), str(REPO / 'modules' / 'core')):
    if p not in sys.path:
        sys.path.insert(0, p)

from loky_group11 import GroupElevenServices, FEATURES  # noqa: E402


def test_feature_identity_and_gates(tmp_path):
    assert len(FEATURES) == 6
    g = GroupElevenServices(tmp_path)
    assert g.GROUP_KEY == 'group11' and len(g.rows()) == 6
    g.set_group_enabled(False)
    try:
        g.configure_voice_mode('لونا')
    except RuntimeError:
        pass
    else:
        raise AssertionError('expected gate block')


def test_voice_mode_config_and_vad(tmp_path):
    g = GroupElevenServices(tmp_path)
    config = g.configure_voice_mode('لونا', energy_threshold=0.4, min_segment=2)
    assert config['wake_word'] == 'لونا'
    result = g.feed_audio_envelope([0.1, 0.6, 0.8, 0.7, 0.2, 0.1, 0.5, 0.9, 0.4, 0.1])
    assert result['speech_detected'] is True
    assert result['segments'][0]['peak'] >= 0.4


def test_voice_command_grammar(tmp_path):
    g = GroupElevenServices(tmp_path)
    g.configure_voice_mode('لونا')
    miss = g.match_voice_command('صباح الخير')
    assert miss['accepted'] is False
    hit = g.match_voice_command('لونا افتح المتصفح')
    assert hit['accepted'] is True and hit['intent'] == 'open' and hit['target'] == 'المتصفح'
    assert hit['mode'] == 'plan_only'


def test_voice_command_requires_target(tmp_path):
    g = GroupElevenServices(tmp_path)
    g.configure_voice_mode('لونا')
    result = g.match_voice_command('لونا افتح')
    assert result['accepted'] is False and 'الهدف' in result['reason']


def test_screen_error_reader_traceback_and_code(tmp_path):
    g = GroupElevenServices(tmp_path)
    record = g.analyze_screen_text(
        'Traceback (most recent call last):\n  File "app.py", line 9, in run\nValueError: bad input'
        '\nfailed 0x00000005 Access is denied')
    kinds = [f['kind'] for f in record['findings']]
    assert 'python_traceback' in kinds and 'windows_status_code' in kinds and 'common_message' in kinds
    noted = g.attach_fix_note(record['id'], 'جربنا وأصلحنا')
    assert noted['notes'] == ['جربنا وأصلحنا']


def test_screen_error_reader_unrecognized(tmp_path):
    g = GroupElevenServices(tmp_path)
    record = g.analyze_screen_text('كل شيء عادي تمامًا هنا')
    assert record['findings'][0]['kind'] == 'unrecognized'


def test_peripheral_lifecycle_and_negotiation(tmp_path):
    g = GroupElevenServices(tmp_path)
    device = g.register_peripheral('مايك USB', 'microphone', ['capture_audio'])
    try:
        g.negotiate_profile(device['id'], {'capabilities': ['capture_audio']})
    except RuntimeError:
        pass
    else:
        raise AssertionError('expected negotiation before connect to fail')
    g.connect_peripheral(device['id'])
    granted = g.negotiate_profile(device['id'], {'capabilities': ['capture_audio', 'print'], 'profile': 'studio'})
    assert granted['granted'] == ['capture_audio'] and granted['denied'] == ['print']
    assert g.peripheral_report()['connected'] == 1


def test_peripheral_unknown_kind_rejected(tmp_path):
    g = GroupElevenServices(tmp_path)
    try:
        g.register_peripheral('غريب', 'toaster', [])
    except ValueError as error:
        assert 'نوع جهاز غير معروف' in str(error)
    else:
        raise AssertionError('expected ValueError for unknown peripheral kind')


def test_spatial_room_scan_path(tmp_path):
    g = GroupElevenServices(tmp_path)
    room = g.define_room(4.0, 5.0, cell_m=0.25)
    assert room['cols'] == 16
    scan = g.ingest_range_scan([{'angle_deg': 0, 'distance_m': 2.0},
                                {'angle_deg': 30, 'distance_m': 1.5}])
    assert scan['occupied_cells'] == 2
    blocked = g.path_clear(2.0, 2.0)
    assert blocked['clear'] is False and blocked['blocked_at'] is not None
    free = g.nearest_free_direction()
    assert 0 <= free['best_direction']['angle_deg'] < 360


def test_spatial_requires_room(tmp_path):
    g = GroupElevenServices(tmp_path)
    try:
        g.ingest_range_scan([{'angle_deg': 0, 'distance_m': 1.0}, {'angle_deg': 10, 'distance_m': 1.0}])
    except ValueError as error:
        assert 'عرّف الغرفة' in str(error)
    else:
        raise AssertionError('expected ValueError before defining room')


def test_gesture_voice_fusion_window(tmp_path):
    g = GroupElevenServices(tmp_path)
    assert g.register_gesture_token('point_right')['meaning'] == 'target_right'
    hit = g.fuse('point_right', 100.0, 'افتح ده', 100.4)
    assert hit['fused'] is True and hit['intent'].startswith('target_right')
    miss = g.fuse('point_right', 0.0, 'افتح ده', 100.0, window_s=1.5)
    assert miss['fused'] is False
    plain = g.fuse('thumbs_up', 100.0, 'الحالة كويسة', 100.2)
    assert plain['fused'] is False


def test_ohms_law_solves_each_missing_value(tmp_path):
    g = GroupElevenServices(tmp_path)
    assert g.ohms_law(v=5, r=1000)['i_amp'] == 0.005
    assert g.ohms_law(v=5, i=0.005)['r_ohm'] == 1000.0
    assert g.ohms_law(i=0.5, r=10)['v_volt'] == 5.0


def test_ohms_law_validates(tmp_path):
    g = GroupElevenServices(tmp_path)
    try:
        g.ohms_law(v=5)
    except ValueError:
        pass
    else:
        raise AssertionError('expected ValueError with a single value')
    try:
        g.ohms_law(v=-1, r=10)
    except ValueError as error:
        assert 'سالب' in str(error)


def test_resistor_topologies(tmp_path):
    g = GroupElevenServices(tmp_path)
    assert g.series_resistance([100, 220, 1000])['r_ohm'] == 1320.0
    assert g.parallel_resistance([100, 100])['r_ohm'] == 50.0
    try:
        g.parallel_resistance([0, 100])
    except ValueError as error:
        assert 'قصر' in str(error)


def test_led_resistor_and_divider(tmp_path):
    g = GroupElevenServices(tmp_path)
    led = g.led_resistor(5.0, 2.0, 20.0)
    assert led['r_ohm'] == 150.0 and led['power_watt'] == 0.06
    divider = g.voltage_divider(9.0, 1000.0, 500.0)
    assert divider['v_out'] == 3.0


def test_led_resistor_rejects_impossible_circuit(tmp_path):
    g = GroupElevenServices(tmp_path)
    try:
        g.led_resistor(2.0, 2.5, 20.0)
    except ValueError as error:
        assert 'أقل من جهد المصدر' in str(error)


def test_timer_555_astable(tmp_path):
    g = GroupElevenServices(tmp_path)
    result = g.timer_555(1000, 10000, 1.0)
    assert abs(result['frequency_hz'] - 68.5714) < 0.001
    assert 0.5 < result['duty_cycle'] < 1.0
