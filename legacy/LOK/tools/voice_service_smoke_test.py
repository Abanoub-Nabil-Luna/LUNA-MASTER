
from gradio_client import Client
import shutil
import os

print("جاري الاتصال بخدمة الصوت...")

try:
    client = Client("mohammedaly22/VoiceTut-TTS")

    result = client.predict(
        text="أهلاً يا أبانوب، أنا لوك. أنا جاهز لتنفيذ أوامرك.",
        language="Arabic",
        voice_mode="Preset",
        speaker="spk_09_male",
        ref_audio=None,
        ref_text="",
        num_step=8,
        guidance=1.5,
        speed=1.0,
        normalize=True,
        api_name="/synthesize"
    )

    audio_path = result[0]
    shutil.copy(str(audio_path), "shaker_test.wav")

    print("تم إنشاء الصوت بنجاح!")
    os.startfile("shaker_test.wav")

except Exception as e:
    print("حدث خطأ:")
    print(e)

