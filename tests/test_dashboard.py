"""Live listening, leads and settings through the real app."""

import asyncio
import json
import struct
import time

import pytest
import websockets
import yaml

from app import db, main, settings
from app.live import hub
from tests.fake_sarvam import state
from tests.test_calls import VOICE, Caller


async def listen(c, **options):
    token = (await c.http.post(f"/api/live/{c.id}/listen", json={})).json()["token"]
    return await websockets.connect(f"ws://127.0.0.1:{c.port}/ws/listen/{c.id}?token={token}", **options)


async def collect(ws):
    """Everything a listener receives until the call is over."""
    events, sound = [], {0: b"", 1: b""}
    try:
        async for data in ws:
            if isinstance(data, str):
                events.append(json.loads(data))
            else:
                side, rate = struct.unpack("<BxH", data[:4])
                assert rate == {0: 16000, 1: 24000}[side]
                sound[side] += data[4:]
    except websockets.ConnectionClosedError:
        pass
    return events, sound


async def test_listener_hears_both_sides_and_reads_along(stack):
    async with Caller(stack) as c:
        await c.start(lead={"name": "Rahul"})
        await c.turn("ai", "AI assistant")
        assert [x["title"] for x in (await c.http.get("/api/live")).json()] == ["Rahul"]
        ws = await listen(c)  # joins late, after the opening
        heard = asyncio.create_task(collect(ws))
        for _ in range(20):
            await ws.send(b"\x7f\x7f" * 320)  # a listener's sound must go nowhere
        c.say("mera kapdon ka business hai")
        await c.turn("ai", "customers")
        await c.ws.close()
        events, sound = await asyncio.wait_for(heard, 5)
        assert (await c.http.get("/api/live")).json() == []
        assert (await c.http.post(f"/api/live/{c.id}/listen", json={})).status_code == 404
        call = await c.report()
    assert events[0]["type"] == "hello" and "AI assistant" in events[0]["turns"][0]["text"]
    said = [(e["speaker"], e["text"]) for e in events if e["type"] == "turn"]
    assert ("user", "mera kapdon ka business hai") in said and any(s == "ai" for s, _ in said)
    assert events[-1]["type"] == "ended"
    assert max(sound[0]) > 0 and len(sound[1]) > 24000  # half a second or more of the agent
    assert len([t for t in call["turns"] if t["speaker"] == "user"]) == 1


async def test_stuck_listeners_do_not_slow_the_call(stack, monkeypatch):
    never = asyncio.Event()
    real_send = main.WebSocket.send_bytes

    async def stuck(self, data):
        # Only listeners send with send_bytes on a path under /ws/listen.
        if self.url.path.startswith("/ws/listen"):
            await never.wait()
        await real_send(self, data)

    async with Caller(stack) as c:
        await c.start()
        await c.turn("ai", "AI assistant")
        c.say("mera kapdon ka business hai")
        alone = (await c.wait(lambda e: e["type"] == "timing"))["total_ms"]
        await c.turn("ai", "customers")
        monkeypatch.setattr(main.WebSocket, "send_bytes", stuck)
        sockets = [await listen(c) for _ in range(5)]
        await asyncio.sleep(4)  # longer than the 2 to 3 seconds that fit in the queue
        live = hub.calls[c.id]
        assert len(live._listeners) == 5
        assert all(x.dropped > 0 and len(x._audio) <= hub.MAX_AUDIO for x in live._listeners)
        c.events.clear()
        before, began = c.audio_bytes, time.monotonic()
        c.say("mera kapdon ka business hai")
        watched = (await c.wait(lambda e: e["type"] == "timing"))["total_ms"]
        await c.turn("ai", "customers")
        seconds = (c.audio_bytes - before) / 48000
        assert watched < alone + 250
        assert seconds > 1.5 and time.monotonic() - began < seconds + 3
        never.set()
        await c.ws.close()
        await asyncio.gather(*(s.close() for s in sockets))
        await c.report()


async def test_owner_can_end_the_call_from_the_live_page(stack):
    async with Caller(stack) as c:
        await c.start()
        await c.turn("ai", "AI assistant")
        assert (await c.http.post(f"/api/live/{c.id}/end", json={})).status_code == 200
        pressed = time.monotonic()
        await c.ended(5)
        while (await c.http.get("/api/live")).json():
            assert time.monotonic() - pressed < 2
            await asyncio.sleep(0.02)
        await c.report()
        assert (await c.http.post(f"/api/live/{c.id}/end", json={})).status_code == 404


async def test_listen_token_is_for_one_call_once_and_expires(stack):
    async with Caller(stack) as c:
        await c.start()
        base = f"ws://127.0.0.1:{stack}/ws/listen"
        token = (await c.http.post(f"/api/live/{c.id}/listen", json={})).json()["token"]
        for url in (f"{base}/{c.id}", f"{base}/{c.id}?token=guess", f"{base}/other?token={token}"):
            with pytest.raises(websockets.InvalidStatus):
                await websockets.connect(url)
        with pytest.raises(websockets.InvalidStatus):  # the try on "other" used it up
            await websockets.connect(f"{base}/{c.id}?token={token}")
        token = (await c.http.post(f"/api/live/{c.id}/listen", json={})).json()["token"]
        main.listen_tokens[token] = (c.id, time.monotonic() - 61)
        with pytest.raises(websockets.InvalidStatus):
            await websockets.connect(f"{base}/{c.id}?token={token}")
        await c.ws.close()
        await c.report()


