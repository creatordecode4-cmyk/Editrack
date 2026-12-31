"""A stand-in for Sarvam's servers, so the whole app can be tested without a key or money.

It speaks the same wire format, but it does not understand speech: when it hears a loud sound it
returns the next line of `state.says`. Run it alone with: uv run python -m tests.fake_sarvam
"""

import array
import asyncio
import base64
import io
import json
import math
import wave

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse, StreamingResponse


class State:
    def __init__(self):
        self.reset()

    def reset(self):
        self.says: list[str] = []  # what the person "says", one line per burst of sound
        self.llm_delay = 0.05
        self.llm_status = 200
        self.review: dict | str = {}
        self.requests: list[dict] = []  # LLM requests received
        self.spoken: list[str] = []  # text sent to the voice
        self.stt_params: dict = {}
        self.tts_config: dict = {}


state = State()
app = FastAPI()
KEY = "test-key"


def tone(seconds: float, rate: int) -> bytes:
    return array.array(
        "h", (int(8000 * math.sin(i * 2 * math.pi * 220 / rate)) for i in range(int(seconds * rate)))
    ).tobytes()


def loud(pcm: bytes) -> bool:
    samples = array.array("h", pcm[: len(pcm) // 2 * 2])
    return bool(samples) and sum(abs(s) for s in samples) / len(samples) > 400


@app.websocket("/speech-to-text-realtime/ws")
async def stt(ws: WebSocket):
    if ws.headers.get("api-subscription-key") != KEY:
        await ws.close()
        return
    await ws.accept()
    state.stt_params = dict(ws.query_params)
    rate = int(ws.query_params.get("sample_rate", 16000))
    need_silence = float(ws.query_params.get("silence_duration_ms", 500)) / 1000
    await ws.send_json({"event": "session.begin", "request_id": "fake"})
    talking, quiet, heard, line, partial_sent = False, 0.0, 0.0, "", False
    try:
        while True:
            message = json.loads(await ws.receive_text())
            if message["event"] == "ping":
                await ws.send_json({"event": "pong"})
            if message["event"] != "audio_input":
                continue
            pcm = base64.b64decode(message["audio"])
            secs = len(pcm) / 2 / rate
            if loud(pcm):
                quiet = 0.0
                if not talking and state.says:
                    talking, heard, partial_sent = True, 0.0, False
                    line = state.says.pop(0)
                    await ws.send_json({"event": "vad.speech_start"})
                heard += secs
                if talking and heard > 0.3 and not partial_sent:
                    partial_sent = True
                    part = " ".join(line.split()[: max(2, len(line.split()) // 2)])
                    await ws.send_json({"event": "transcript.partial", "text": part, "language": "hi-IN"})
            elif talking:
                quiet += secs
                if quiet >= need_silence:
                    talking = False
                    await ws.send_json({"event": "vad.speech_end"})
                    await asyncio.sleep(0.05)
                    await ws.send_json({"event": "transcript.final", "text": line, "language": "hi-IN"})
    except (WebSocketDisconnect, RuntimeError):
        pass


@app.websocket("/text-to-speech/ws")
async def tts(ws: WebSocket):
    if ws.headers.get("api-subscription-key") != KEY:
        await ws.close()  # before accept, so the client gets HTTP 403
        return
    await ws.accept()
    rate, text = 24000, ""
    try:
        while True:
            message = json.loads(await ws.receive_text())
            if message["type"] == "config":
                state.tts_config = message["data"]
                rate = int(message["data"].get("speech_sample_rate", rate))
            elif message["type"] == "text":
                text += message["data"]["text"]
            elif message["type"] == "flush":
                if text.strip():
                    state.spoken.append(text.strip())
                    audio = tone(min(4.0, 0.3 + len(text) * 0.02), rate)
                    for i in range(0, len(audio), 9600):
                        await ws.send_json({"type": "audio", "data": {
                            "audio": base64.b64encode(audio[i : i + 9600]).decode(),
                            "content_type": "audio/wav"}})  # fmt: skip
                text = ""
                await ws.send_json({"type": "event", "data": {"event_type": "final"}})
    except (WebSocketDisconnect, RuntimeError):
        pass


@app.post("/text-to-speech")
async def sample(request: Request):
    if request.headers.get("api-subscription-key") != KEY:
        return JSONResponse({"error": {"code": "invalid_api_key"}}, 403)
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(tone(0.5, 24000))
    return {"audios": [base64.b64encode(out.getvalue()).decode()]}


def reply_to(said: str, body: dict) -> tuple[str, tuple[str, dict] | None]:
    """A tiny rule-based "model": (words, tool call)."""
    if body["messages"][-1]["role"] == "tool":
        return "ठीक है जी, note कर लिया।", None
    if "meeting" in said:
        return "", ("book_meeting", {"datetime": "2099-01-05 16:00", "topic": "Ad video"})
    if "recording band" in said:
        return "", ("stop_recording", {})
    if "bye" in said:
        return "धन्यवाद जी, नमस्ते!", ("end_call", {"outcome": "not_interested"})
    if "price" in said:
        return "Price मैं confirm करके बताऊँगी जी। आपका budget क्या है?", None
    return "अच्छा जी। आप क्या बेचते हैं और customers कैसे आते हैं? " * 2, None


@app.post("/v2/chat/completions")
async def chat(request: Request):
    body = await request.json()
    state.requests.append(body)
    if state.llm_status != 200:
        return JSONResponse({"error": {"message": "down", "code": "x"}}, state.llm_status)
    if not body.get("stream"):
        text = state.review if isinstance(state.review, str) else json.dumps(state.review)
        return {"id": "r", "object": "chat.completion", "created": 0, "model": "m", "choices": [
            {"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": text}}
        ]}  # fmt: skip
    said = next((str(m["content"]) for m in reversed(body["messages"]) if m["role"] == "user"), "")
    words, tool = reply_to(said.lower(), body)

    async def stream():
        def chunk(delta, finish=None, usage=None):
            return "data: " + json.dumps({
                "id": "c", "object": "chat.completion.chunk", "created": 0, "model": "m",
                "choices": [] if usage else [{"index": 0, "delta": delta, "finish_reason": finish}],
                "usage": usage}) + "\n\n"  # fmt: skip

        await asyncio.sleep(state.llm_delay)
        yield chunk({"role": "assistant", "content": ""})
        for word in words.split(" ") if words else []:
            yield chunk({"content": word + " "})
            await asyncio.sleep(0.005)
        if tool:
            yield chunk({"tool_calls": [{"index": 0, "id": "t1", "type": "function", "function": {
                "name": tool[0], "arguments": json.dumps(tool[1])}}]})  # fmt: skip
        yield chunk({}, "tool_calls" if tool else "stop")
        yield chunk({}, usage={"prompt_tokens": 1000, "completion_tokens": 20, "total_tokens": 1020})
        yield "data: [DONE]\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream")


@app.post("/control")
async def control(request: Request):
    """Used by the browser check, which runs this server as a separate process."""
    for key, value in (await request.json()).items():
        setattr(state, key, value)
    return {"spoken": state.spoken, "left": state.says, "llm_requests": len(state.requests)}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=9100, log_level="warning")
