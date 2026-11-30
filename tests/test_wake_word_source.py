from pathlib import Path
import json
import unittest


class WakeWordSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parents[1]
        cls.worker = (cls.root / 'modules' / 'core' / 'lok_wake_word.py').read_text(encoding='utf-8')
        cls.main = (cls.root / 'main.py').read_text(encoding='utf-8')
        cls.registry = (cls.root / 'modules' / 'core' / 'lok_capabilities.py').read_text(encoding='utf-8')
        cls.status = json.loads((cls.root / 'data' / 'catalogs' / 'CAPABILITY_STATUS_AR.json').read_text(encoding='utf-8'))

    def test_local_worker_uses_compact_cpu_model_and_arabic(self):
        self.assertIn('WhisperModel("base", device="cpu", compute_type="int8")', self.worker)
        self.assertIn('language="ar"', self.worker)
        self.assertIn('sd.rec(int(1.0 * 16000)', self.worker)

    def test_audio_is_not_saved_and_silence_is_skipped(self):
        self.assertIn('if rms < 0.010', self.worker)
        self.assertNotIn('open(', self.worker)
        self.assertNotIn('requests.', self.worker)

    def test_phrase_match_requires_wake_token(self):
        self.assertIn('token in {"لونا", "luna", "لوك", "لوكي", "لوكى", "لووك", "لوكيي", "يالوك", "يالوكي"}', self.worker)
        self.assertIn('def contains_wake_phrase', self.worker)

    def test_menu_toggle_persists_and_controls_worker(self):
        for token in ('wake_word_action', 'def toggle_wake_word(enabled)', 'wake_word_enabled', 'start_wake_word_listener()', 'stop_wake_word_listener()'):
            self.assertIn(token, self.main)

    def test_toggle_signal_is_connected_after_function_definition(self):
        definition = self.main.index('def toggle_wake_word(enabled):')
        connection = self.main.index('wake_word_action.toggled.connect(toggle_wake_word)')
        self.assertLess(definition, connection)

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