def test_queue_drops_the_oldest_sound_but_no_words():
    live = hub.LiveCall("x", title="", role="agent", mode="practice", hang_up=None)
    listener = live.join()
    for i in range(hub.MAX_AUDIO + 40):
        listener.put_audio(i % 2, bytes([i]))
    live.event({"type": "turn", "speaker": "ai", "text": "hi"})
    assert listener.dropped == 40 and listener._audio[0][1] == bytes([40])
    live.interrupted()  # the agent was cut off: her queued sound goes, the client's stays
    assert {side for side, _ in listener._audio} == {hub.CLIENT}
    assert [json.loads(e)["type"] for e in listener._events] == ["hello", "turn", "clear"]


LEAD = {"name": "Rahul", "phone": "98765 00001", "business": "Kapde", "service": "website", "notes": "x",
        "consent_type": "inquiry", "consent_at": "2026-12-30T10:00", "consent_source": "Instagram",
        "consent_proof": "shot 1"}  # fmt: skip


async def test_leads(stack):
    async with Caller(stack) as c:
        for change, code in (
            ({"phone": "123"}, 400), ({"name": " "}, 400), ({"consent_at": ""}, 400),
            ({"consent_at": "2099-01-01T10:00"}, 400), ({"service": "seo"}, 400), ({"consent_type": "x"}, 422),
        ):  # fmt: skip
            assert (await c.http.post("/api/leads", json={**LEAD, **change})).status_code == code
        lead_id = (await c.http.post("/api/leads", json=LEAD)).json()["id"]
        assert (await c.http.post("/api/leads", json={**LEAD, "phone": "+919876500001"})).status_code == 409
        [lead] = [x for x in (await c.http.get("/api/leads")).json() if x["id"] == lead_id]
        assert lead["phone"] == "+919876500001" and lead["consent_at"] == "2026-12-30T10:00+05:30"
        assert not lead["can_call"] and any("GO_LIVE" in r for r in lead["reasons"])
        assert any("DND" in r for r in lead["reasons"])
        for action in ("dnd-checked", "withdraw", "block"):
            assert (await c.http.post(f"/api/leads/{lead_id}/{action}", json={})).status_code == 200
        assert (await c.http.post(f"/api/leads/{lead_id}/call", json={})).status_code == 422
        assert (await c.http.post("/api/leads/999999/block", json={})).status_code == 404
        [lead] = [x for x in (await c.http.get("/api/leads")).json() if x["id"] == lead_id]
        text = " ".join(lead["reasons"])
        assert "DND" not in text and "wapas le li" in text and "do-not-call" in text


async def test_practice_with_a_lead_never_blocks_the_real_number(stack):
    async with Caller(stack) as c:
        body = {**LEAD, "phone": "9876500002", "name": "Meena", "notes": "Diwali launch"}
        lead_id = (await c.http.post("/api/leads", json=body)).json()["id"]
        await c.start(lead_id=lead_id)
        await c.turn("ai", "Meena जी")
        c.say("mujhe dobara call mat karna")
        await c.ended()
        call = await c.report()
        listed = (await c.http.get("/api/calls")).json()
    assert call["outcome"] == "do_not_call" and call["lead_id"] == lead_id
    assert db.blocked_since("+919876500002") is None
    assert next(x for x in listed["calls"] if x["id"] == c.id)["lead_name"] == "Meena"
    assert listed["numbers"]["calls"] >= 1 and listed["numbers"]["answered"] >= 1


async def test_settings_save_and_reach_the_agent(stack):
    original = settings.AGENCY_FILE.read_text(encoding="utf-8")
    try:
        async with Caller(stack) as c:
            form = (await c.http.get("/api/settings")).json()
            assert "test-key" not in json.dumps(form) and form["keys"]["sarvam"] is True
            prices = {s["id"]: s["price_from"] for s in form["services"]}
            body = {k: form[k] or "" for k in (
                "agency_name", "owner_name", "agent_name", "portfolio_link", "meeting_slots", "max_minutes",
                "recording_days", "call_from", "call_until")}  # fmt: skip
            good = {**body, "agency_name": "Naya: Studio #1", "prices": {**prices, "ad_video": 10000}}
            for change in (
                {"prices": {"website": -5}}, {"prices": {"seo": 5}}, {"portfolio_link": "javascript:x"},
                {"call_from": "08:00"}, {"call_until": "22:00"}, {"max_minutes": 9}, {"agent_name": " "},
            ):  # fmt: skip
                assert (await c.http.post("/api/settings", json={**good, **change})).status_code in (400, 422)
            assert settings.AGENCY_FILE.read_text(encoding="utf-8") == original
            assert (await c.http.post("/api/settings", json=good)).status_code == 200
            await c.start()
            await c.turn("ai", "Naya: Studio #1")
            c.say("mera kapdon ka business hai")
            await c.turn("ai", "customers")
            await c.ws.close()
            await c.report()
        saved = settings.AGENCY_FILE.read_text(encoding="utf-8")
        assert "# Aapki agency ki details" in saved and len(yaml.safe_load(saved)["voices"]) == 4
        prompt = str(state.requests[0]["messages"])
        assert "Ad videos: starting price 10000 rupees" in prompt and "Websites: price NOT KNOWN" in prompt
        assert VOICE in saved
    finally:
        settings.AGENCY_FILE.write_text(original, encoding="utf-8")
