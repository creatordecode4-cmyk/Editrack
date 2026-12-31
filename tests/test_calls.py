"""Whole practice calls through the real app, with the fake Sarvam behind it."""

import asyncio
import json
import time
import wave

import httpx
import pytest
import websockets

from app import db
from app.settings import DATA
from app.voice import session as session_module
from tests.fake_sarvam import state, tone

SILENCE = bytes(640)
VOICE = "aparna_hi_customer"


class Caller:
    """Acts like the browser: always sends mic audio, and plays or drops what arrives."""

    def __init__(self, port):
        self.port = port
        self.events: list[dict] = []
        self.audio_bytes = 0
        self.talk = b""
        self.closed = asyncio.Event()

    async def __aenter__(self):
        self.http = httpx.AsyncClient(base_url=f"http://127.0.0.1:{self.port}", timeout=10)
        assert (await self.http.post("/api/login", json={"password": "test-password"})).status_code == 200
        return self

    async def __aexit__(self, *_):
        for task in getattr(self, "tasks", []):
            task.cancel()
        await self.http.aclose()

    async def start(self, role="agent", **extra):
        res = await self.http.post("/api/practice", json={"role": role, "voice": VOICE, **extra})
        assert res.status_code == 200, res.text
        self.id, token = res.json()["call_id"], res.json()["token"]
        self.url = f"ws://127.0.0.1:{self.port}/ws/practice?token={token}"
        self.ws = await websockets.connect(self.url)
        self.began = time.monotonic()
        self.tasks = [asyncio.create_task(self._mic()), asyncio.create_task(self._listen())]

    async def _mic(self):
        while True:
            piece, self.talk = self.talk[:640], self.talk[640:]
            try:
                await self.ws.send(piece.ljust(640, b"\0") if piece else SILENCE)
            except websockets.ConnectionClosed:
                return
            await asyncio.sleep(0.02)

    async def _listen(self):
        try:
            async for data in self.ws:
                if isinstance(data, bytes):
                    self.audio_bytes += len(data)
                else:
                    self.events.append({**json.loads(data), "at": time.monotonic()})
        finally:
            self.ended_at = time.monotonic()
            self.closed.set()

    def say(self, text, seconds=0.6):
        state.says.append(text)
        self.talk += tone(seconds, 16000)

    async def wait(self, check, timeout=10):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            for e in list(self.events):
                if check(e):
                    return e
            await asyncio.sleep(0.02)
        raise AssertionError(f"never happened. events: {self.events}")

    async def turn(self, speaker, text, timeout=10):
        return await self.wait(
            lambda e: e["type"] == "turn" and e["speaker"] == speaker and text in e["text"], timeout
        )

    async def ended(self, timeout=10):
        await asyncio.wait_for(self.closed.wait(), timeout)

    async def report(self):
        for _ in range(100):
            call = (await self.http.get(f"/api/calls/{self.id}")).json()
            if call["review"] is not None:
                return call
            await asyncio.sleep(0.05)
        raise AssertionError("no review")


async def test_full_sales_call(stack):
    state.review = {"summary": "Client kapde bechte hain.", "outcome": "not_interested",
                    "next_action": "Meeting ki taiyari karo.", "open_questions": ["Price?"], "missed": []}  # fmt: skip
    async with Caller(stack) as c:
        await c.start(lead={"name": "Rahul", "service": "website"})
        await c.turn("ai", "AI assistant")
        c.say("mera kapdon ka business hai")
        await c.turn("user", "kapdon")
        await c.turn("ai", "customers")
        timing = await c.wait(lambda e: e["type"] == "timing")
        assert 500 <= timing["total_ms"] < 2500
        c.say("theek hai meeting rakh lo")
        tool = await c.wait(lambda e: e["type"] == "tool")
        assert tool["name"] == "book_meeting" and tool["result"]["status"] == "saved"
        await c.turn("ai", "note कर लिया")
        c.say("chalo bye")
        await c.ended()
        call = await c.report()
    assert "नमस्ते!" in call["turns"][-1]["text"]  # said once: no second, canned goodbye
    assert not any("शुभ हो" in line for line in state.spoken)
    assert call["outcome"] == "meeting_booked"  # the fake model wrongly ends with not_interested
    assert call["meetings"][0]["at"] == "2099-01-05T16:00+05:30"
    assert call["summary"] == "Client kapde bechte hain." and call["review"]["open_questions"] == ["Price?"]
    assert [t["speaker"] for t in call["turns"]] == ["ai", "user", "ai", "user", "ai", "user", "ai"]
    assert call["cost_estimate"] > 0 and call["timings"] and call["has_recording"]
    with wave.open(str(DATA / "recordings" / f"{c.id}.wav")) as w:
        assert w.getnchannels() == 2 and w.getnframes() / w.getframerate() > 3
    # The settings that Sarvam's guide says matter.
    assert state.stt_params["model"] == "saaras:v4" and state.stt_params["silence_duration_ms"] == "500"
    assert state.tts_config["speaker"] == VOICE
    assert state.requests[0]["reasoning_effort"] == "none"
    assert "AI assistant" in str(state.requests[0]["messages"])


