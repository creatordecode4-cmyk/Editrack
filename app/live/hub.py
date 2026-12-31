"""Live listening: a passive copy of a running call's audio and events.

Publishing never waits. Each listener has its own bounded queues, so a slow or stuck browser loses
its own oldest audio and can never delay the call.
"""

import asyncio
import json
import struct
import time
from collections import deque

from pipecat.frames.frames import (
    Frame,
    InputAudioRawFrame,
    InterruptionFrame,
    OutputAudioRawFrame,
)
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor

CLIENT, AGENT = 0, 1
MAX_AUDIO = 150  # frames, about 2 seconds of both sides
MAX_EVENTS = 500


class Listener:
    def __init__(self):
        self._audio: deque[tuple[int, bytes]] = deque(maxlen=MAX_AUDIO)
        self._events: deque[str] = deque(maxlen=MAX_EVENTS)
        self._wake = asyncio.Event()
        self._closed = False
        self.dropped = 0

    def put_audio(self, track: int, packet: bytes):
        self.dropped += len(self._audio) == MAX_AUDIO  # a full deque drops its oldest item
        self._audio.append((track, packet))
        self._wake.set()

    def put_event(self, text: str):
        self._events.append(text)
        self._wake.set()

    def drop_agent_audio(self):
        kept = [item for item in self._audio if item[0] != AGENT]
        self._audio.clear()
        self._audio.extend(kept)

    def close(self):
        self._closed = True
        self._wake.set()

    async def next(self) -> str | bytes | None:
        """The next message to send, or None once the call is over and everything was sent."""
        while True:
            if self._events:
                return self._events.popleft()
            if self._audio:
                return self._audio.popleft()[1]
            if self._closed:
                return None
            self._wake.clear()
            await self._wake.wait()


class LiveCall:
    """One running call, as seen by listeners."""

    def __init__(self, call_id: str, *, title: str, role: str, mode: str, hang_up):
        self.id = call_id
        self.title = title
        self.role = role
        self.mode = mode
        self.hang_up = hang_up
        self._started = time.monotonic()
        self._turns: list[dict] = []
        self._listeners: set[Listener] = set()

    def info(self) -> dict:
        return {
            "id": self.id, "title": self.title, "role": self.role, "mode": self.mode,
            "seconds": round(time.monotonic() - self._started, 1),
        }  # fmt: skip

    def join(self) -> Listener:
        """Add a listener. It first gets everything said so far."""
        listener = Listener()
        hello = {"type": "hello", **self.info(), "turns": self._turns}
        listener.put_event(json.dumps(hello, ensure_ascii=False))
        self._listeners.add(listener)
        return listener

    def leave(self, listener: Listener):
        self._listeners.discard(listener)

    def event(self, message: dict):
        if message["type"] == "turn":
            self._turns.append(message)
        if self._listeners:
            text = json.dumps(message, ensure_ascii=False)
            for listener in self._listeners:
                listener.put_event(text)

    def audio(self, track: int, frame: InputAudioRawFrame | OutputAudioRawFrame):
        if not self._listeners:
            return
        # Header: which side (1 byte), unused (1 byte), sample rate (2 bytes). Then 16-bit PCM.
        packet = struct.pack("<BxH", track, frame.sample_rate) + frame.audio
        for listener in self._listeners:
            listener.put_audio(track, packet)

    def interrupted(self):
        for listener in self._listeners:
            listener.drop_agent_audio()
        self.event({"type": "clear"})

    def end(self):
        self.event({"type": "ended"})
        for listener in self._listeners:
            listener.close()


class ListenTap(FrameProcessor):
    """Sits after the output, where both sides pass at the speed they are heard."""

    def __init__(self, live: LiveCall):
        super().__init__()
        self._live = live

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if direction == FrameDirection.DOWNSTREAM:
            if isinstance(frame, InputAudioRawFrame):
                self._live.audio(CLIENT, frame)
            elif isinstance(frame, OutputAudioRawFrame):
                self._live.audio(AGENT, frame)
            elif isinstance(frame, InterruptionFrame):
                self._live.interrupted()
        await self.push_frame(frame, direction)


calls: dict[str, LiveCall] = {}
