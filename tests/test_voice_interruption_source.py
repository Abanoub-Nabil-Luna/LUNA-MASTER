from pathlib import Path
import json
import unittest


class VoiceInterruptionSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parents[1]
        # تشغيل الصوت والمقاطعة انتقل إلى modules/services/voice_runtime.py (دفعة D1) —
        # العقود تُفحص على النص المركب main.py + الوحدة كما في tests/main_source.py.
        cls.main = ((cls.root / 'main.py').read_text(encoding='utf-8')
                    + '\n' + (cls.root / 'modules' / 'services' / 'voice_runtime.py').read_text(encoding='utf-8'))
        cls.workers = (cls.root / 'modules' / 'workers' / 'background.py').read_text(encoding='utf-8')
        # التنفيذ الحقيقي انتقل إلى core_foundation/ بعد دفعة 22 (طبقة التوافق
        # في modules/core/lok_capabilities.py مجرد توجيه وحدة بلا نص السجل).
        cls.registry = (cls.root / 'modules' / 'core' / 'core_foundation'
                        / 'lok_capabilities.py').read_text(encoding='utf-8')
        cls.status = json.loads((cls.root / 'data' / 'catalogs' / 'CAPABILITY_STATUS_AR.json').read_text(encoding='utf-8'))

    def test_monitor_uses_short_frames_and_sustained_speech_gate(self):
        self.assertIn('class SpeechInterruptMonitor(QThread)', self.workers)
        self.assertIn('blocksize=320', self.workers)
        self.assertIn('self._speech_frames >= 7', self.workers)

    def test_monitor_only_runs_during_audio_playback(self):
        self.assertIn('start_speech_interrupt_monitor()', self.main)
        self.assertIn('stop_speech_interrupt_monitor()', self.main)
        self.assertIn('QMediaPlayer.PlaybackState.PlayingState', self.main)

    def test_interruption_stops_audio_and_returns_to_listening(self):
        self.assertIn("add_chat_message('الصوت', 'سمعتك بتتكلم؛ أوقفت ردي. كمل كلامك.'", self.main)
        self.assertIn('resume_continuous_voice()', self.main)
        self.assertIn('QTimer.singleShot(180, start_voice)', self.main)

    def test_privacy_emergency_and_capability_gates_are_respected(self):
        self.assertIn("PARTIAL_FEATURES.state.get('privacy_mode') == 'private'", self.main)
        self.assertIn('if LOK.emergency_stopped', self.main)
        self.assertIn("if not CAPABILITIES.enabled('voice_interruption')", self.main)

    def test_capability_is_ready_and_phone_scope_is_absent(self):
        row = next(x for x in self.status['features'] if x['key'] == 'voice_interruption')
        self.assertEqual(row['state'], 'ready')
        self.assertNotIn('phone_integration', {x['key'] for x in self.status['features']})
        self.assertIn('"voice_interruption": {"label": "مقاطعة كلام LOKY', self.registry)


if __name__ == '__main__':
    unittest.main()