async def test_interrupting_stops_the_voice_but_haan_does_not(stack):
    async with Caller(stack) as c:
        await c.start()
        await asyncio.sleep(0.5)  # the opening lasts 4 seconds in the fake
        c.say("haan ji", 0.4)
        await asyncio.sleep(1.4)
        assert not [e for e in c.events if e["type"] == "clear"]
        began = time.monotonic()
        c.say("ruko ek baat batao", 0.6)
        cleared = await c.wait(lambda e: e["type"] == "clear", 3)
        assert cleared["at"] - began < 0.8
        await c.turn("user", "ruko")
        await c.turn("ai", "customers")
        await c.ws.close()
        call = await c.report()
    assert call["turns"][0]["speaker"] == "ai"


async def test_haan_on_the_last_words_of_a_question_is_an_answer(stack):
    async with Caller(stack) as c:
        await c.start()
        await asyncio.sleep(2.6)  # speech ends near 3.0, is final near 3.6, opening ends at 4
        c.say("haan ji", 0.4)
        await c.turn("user", "haan ji", 4)
        await c.turn("ai", "customers")
        said = [e["text"] for e in c.events if e["type"] == "turn" and e["speaker"] == "ai"]
        assert "दो मिनट बात कर सकते हैं?" in said[0]
        clears = [e["at"] for e in c.events if e["type"] == "clear"]
        assert all(at > c.began + 3.9 for at in clears)  # the 4 second opening was not cut
        await c.ws.close()
        await c.report()


async def test_wrong_key_shows_what_to_fix_and_ends(stack, monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "wrong")
    async with Caller(stack) as c:
        await c.start()
        error = await c.wait(lambda e: e["type"] == "error", 8)
        assert "API key" in error["message"]
        await c.ended(12)
        assert (await c.report())["outcome"] in ("failed", "no_answer")


@pytest.mark.parametrize("while_speaking", [True, False])
async def test_do_not_call_ends_at_once_without_the_model(stack, while_speaking):
    state.review = {"summary": "x", "outcome": "callback"}
    async with Caller(stack) as c:
        await c.start()
        await (asyncio.sleep(0.5) if while_speaking else c.turn("ai", "AI assistant"))
        c.say("mujhe dobara call mat karna")
        await c.turn("user", "call mat karna")
        await c.ended()
        before = [r for r in state.requests if r.get("stream")]
        call = await c.report()
    assert before == []
    assert call["outcome"] == "do_not_call"
    assert [t["speaker"] for t in call["turns"]] == ["ai", "user", "ai"]
    assert "call नहीं आएगी" in call["turns"][-1]["text"]
    # The apology is heard in full before the line drops: 2 to 3 seconds in the fake voice.
    said = next(e["at"] for e in c.events if e["type"] == "turn" and e["speaker"] == "user")
    assert c.ended_at - said > 1.5


async def test_objecting_to_recording_deletes_the_audio(stack):
    async with Caller(stack) as c:
        await c.start()
        await c.turn("ai", "AI assistant")
        c.say("ye recording band karo")
        await c.wait(lambda e: e["type"] == "recording" and not e["on"])
        await c.turn("ai", "note कर लिया")
        await c.ws.close()
        call = await c.report()
    assert not call["has_recording"] and not (DATA / "recordings" / f"{c.id}.wav").exists()
    assert len(call["turns"]) == 3


async def test_role_play_scores_my_pitch(stack):
    tip = {"problem": "Seedha price bola", "try_this": "Aap kya bechte hain?"}
    state.review = {"score": 6, "summary": "Theek thi.", "good": "Achhi opening", "improvements": [tip] * 3,
                    "next_action": "Discovery practice karo."}  # fmt: skip
    async with Caller(stack) as c:
        await c.start(role="client", mood="rude")
        await c.turn("ai", "कौन बोल रहा है")
        c.say("namaste main agency se bol raha hoon")
        await c.turn("ai", "customers")
        # In this mode "call mat karna" is ordinary talk, not an opt-out.
        assert "You are irritated by sales calls" in str(state.requests[0]["messages"])
        assert [t["function"]["name"] for t in state.requests[0]["tools"]] == ["end_call"]
        await c.ws.close()
        call = await c.report()
    assert call["review"]["score"] == 6 and call["review"]["improvements"] == [tip] * 3


