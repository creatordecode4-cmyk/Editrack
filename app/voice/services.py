"""Build the speech and language services. Exact settings follow Sarvam's Pipecat guide."""

import httpx
from pipecat.services.anthropic.llm import AnthropicLLMService
from pipecat.services.sarvam.llm import SarvamLLMService
from pipecat.services.sarvam.stt import SarvamRealtimeSTTService
from pipecat.services.sarvam.tts import SarvamTTSService

from ..settings import Secrets

MIC_RATE = 16000
VOICE_RATE = 24000
TTS_MODEL = "bulbul:v4-flash"
# How long the person must be silent before Sarvam says they have finished.
SILENCE_MS = 500


def build_stt(secrets: Secrets, sample_rate: int = MIC_RATE, keyterms: list[str] | None = None):
    return SarvamRealtimeSTTService(
        api_key=secrets.sarvam_api_key,
        base_url=f"{secrets.sarvam_ws}/speech-to-text-realtime/ws",
        endpointing="vad",  # Sarvam decides when the person has finished; no second VAD
        sample_rate=sample_rate,
        keyterms=[k[:64] for k in keyterms or [] if k] or None,
        settings=SarvamRealtimeSTTService.Settings(
            model="saaras:v4",
            language=None,  # detect per sentence, so Hindi, Hinglish and English all work
            mode="codemix",
            stream_type="fast",
            silence_duration_ms=SILENCE_MS,
        ),
    )


def build_tts(secrets: Secrets, voice: str, sample_rate: int = VOICE_RATE):
    return SarvamTTSService(
        api_key=secrets.sarvam_api_key,
        url=f"{secrets.sarvam_ws}/text-to-speech/ws",
        sample_rate=sample_rate,
        settings=SarvamTTSService.Settings(
            model=TTS_MODEL, voice=voice, language="hi-IN", pace=1.0, min_buffer_size=30
        ),
    )


def build_llm(secrets: Secrets, system: str | None = None, *, thinking: bool = False):
    """The talking model by default. With thinking=True, the slower one for after the call."""
    max_tokens = 4000 if thinking else 600  # room for a full tool call
    if secrets.llm_provider == "anthropic":
        return AnthropicLLMService(
            api_key=secrets.anthropic_api_key,
            settings=AnthropicLLMService.Settings(
                model=secrets.anthropic_model,
                max_tokens=max_tokens,
                system_instruction=system,
                enable_prompt_caching=not thinking,
            ),
        )
    return SarvamLLMService(
        api_key=secrets.sarvam_api_key,
        base_url=f"{secrets.sarvam_http}/v2",
        settings=SarvamLLMService.Settings(
            model=secrets.sarvam_llm_model,
            # "none" makes the first word fast. After the call, accuracy matters more.
            reasoning_effort="low" if thinking else "none",
            max_tokens=max_tokens,
            system_instruction=system,
        ),
    )


class VoiceError(Exception):
    """A voice sample failed. The message is safe to show in the dashboard."""


async def voice_sample(secrets: Secrets, voice: str, text: str) -> bytes:
    """One WAV of the voice saying the text."""
    import base64

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            res = await client.post(
                f"{secrets.sarvam_http}/text-to-speech",
                headers={"api-subscription-key": secrets.sarvam_api_key},
                json={
                    "text": text,
                    "target_language_code": "hi-IN",
                    "speaker": voice,
                    "model": TTS_MODEL,
                    "speech_sample_rate": VOICE_RATE,
                    "enable_preprocessing": True,
                },
            )
    except httpx.HTTPError as e:
        raise VoiceError(f"Sarvam tak connection nahi ho paya ({type(e).__name__}).") from e
    if res.status_code in (401, 403):
        raise VoiceError("Sarvam ne key accept nahi ki. .env mein SARVAM_API_KEY check karo.")
    if res.status_code == 402:
        raise VoiceError("Sarvam ke credits khatam ho gaye hain. Dashboard se recharge karo.")
    if res.status_code != 200:
        raise VoiceError(f"Sarvam ne error diya (code {res.status_code}). Thodi der baad try karo.")
    return base64.b64decode(res.json()["audios"][0])
