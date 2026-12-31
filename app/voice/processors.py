"""Small pipeline pieces: browser audio format, safety net, slow-reply filler, timings."""

import asyncio
import json
import time

from pipecat.frames.frames import (
    BotStartedSpeakingFrame,
    BotStoppedSpeakingFrame,
    Frame,
    InputAudioRawFrame,
    InterimTranscriptionFrame,
    InterruptionFrame,
    LLMFullResponseEndFrame,
    LLMFullResponseStartFrame,
    LLMTextFrame,
    MetricsFrame,
    OutputAudioRawFrame,
    OutputTransportMessageUrgentFrame,
    ProposedUserStoppedSpeakingFrame,
    TranscriptionFrame,
    TTSAudioRawFrame,
    TTSSpeakFrame,
    UserStoppedSpeakingFrame,
)
from pipecat.metrics.metrics import (
    LLMUsageMetricsData,
    STTUsageMetricsData,
    TTSUsageMetricsData,
)
from pipecat.observers.base_observer import BaseObserver
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor
from pipecat.serializers.base_serializer import FrameSerializer

from .listening import is_do_not_call, should_interrupt
from .services import MIC_RATE, SILENCE_MS


class BrowserSerializer(FrameSerializer):
    """Binary messages are 16-bit mono PCM, text messages are JSON events."""

    MAX_BYTES = MIC_RATE * 2  # one second; the page sends about 20-40 ms at a time

    async def serialize(self, frame: Frame) -> list[str | bytes]:
        if isinstance(frame, InterruptionFrame):
            return [json.dumps({"type": "clear"})]
        if isinstance(frame, OutputAudioRawFrame):
            return [frame.audio]
        if isinstance(frame, OutputTransportMessageUrgentFrame):
            return [] if self.should_ignore_frame(frame) else [
                json.dumps(frame.message, ensure_ascii=False)
            ]
        return []

    async def deserialize(self, data: str | bytes) -> list[Frame]:
        if isinstance(data, bytes) and data and len(data) % 2 == 0 and len(data) <= self.MAX_BYTES:
            return [InputAudioRawFrame(audio=data, sample_rate=MIC_RATE, num_channels=1)]
        return []


class SafetyNet(FrameProcessor):
    """Catches "do not call me" in code, and drops speech once the call is ending.

    It also rescues an early answer. A "haan" while the agent speaks does not interrupt, but when
    it lands on the last words of a question it is the answer, so it is passed on once she stops.
    """

    EARLY_ANSWER_SECS = 1.5

    def __init__(self, session):
        super().__init__()
        self._s = session
        self._agent_speaking = False
        self._early: tuple[float, TranscriptionFrame] | None = None

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, (TranscriptionFrame, InterimTranscriptionFrame)):
            if self._s.closing:
                return
            if isinstance(frame, InterimTranscriptionFrame):
                await self._s.notify({"type": "partial", "text": frame.text})
            elif self._s.selling and is_do_not_call(frame.text):
                await self._s.add_turn("user", frame.text)
                await self.broadcast_interruption()
                await self._s.do_not_call()
                return
            elif self._agent_speaking and not should_interrupt(frame.text):
                self._early = (time.monotonic(), frame)
                return
        elif isinstance(frame, BotStartedSpeakingFrame):
            self._agent_speaking = True
            self._early = None
        elif isinstance(frame, BotStoppedSpeakingFrame):
            self._agent_speaking = False
            early, self._early = self._early, None
            if early and time.monotonic() - early[0] < self.EARLY_ANSWER_SECS:
                await self.push_frame(early[1])
        await self.push_frame(frame, direction)


