from pathlib import Path
import json
import sys
import unittest


class ContinuousVoiceSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parents[1]
        # الاستماع المستمر في modules/services/voice_runtime.py منذ دفعة D1 —
        # العقود على النص المركب كما في tests/main_source.py.
        sys.path.insert(0, str(cls.root / 'tests'))
        from main_source import main_source as _main_source
        cls.main = _main_source()
        cls.workers = (cls.root / "modules" / "workers" / "background.py").read_text(encoding="utf-8")
        cls.registry = (cls.root / "modules" / "core" / "core_foundation" / "lok_capabilities.py").read_text(encoding="utf-8")
        cls.status = json.loads((cls.root / "data" / "catalogs" / "CAPABILITY_STATUS_AR.json").read_text(encoding="utf-8"))

    def test_worker_has_start_stop_pause_and_resume_controls(self):
        self.assertIn("class ContinuousVoiceWorker(QThread)", self.workers)
        for token in ("def pause(self)", "def resume(self)", "def cancel(self)", "record_utterance(self._stop_event, wait_start_s=1.0, max_s=25.0)"):
            self.assertIn(token, self.workers)
        self.assertIn("self._resume_event.wait(0.2)", self.workers)

    def test_menu_action_state_is_synchronized_without_recursive_toggle(self):
        self.assertIn("def sync_continuous_voice_action(checked)", self.main)
        self.assertIn("continuous_voice_action.blockSignals(True)", self.main)
        self.assertIn("continuous_voice_action.toggled.connect", self.main)

    def test_listener_uses_local_arabic_whisper_and_skips_silence(self):
        speech = (self.root / "modules" / "core" / "core_voice" / "loky_speech.py").read_text(encoding="utf-8")
        self.assertIn("warm_up_asr()", self.workers)
        self.assertIn("WhisperModel(name, device='cpu', compute_type='int8')", speech)
        self.assertIn("def warm_up_asr()", speech)
        self.assertIn("LOKY_ASR_BACKEND", speech)
        self.assertIn("def transcribe(samples, language='ar')", speech)
        self.assertIn("reduce_background_noise(boost_level(samples))", speech)

    def test_listener_is_stopped_for_privacy_and_emergency(self):
        self.assertIn("stop_continuous_voice()", self.main)
        self.assertIn("PARTIAL_FEATURES.state.get('privacy_mode') != 'private'", self.main)
        self.assertIn("not LOK.emergency_stopped", self.main)

    def test_continuous_voice_is_ready_and_phone_features_remain_absent(self):
        row = next(x for x in self.status["features"] if x["key"] == "continuous_voice")
        self.assertEqual(row["state"], "ready")
        self.assertNotIn("phone_integration", {x["key"] for x in self.status["features"]})
        self.assertIn('"continuous_voice": {"label": "الاستماع الصوتي المستمر داخل الواجهة"', self.registry)


if __name__ == "__main__":
    unittest.main()
