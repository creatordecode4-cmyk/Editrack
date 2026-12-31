import asyncio
import os
import shutil
import socket
import tempfile
from pathlib import Path

# Before any app import: a throwaway data folder, and no real keys from .env.
os.environ["CALLING_AGENT_DATA"] = tempfile.mkdtemp(prefix="calling-agent-test-")
# Tests save settings, so they get their own copy of the config file.
_config = Path(tempfile.mkdtemp(prefix="calling-agent-config-")) / "agency.yaml"
shutil.copy(Path(__file__).parent.parent / "config" / "agency.yaml", _config)
os.environ["CALLING_AGENT_CONFIG"] = str(_config)
for name, value in {
    "SARVAM_API_KEY": "test-key", "ANTHROPIC_API_KEY": "", "LLM_PROVIDER": "sarvam",
    "DASHBOARD_PASSWORD": "test-password", "SARVAM_LLM_MODEL": "sarvam-105b",
    "TEST_NUMBERS": "", "CALLER_NUMBER": "", "INQUIRY_CALLS_CONFIRMED": "", "GO_LIVE": "",
}.items():  # fmt: skip
    os.environ[name] = value

import pytest
import uvicorn

from app import auth, db, main
from tests import fake_sarvam


async def _serve(app):
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
    task = asyncio.create_task(server.serve(sockets=[sock]))
    while not server.started:
        await asyncio.sleep(0.02)
    return server, task, sock.getsockname()[1]


@pytest.fixture
async def stack(monkeypatch):
    """The real app, talking to the fake Sarvam. Yields the app's port."""
    fake_sarvam.state.reset()
    auth._fails.clear()
    main.waiting.clear()
    main.listen_tokens.clear()
    fake, fake_task, fake_port = await _serve(fake_sarvam.app)
    monkeypatch.setenv("SARVAM_HTTP_URL", f"http://127.0.0.1:{fake_port}")
    monkeypatch.setenv("SARVAM_WS_URL", f"ws://127.0.0.1:{fake_port}")
    real, real_task, port = await _serve(main.app)
    yield port
    for server in (real, fake):
        server.should_exit = True
    await asyncio.wait_for(asyncio.gather(real_task, fake_task, return_exceptions=True), 15)


@pytest.fixture(autouse=True)
def database():
    db.init()
