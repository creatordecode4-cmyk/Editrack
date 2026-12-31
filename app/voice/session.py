"""One practice call: builds the pipeline, runs it, and saves what happened."""

import asyncio
import secrets as pysecrets
import time
import wave

from loguru import logger
from pipecat.frames.frames import (
    EndFrame,
    OutputTransportMessageUrgentFrame,
    TTSSpeakFrame,
)
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineParams, PipelineWorker
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import (
    LLMContextAggregatorPair,
    LLMUserAggregatorParams,
)
from pipecat.processors.audio.audio_buffer_processor import AudioBufferProcessor
from pipecat.transports.websocket.fastapi import FastAPIWebsocketParams, FastAPIWebsocketTransport
from pipecat.turns.user_stop import ExternalUserTurnStopStrategy
from pipecat.turns.user_turn_strategies import UserTurnStrategies
from pipecat.workers.runner import WorkerRunner

from .. import db, prompts, review
from ..live import hub
from ..settings import DATA, Agency, Secrets
from .listening import HinglishTurnStart
from .processors import BrowserSerializer, CallMeter, SafetyNet, SlowReplyFiller
from .services import MIC_RATE, VOICE_RATE, build_llm, build_stt, build_tts
from .tools import ToolBox

IDLE_SECS = 10


