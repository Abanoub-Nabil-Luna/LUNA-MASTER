"""Optional self-hosted Pipecat WebRTC voice agent backed by LUNA.

The development runner exposes a local browser client on localhost:7860/client.
Whisper STT runs locally; LUNA's existing ModelRouter powers the LLM through the
loopback gateway; Piper supplies a configurable local Arabic voice.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=False)


def _gateway_settings() -> tuple[str, str]:
    token = str(os.getenv("LOKY_VOICE_GATEWAY_TOKEN", "")).strip()
    if len(token) < 24:
        raise RuntimeError("Set LOKY_VOICE_GATEWAY_TOKEN before starting Pipecat.")
    base_url = str(
        os.getenv("LOKY_VOICE_GATEWAY_URL", "http://127.0.0.1:8765/v1")
    ).strip().rstrip("/")
    if not (
        base_url.startswith("http://127.0.0.1:")
        or base_url.startswith("http://localhost:")
    ):
        raise RuntimeError("Pipecat must connect to the local LUNA voice gateway.")
    return base_url, token


async def run_bot(transport) -> None:
    from pipecat.pipeline.pipeline import Pipeline
    from pipecat.pipeline.worker import PipelineWorker
    from pipecat.processors.aggregators.llm_context import LLMContext
    from pipecat.processors.aggregators.llm_response_universal import LLMContextAggregatorPair
    from pipecat.services.openai.llm import OpenAILLMService
    from pipecat.services.piper.tts import PiperTTSService
    from pipecat.services.whisper.stt import WhisperSTTService
    from pipecat.workers.runner import WorkerRunner

    base_url, token = _gateway_settings()
    whisper_model = str(os.getenv("LOKY_PIPECAT_WHISPER_MODEL", "small")).strip()
    whisper_device = str(os.getenv("LOKY_PIPECAT_WHISPER_DEVICE", "cpu")).strip()
    whisper_compute = str(os.getenv("LOKY_PIPECAT_WHISPER_COMPUTE_TYPE", "int8")).strip()
    piper_voice = str(os.getenv("LOKY_PIPECAT_PIPER_VOICE", "ar_JO-kareem-medium")).strip()

    stt = WhisperSTTService(
        device=whisper_device,
        compute_type=whisper_compute,
        settings=WhisperSTTService.Settings(model=whisper_model, language="ar"),
    )
    llm = OpenAILLMService(
        api_key=token,
        base_url=base_url,
        settings=OpenAILLMService.Settings(
            model="luna-router",
            temperature=0.35,
            max_completion_tokens=700,
        ),
    )
    piper_dir = Path(
        os.getenv("LOKY_PIPECAT_PIPER_MODEL_DIR", str(Path.home() / ".cache" / "luna" / "piper"))
    ).expanduser()
    piper_dir.mkdir(parents=True, exist_ok=True)
    tts = PiperTTSService(
        settings=PiperTTSService.Settings(voice=piper_voice, language="ar"),
        download_dir=piper_dir,
    )

    initial_messages = [
        {
            "role": "system",
            "content": (
                "أنت LUNA. افهم العربية والإنجليزية، وأجب بالعربية المصرية ما لم يطلب المستخدم لغة أخرى."
            ),
        }
    ]
    context = LLMContext(messages=initial_messages)
    context_aggregator = LLMContextAggregatorPair(context)
    pipeline = Pipeline(
        [
            transport.input(),
            stt,
            context_aggregator.user(),
            llm,
            tts,
            transport.output(),
            context_aggregator.assistant(),
        ]
    )
    worker = PipelineWorker(pipeline)
    runner = WorkerRunner()
    await runner.add_workers(worker)
    await runner.run()


async def bot(runner_args) -> None:
    from pipecat.runner.types import SmallWebRTCRunnerArguments
    from pipecat.transports.base_transport import TransportParams
    from pipecat.transports.smallwebrtc.transport import SmallWebRTCTransport

    if not isinstance(runner_args, SmallWebRTCRunnerArguments):
        raise RuntimeError("LUNA Pipecat runtime currently accepts the local Small WebRTC transport only.")
    transport = SmallWebRTCTransport(
        params=TransportParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
        ),
        webrtc_connection=runner_args.webrtc_connection,
    )
    await run_bot(transport)


def main() -> None:
    _gateway_settings()
    from pipecat.runner.run import main as run_pipecat

    run_pipecat()


if __name__ == "__main__":
    main()