class SlowReplyFiller(FrameProcessor):
    """Says "ji, ek second" when the model has not started its reply in time."""

    def __init__(self, line: str, session, after: float = 1.8):
        super().__init__()
        self._line = line
        self._s = session
        self._after = after
        self._timer: asyncio.Task | None = None

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, LLMFullResponseStartFrame):
            self._s.just_spoke = False
            await self._stop()
            self._timer = self.create_task(self._wait())
        elif isinstance(frame, LLMTextFrame) and frame.text.strip():
            self._s.just_spoke = True
            await self._stop()
        elif isinstance(frame, (LLMFullResponseEndFrame, InterruptionFrame)):
            await self._stop()
        await self.push_frame(frame, direction)

    async def _wait(self):
        await asyncio.sleep(self._after)
        self._timer = None
        if not self._s.closing:
            await self.push_frame(TTSSpeakFrame(self._line, append_to_context=False))

    async def _stop(self):
        if self._timer:
            timer, self._timer = self._timer, None
            await self.cancel_task(timer)

    async def cleanup(self):
        await self._stop()
        await super().cleanup()


# Sarvam pay-as-you-go prices in rupees, before GST (docs.sarvam.ai/api/pricing, Dec 2026).
STT_PER_MIN = 0.49
TTS_PER_1000_CHARS = 2.00
LLM_PER_MILLION = {"input": 10.0, "cached": 0.25, "output": 25.0}


class CallMeter(BaseObserver):
    """Measures how long each reply took, and what the call used."""

    def __init__(self, on_timing, price_llm: bool):
        super().__init__(observe_every_push=False)
        self._on_timing = on_timing
        self._price_llm = price_llm
        self._t: dict[str, float] = {}
        self._cost = 0.0

    @property
    def cost(self) -> float:
        return round(self._cost, 2)

    def _mark(self, name: str):
        self._t.setdefault(name, time.monotonic())

    async def on_push_frame(self, data):
        frame = data.frame
        if isinstance(frame, ProposedUserStoppedSpeakingFrame):
            # The person may pause and go on, so the last stop is the one that counts.
            self._t = {k: v for k, v in self._t.items() if k == "text"}
            self._t["stop"] = time.monotonic()
        elif isinstance(frame, TranscriptionFrame):
            self._t["text"] = time.monotonic()
        elif isinstance(frame, UserStoppedSpeakingFrame):
            self._mark("turn")
        elif isinstance(frame, LLMTextFrame) and "turn" in self._t and frame.text.strip():
            self._mark("llm")
        elif isinstance(frame, TTSAudioRawFrame) and "llm" in self._t:
            self._mark("tts")
        elif isinstance(frame, BotStartedSpeakingFrame):
            await self._report()
        elif isinstance(frame, MetricsFrame):
            self._count(frame)

    async def _report(self):
        t, self._t = self._t, {}
        if not {"stop", "text", "turn", "llm", "tts"} <= t.keys():
            return  # the opening line, a filler or another fixed line

        def ms(a, b):
            return max(0, round((b - a) * 1000))

        await self._on_timing(
            {
                "stt_ms": ms(t["stop"], t["text"]),
                "llm_ms": ms(t["turn"], t["llm"]),
                "tts_ms": ms(t["llm"], t["tts"]),
                # What the person feels: includes the silence Sarvam waits for.
                "total_ms": ms(t["stop"], time.monotonic()) + SILENCE_MS,
            }
        )

    def _count(self, frame: MetricsFrame):
        for m in frame.data:
            if isinstance(m, STTUsageMetricsData):
                self._cost += m.value.audio_seconds / 60 * STT_PER_MIN
            elif isinstance(m, TTSUsageMetricsData):
                self._cost += m.value / 1000 * TTS_PER_1000_CHARS
            elif isinstance(m, LLMUsageMetricsData) and self._price_llm:
                cached = m.value.cache_read_input_tokens or 0
                self._cost += (
                    (m.value.prompt_tokens - cached) * LLM_PER_MILLION["input"]
                    + cached * LLM_PER_MILLION["cached"]
                    + m.value.completion_tokens * LLM_PER_MILLION["output"]
                ) / 1e6