async def test_slow_model_gets_a_filler(stack):
    state.llm_delay = 2.6
    async with Caller(stack) as c:
        await c.start()
        await c.turn("ai", "AI assistant")
        c.say("mera kapdon ka business hai")
        await c.turn("ai", "customers", 12)
        assert "जी, एक second।" in state.spoken
        await c.ws.close()
        await c.report()


async def test_model_failure_apologises_and_leaves_a_callback(stack):
    async with Caller(stack) as c:
        await c.start()
        await c.turn("ai", "AI assistant")
        state.llm_status = 401
        c.say("mera kapdon ka business hai")
        error = await c.wait(lambda e: e["type"] == "error")
        assert "API key" in error["message"]
        await c.ended(15)
        call = await c.report()
    assert call["outcome"] == "failed" and call["meetings"][0]["kind"] == "callback"
    assert any("दिक्कत" in s for s in state.spoken)
    assert "transcript neeche hai" in call["summary"]


async def test_silence_is_checked_once_then_the_call_ends(stack, monkeypatch):
    monkeypatch.setattr(session_module, "IDLE_SECS", 1)
    async with Caller(stack) as c:
        await c.start()
        await c.ended(20)
        call = await c.report()
    assert sum("सुन पा रहे" in s for s in state.spoken) == 1
    assert call["outcome"] == "no_answer" and "Mic check" in call["next_action"]
    assert not [r for r in state.requests]  # nothing was spent on the model


async def test_time_limit_ends_the_call(stack, monkeypatch):
    real = session_module.PracticeSession.__init__

    def short(self, *a, **k):
        real(self, *a, **k)
        self.agency.max_minutes = 1 / 60

    monkeypatch.setattr(session_module.PracticeSession, "__init__", short)
    async with Caller(stack) as c:
        await c.start()
        await c.ended(15)
        await c.report()
    assert any("काफ़ी समय" in s for s in state.spoken)


async def test_access_control(stack):
    async with httpx.AsyncClient(base_url=f"http://127.0.0.1:{stack}") as anon:
        for path in ("/api/setup", "/api/calls", "/api/calls/x", "/api/calls/x/recording",
                     "/api/live", "/api/leads", "/api/settings"):  # fmt: skip
            assert (await anon.get(path)).status_code == 401
        body = {"role": "agent", "voice": VOICE}
        assert (await anon.post("/api/practice", json=body)).status_code == 401
        assert (await anon.post("/api/voice-sample", json={"voice": VOICE})).status_code == 401
        for path in ("/api/live/x/listen", "/api/live/x/end", "/api/leads", "/api/leads/1/block", "/api/settings"):
            assert (await anon.post(path, json={})).status_code == 401
        assert (await anon.get("/../.env")).status_code == 404
        for _ in range(10):
            assert (await anon.post("/api/login", json={"password": "no"})).status_code == 401
        assert (await anon.post("/api/login", json={"password": "test-password"})).status_code == 429
    with pytest.raises(websockets.InvalidStatus):
        await websockets.connect(f"ws://127.0.0.1:{stack}/ws/practice?token=guess")


async def test_token_works_once_and_expires(stack):
    async with Caller(stack) as c:
        await c.start()
        with pytest.raises(websockets.InvalidStatus):
            await websockets.connect(c.url)
        await c.ws.close()
        await c.report()
        from app import main

        res = await c.http.post("/api/practice", json={"role": "agent", "voice": VOICE})
        main.waiting[res.json()["token"]].created -= 61
        with pytest.raises(websockets.InvalidStatus):
            await websockets.connect(f"ws://127.0.0.1:{stack}/ws/practice?token={res.json()['token']}")


async def test_voice_sample_and_bad_input(stack):
    async with Caller(stack) as c:
        res = await c.http.post("/api/voice-sample", json={"voice": VOICE})
        assert res.status_code == 200 and res.content[:4] == b"RIFF"
        assert (await c.http.post("/api/voice-sample", json={"voice": "shubh"})).status_code == 400
        assert (await c.http.post("/api/practice", json={"role": "agent", "voice": "x"})).status_code == 400
        bad_mood = {"role": "client", "voice": VOICE, "mood": "x"}
        assert (await c.http.post("/api/practice", json=bad_mood)).status_code == 400


async def test_missing_key_is_explained(stack, monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "")
    async with Caller(stack) as c:
        res = await c.http.post("/api/practice", json={"role": "agent", "voice": VOICE})
        assert res.status_code == 503 and "SARVAM_API_KEY" in res.json()["detail"]


def test_old_recordings_are_deleted():
    path = DATA / "recordings" / "old.wav"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x")
    db.insert("calls", id="old", mode="practice", started_at="2020-01-01T00:00:00.000+00:00",
              recording_path="recordings/old.wav")  # fmt: skip
    assert db.delete_old_recordings(30) == 1
    assert not path.exists() and not db.call_detail("old")["has_recording"]
