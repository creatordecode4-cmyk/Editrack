"""Web server: login, practice calls and saved results."""

import asyncio
import hashlib
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Response, WebSocket
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from loguru import logger
from pydantic import BaseModel, Field

from . import auth, db, prompts
from .settings import DATA, load_agency, load_secrets
from .voice.services import VoiceError, voice_sample
from .voice.session import PracticeSession

WEB = Path(__file__).parent / "web"
TOKEN_SECS = 60

waiting: dict[str, PracticeSession] = {}  # one-time token -> call that has not connected yet
background: set[asyncio.Task] = set()


def _in_background(coro):
    task = asyncio.create_task(coro)
    background.add(task)
    task.add_done_callback(background.discard)


async def _clean_recordings():
    while True:
        try:
            if gone := db.delete_old_recordings(load_agency().recording_days):
                logger.info("Deleted {} old recordings", gone)
        except Exception as e:
            logger.error("Recording clean-up failed: {}", e)
        await asyncio.sleep(6 * 3600)


@asynccontextmanager
async def lifespan(_app):
    db.init()
    _in_background(_clean_recordings())
    yield
    for task in list(background):
        task.cancel()


app = FastAPI(title="AI Calling Agent", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
logged_in = [Depends(auth.require_login)]


class Login(BaseModel):
    password: str = Field(max_length=200)


class Lead(BaseModel):
    name: str = Field("", max_length=60)
    business: str = Field("", max_length=200)
    service: str = Field("", max_length=40)
    notes: str = Field("", max_length=500)


class PracticeRequest(BaseModel):
    role: Literal["agent", "client"]
    voice: str = Field(max_length=60)
    mood: str = Field("busy", max_length=40)
    lead: Lead = Lead()


class VoiceRequest(BaseModel):
    voice: str = Field(max_length=60)


def _check_voice(agency, voice: str):
    if voice not in {v["id"] for v in agency.voices}:
        raise HTTPException(400, "Ye voice config/agency.yaml mein nahi hai.")


@app.post("/api/login")
async def login(body: Login, response: Response):
    expected = load_secrets().dashboard_password
    if not expected:
        raise HTTPException(503, ".env file mein DASHBOARD_PASSWORD daalo, phir app restart karo.")
    if not auth.check_password(body.password, expected):
        raise HTTPException(401, "Password galat hai.")
    # "secure" is left off because Phase 1 runs on http://localhost only.
    response.set_cookie(
        auth.COOKIE, auth.new_cookie(), max_age=auth.MAX_AGE, httponly=True, samesite="strict"
    )
    return {"ok": True}


@app.get("/api/setup", dependencies=logged_in)
async def setup():
    agency = load_agency()
    return {
        "problems": load_secrets().problems(),
        "missing": agency.missing(),
        "agent_name": agency.agent_name,
        "voices": agency.voices,
        "services": [{"id": s["id"], "name": s["name"]} for s in agency.services],
        "moods": list(prompts.moods()),
        "max_minutes": agency.max_minutes,
    }


@app.post("/api/voice-sample", dependencies=logged_in)
async def sample(body: VoiceRequest):
    agency, keys = load_agency(), load_secrets()
    _check_voice(agency, body.voice)
    text = prompts.opening(agency, {})
    # Saved on disk, so hearing the same sample twice costs nothing.
    name = hashlib.sha256(f"{body.voice}|{text}".encode()).hexdigest()[:20]
    path = DATA / "samples" / f"{name}.wav"
    if not path.exists():
        if not keys.sarvam_api_key:
            raise HTTPException(503, keys.problems()[0])
        try:
            audio = await voice_sample(keys, body.voice, text)
        except VoiceError as e:
            raise HTTPException(502, str(e)) from e
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(audio)
    return FileResponse(path, media_type="audio/wav")


@app.post("/api/practice", dependencies=logged_in)
async def practice(body: PracticeRequest):
    agency, keys = load_agency(), load_secrets()
    if problems := keys.problems():
        raise HTTPException(503, " ".join(problems))
    _check_voice(agency, body.voice)
    if body.mood not in prompts.moods():
        raise HTTPException(400, "Ye mood prompts/moods.yaml mein nahi hai.")
    # The lead's words are pretend here, so the agent gives a practice answer about their source.
    lead = {**body.lead.model_dump(), "consent_type": "inquiry", "consent_source": "our website form"}
    session = PracticeSession(
        keys, agency, role=body.role, voice=body.voice, mood=body.mood, lead=lead
    )
    for token, old in list(waiting.items()):
        if time.monotonic() - old.created > TOKEN_SECS:
            del waiting[token]
    waiting[session.token] = session
    return {"call_id": session.id, "token": session.token}


@app.websocket("/ws/practice")
async def practice_socket(websocket: WebSocket, token: str = ""):
    session = waiting.pop(token, None)  # works once
    if not session or time.monotonic() - session.created > TOKEN_SECS:
        await websocket.close(code=1008)
        return
    await websocket.accept()
    try:
        await session.run(websocket)
    finally:
        _in_background(session.after_call())


@app.get("/api/calls", dependencies=logged_in)
async def calls():
    return db.recent_calls()


@app.get("/api/calls/{call_id}", dependencies=logged_in)
async def call(call_id: str):
    found = db.call_detail(call_id)
    if not found:
        raise HTTPException(404, "Ye call nahi mili.")
    return found


@app.get("/api/calls/{call_id}/recording", dependencies=logged_in)
async def recording(call_id: str):
    found = db.rows("SELECT recording_path FROM calls WHERE id=?", call_id)
    path = DATA / found[0]["recording_path"] if found and found[0]["recording_path"] else None
    if not path or not path.exists():
        raise HTTPException(404, "Is call ki recording nahi hai.")
    return FileResponse(path, media_type="audio/wav")


app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