class PracticeSession:
    """role="agent": the AI sells to you. role="client": you sell and the AI is the client."""

    def __init__(
        self,
        secrets: Secrets,
        agency: Agency,
        *,
        role: str,
        voice: str,
        mood: str = "busy",
        lead: dict | None = None,
        lead_id: int | None = None,
    ):
        self.id = pysecrets.token_hex(8)
        self.token = pysecrets.token_urlsafe(24)
        self.created = time.monotonic()
        self.secrets = secrets
        self.agency = agency
        self.role = role
        self.selling = role == "agent"
        self.voice = voice
        self.mood = mood
        self.lead = lead or {}  # without a phone number: practice must not touch real lists
        self.lead_id = lead_id

        self.lines = prompts.lines(agency, self.lead)
        self.goodbye_line = self.lines["goodbye"] if self.selling else None
        self.tools = ToolBox(self)
        self.closing = False
        self.just_spoke = False  # whether the model's current reply has said anything
        self.outcome: str | None = None
        self._user_spoke = False
        self._idle_count = 0
        self._keep_audio = True
        self._worker: PipelineWorker | None = None
        self._recorder: AudioBufferProcessor | None = None
        self.meter: CallMeter | None = None
        self.live = hub.LiveCall(
            self.id,
            title=prompts.clean(self.lead.get("name"), 60) or "Bina naam ki call",
            role=role,
            mode="practice",
            hang_up=self.hang_up,
        )

    # --- what the tools and the safety net use ---

    def set_outcome(self, outcome: str):
        """The latest wins, but nothing undoes do_not_call, and only that undoes a saved meeting."""
        if self.outcome == "do_not_call":
            return
        if self.outcome == "meeting_booked" and outcome != "do_not_call":
            return
        self.outcome = outcome

    async def notify(self, message: dict):
        """Send an event to the caller's page and to everyone listening."""
        self.live.event(message)
        if self._worker:
            await self._worker.queue_frame(OutputTransportMessageUrgentFrame(message))

    async def add_turn(self, speaker: str, text: str):
        text = text.strip()
        if text:
            db.add_turn(self.id, speaker, text)
            await self.notify({"type": "turn", "speaker": speaker, "text": text})

    async def finish(self, line: str | None = None):
        """Speak one last line that can't be interrupted, then hang up."""
        if self.closing or not self._worker:
            return
        self.closing = True
        frames = []
        if line:
            last = TTSSpeakFrame(line)
            last.interruptible = False
            frames.append(last)
        await self._worker.queue_frames([*frames, EndFrame()])

    async def hang_up(self):
        """The owner pressed "Call kaato": stop at once."""
        self.closing = True
        if self._worker:
            await self._worker.cancel()

    async def do_not_call(self):
        self.set_outcome("do_not_call")
        if self.lead.get("phone"):  # practice calls have none
            db.block_number(self.lead["phone"], self.id)
        await self.finish(self.lines["do_not_call"])

    async def discard_recording(self):
        self._keep_audio = False
        if self._recorder:
            await self._recorder.stop_recording()
        await self.notify({"type": "recording", "on": False})

    async def fail(self, reason: str):
        """A service broke: apologise, leave a callback for the owner, and end."""
        if self.closing:
            return
        logger.error("Call {} failed: {}", self.id, reason)
        await self.notify({"type": "error", "message": _explain(reason)})
        self.set_outcome("failed")
        if self.selling:
            db.insert(
                "meetings", call_id=self.id, kind="callback", at="jaldi se jaldi",
                topic="Call technical dikkat se kat gayi", created_at=db.now(),
            )  # fmt: skip
        await self.finish(self.lines["service_error"])

    # --- the call itself ---

    def _save_audio(self, pcm: bytes, rate: int, channels: int):
        if not self._keep_audio or not pcm:
            return
        folder = DATA / "recordings"
        folder.mkdir(parents=True, exist_ok=True)
        with wave.open(str(folder / f"{self.id}.wav"), "wb") as out:
            out.setnchannels(channels)
            out.setsampwidth(2)
            out.setframerate(rate)
            out.writeframes(pcm)
        db.update_call(self.id, recording_path=f"recordings/{self.id}.wav")

    def _build(self, websocket) -> PipelineWorker:
        s, agency = self.secrets, self.agency
        transport = FastAPIWebsocketTransport(
            websocket=websocket,
            params=FastAPIWebsocketParams(
                audio_in_enabled=True,
                audio_out_enabled=True,
                serializer=BrowserSerializer(),
                audio_out_end_silence_secs=0,
            ),
        )
        if self.selling:
            system = prompts.sales_prompt(agency, self.lead)
            opening = prompts.opening(agency, self.lead)
        else:
            system = prompts.client_prompt(agency, self.mood, self.lead)
            opening = self.lines["client_opening"]

        stt = build_stt(s, keyterms=[agency.agency_name, agency.owner_name, agency.agent_name])
        tts = build_tts(s, self.voice)
        llm = build_llm(s, system)
        self.tools.register(llm)

        # Chat models expect the person to go first, but here the AI opens the call.
        context = LLMContext(
            messages=[{"role": "user", "content": "[The call has connected.]"}],
            tools=self.tools.schema(),
        )
        user, assistant = LLMContextAggregatorPair(
            context,
            user_params=LLMUserAggregatorParams(
                user_turn_strategies=UserTurnStrategies(
                    start=[HinglishTurnStart()],
                    stop=[ExternalUserTurnStopStrategy(timeout=0.2, wait_for_transcript=True)],
                ),
                user_idle_timeout=IDLE_SECS,
                user_turn_stop_timeout=3.0,
            ),
        )
        self._recorder = AudioBufferProcessor(sample_rate=MIC_RATE, num_channels=2)

        async def on_timing(t: dict):
            logger.info(
                "Reply speed: STT {stt_ms} ms, LLM {llm_ms} ms, TTS {tts_ms} ms,"
                " total {total_ms} ms",
                **t,
            )
            db.insert("turn_timings", call_id=self.id, timestamp=db.now(), **t)
            await self.notify({"type": "timing", **t})

        self.meter = CallMeter(on_timing, price_llm=s.llm_provider == "sarvam")
        worker = PipelineWorker(
            Pipeline(
                [
                    transport.input(),
                    stt,
                    SafetyNet(self),
                    user,
                    llm,
                    SlowReplyFiller(self.lines["filler"], self),
                    tts,
                    transport.output(),
                    hub.ListenTap(self.live),
                    self._recorder,
                    assistant,
                ]
            ),
            params=PipelineParams(
                audio_in_sample_rate=MIC_RATE,
                audio_out_sample_rate=VOICE_RATE,
                enable_metrics=True,
                enable_usage_metrics=True,
            ),
            observers=[self.meter],
            enable_rtvi=False,
        )

        @transport.event_handler("on_client_connected")
        async def on_connected(_transport, _ws):
            await self._recorder.start_recording()
            await worker.queue_frame(TTSSpeakFrame(opening))

        @transport.event_handler("on_client_disconnected")
        async def on_disconnected(_transport, _ws):
            await worker.cancel()

        @self._recorder.event_handler("on_audio_data")
        async def on_audio(_processor, pcm, rate, channels):
            await asyncio.to_thread(self._save_audio, pcm, rate, channels)

        @user.event_handler("on_user_turn_stopped")
        async def on_user_turn(_aggregator, _strategy, message):
            if message.content:
                self._user_spoke = True
                self._idle_count = 0
                await self.add_turn("user", message.content)

        @user.event_handler("on_user_turn_idle")
        async def on_idle(_aggregator):
            self._idle_count += 1
            if self._idle_count == 1:
                await worker.queue_frame(TTSSpeakFrame(self.lines["still_there"]))
            else:
                await self.finish(self.goodbye_line)

        @assistant.event_handler("on_assistant_turn_stopped")
        async def on_agent_turn(_aggregator, message):
            await self.add_turn("ai", message.content or "")

        @worker.event_handler("on_pipeline_error")
        async def on_error(_worker, frame):
            # A dropped socket reconnects by itself. A failed reply, or a service that has
            # given up, leaves the person in silence, so the call ends politely.
            source = frame.processor
            if source is llm or (source is not None and not source.is_usable):
                await self.fail(frame.error)
            else:
                logger.warning("Call {}: {}", self.id, frame.error)

        return worker

    async def _time_limit(self):
        await asyncio.sleep(self.agency.max_minutes * 60)
        await self.finish(self.lines["time_over" if self.selling else "client_time_over"])

    async def run(self, websocket):
        """Run until either side hangs up. The review is done afterwards by `after_call`."""
        db.insert(
            "calls", id=self.id, mode="practice", role=self.role, voice=self.voice,
            setup=None if self.selling else self.mood, started_at=db.now(), lead_id=self.lead_id,
        )  # fmt: skip
        hub.calls[self.id] = self.live
        started = time.monotonic()
        limit = None
        try:
            self._worker = self._build(websocket)
            limit = asyncio.create_task(self._time_limit())
            runner = WorkerRunner(handle_sigint=False)
            await runner.add_workers(self._worker)
            await runner.run()
        finally:
            if limit:
                limit.cancel()
            self.closing = True
            self._worker = None
            hub.calls.pop(self.id, None)
            self.live.end()
            db.update_call(
                self.id,
                duration=round(time.monotonic() - started, 1),
                cost_estimate=self.meter.cost if self.meter else None,
                outcome=self.outcome or ("failed" if self._user_spoke else "no_answer"),
            )

    async def after_call(self):
        """Summary and outcome (or a pitch score), from the saved transcript."""
        await review.review_call(self)


def _explain(error: str) -> str:
    low = error.lower()
    if "401" in low or "403" in low or "invalid_subscription_key" in low or "api key" in low:
        return "API key accept nahi hui. .env file mein key check karo, phir app restart karo."
    if "402" in low or "insufficient_quota" in low:
        return "Sarvam ke credits khatam ho gaye hain. Sarvam dashboard se recharge karo."
    if "429" in low:
        return "Bahut zyada requests ho gayi. Ek minute ruk kar dobara try karo."
    return "Ek service se jawab nahi mila. Internet check karke dobara try karo."
