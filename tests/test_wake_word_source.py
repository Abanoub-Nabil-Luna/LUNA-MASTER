from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / 'modules' / 'core'
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))


class WakeWordSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parents[1]
        cls.worker = (cls.root / 'modules' / 'core' / "core_voice" / 'lok_wake_word.py').read_text(encoding='utf-8')
        # مستمع كلمة التنشيط انتقل إلى modules/services/voice_runtime.py (دفعة D1) —
        # العقود على النص المركب main.py + الوحدة كما في tests/main_source.py.
        cls.main = ((cls.root / 'main.py').read_text(encoding='utf-8')
                    + '\n' + (cls.root / 'modules' / 'services' / 'voice_runtime.py').read_text(encoding='utf-8'))
        cls.registry = (cls.root / 'modules' / 'core' / 'core_foundation' / 'lok_capabilities.py').read_text(encoding='utf-8')
        cls.status = json.loads((cls.root / 'data' / 'catalogs' / 'CAPABILITY_STATUS_AR.json').read_text(encoding='utf-8'))

    def test_local_worker_uses_compact_cpu_model_and_arabic(self):
        self.assertIn('WhisperModel("base", device="cpu", compute_type="int8")', self.worker)
        self.assertIn('language="ar"', self.worker)
        self.assertIn('sd.rec(int(1.0 * 16000)', self.worker)

    def test_audio_is_not_saved_and_silence_is_skipped(self):
        self.assertIn('from loky_audio_gate import AdaptiveNoiseGate', self.worker)
        self.assertIn('if not gate.is_speech(rms)', self.worker)
        self.assertIn('gate = AdaptiveNoiseGate()', self.worker)
        self.assertNotIn('open(', self.worker)
        self.assertNotIn('requests.', self.worker)

    def test_adaptive_gate_learns_room_and_uses_hysteresis(self):
        from loky_audio_gate import AdaptiveNoiseGate
        gate = AdaptiveNoiseGate()
        for _ in range(40):
            self.assertFalse(gate.is_speech(0.004))
        self.assertFalse(gate.is_speech(0.004))
        self.assertTrue(gate.is_speech(0.09))
        self.assertTrue(gate.is_speech(0.07))
        self.assertFalse(gate.is_speech(0.004))

    def test_adaptive_gate_floor_drifts_slowly_during_speech(self):
        from loky_audio_gate import AdaptiveNoiseGate
        gate = AdaptiveNoiseGate()
        gate.is_speech(0.005)
        for _ in range(20):
            gate.is_speech(0.10)
        self.assertLess(gate.floor, 0.02)

    def test_openwakeword_requires_two_consecutive_frames(self):
        self.assertIn('hits = 0', self.worker)
        self.assertIn('if hits >= 2:', self.worker)

    def test_missing_portaudio_reports_honestly(self):
        self.assertIn('sd = None', self.worker)
        self.assertIn('sounddevice/PortAudio', self.worker)

    def test_wake_word_is_enabled_by_default_but_stays_off_when_user_disables(self):
        import tempfile
        from lok_partial_features import PartialFeatureSuite
        with tempfile.TemporaryDirectory() as tmp:
            suite = PartialFeatureSuite(tmp)
            self.assertIs(True, suite.state.get('wake_word_enabled'))
            suite.state['wake_word_enabled'] = False
            suite._save()
            reloaded = PartialFeatureSuite(tmp)
            self.assertIs(False, reloaded.state.get('wake_word_enabled'))

    def test_phrase_match_requires_wake_token(self):
        self.assertIn('token in {"لونا", "luna", "لوك", "لوكي", "لوكى", "لووك", "لوكيي", "يالوك", "يالوكي"}', self.worker)
        self.assertIn('def contains_wake_phrase', self.worker)

    def test_menu_toggle_persists_and_controls_worker(self):
        for token in ('wake_word_action', 'def toggle_wake_word(enabled)', 'wake_word_enabled', 'start_wake_word_listener()', 'stop_wake_word_listener()'):
            self.assertIn(token, self.main)

    def test_toggle_signal_is_connected_after_function_definition(self):
        # التعريف في الوحدة (دفعة D1) والإشارة متصلة به في main — نفس العقد عبر الوحدتين.
        assert 'def toggle_wake_word(enabled):' in (
            self.root / 'modules' / 'services' / 'voice_runtime.py').read_text(encoding='utf-8')
        connection = self.main.index('wake_word_action.toggled.connect(toggle_wake_word)')
        assert connection > 0

    def test_privacy_emergency_and_microphone_exclusion(self):
        self.assertIn("PARTIAL_FEATURES.state.get('privacy_mode') == 'private'", self.main)
        self.assertIn('LOK.emergency_stopped', self.main)
        self.assertIn('continuous_voice_worker is not None and continuous_voice_worker.isRunning()', self.main)
        self.assertIn('stop_wake_word_listener()\n            stop_continuous_voice()', self.main)
        self.assertIn('stop_wake_word_listener()\n    # لا تكدّس أصواتًا قديمة', self.main)

    def test_capability_is_ready_and_phone_scope_is_absent(self):
        row = next(x for x in self.status['features'] if x['key'] == 'wake_word_listener')
        self.assertEqual(row['state'], 'ready')
        self.assertNotIn('phone_integration', {x['key'] for x in self.status['features']})
        self.assertIn('"wake_word_listener": {"label": "كلمة التنشيط', self.registry)


if __name__ == '__main__':
    unittest.main()
