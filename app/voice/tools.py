"""Tools the agent can call. Each one saves to the database and tells the dashboard."""

from datetime import datetime

from pipecat.adapters.llm.schemas.function_schema import FunctionSchema
from pipecat.adapters.llm.schemas.tools_schema import ToolsSchema
from pipecat.frames.frames import FunctionCallResultProperties

from .. import db
from ..settings import IST

OUTCOMES = [
    "meeting_booked", "proposal_requested", "verbal_yes", "callback", "not_interested",
    "do_not_call", "no_answer", "voicemail", "failed",
]  # fmt: skip
_TIME = {"type": "string", "description": "Indian time, as YYYY-MM-DD HH:MM"}


def _text(description: str) -> dict:
    return {"type": "string", "description": description}


SALES_TOOLS = [
    FunctionSchema(
        "book_meeting",
        "Save a meeting with the owner, once the person has agreed to a day and time.",
        {"datetime": _TIME, "topic": _text("What the meeting is about")},
        ["datetime", "topic"],
    ),
    FunctionSchema(
        "save_callback",
        "Save a better time to call back, once the person has given one.",
        {"datetime": _TIME},
        ["datetime"],
    ),
    FunctionSchema(
        "save_deal_draft",
        "Save what the person wants when they say yes or ask for a proposal. Not a contract.",
        {
            "service": _text("Which service"),
            "scope": _text("What they want made"),
            "budget": _text("Their budget in their own words, or 'not discussed'"),
            "notes": _text("Anything else the owner needs, including unanswered questions"),
        },
        ["service", "scope", "budget", "notes"],
    ),
    FunctionSchema(
        "request_transfer_to_owner",
        "The person wants to talk to a human now.",
        {"reason": _text("Why")},
        ["reason"],
    ),
    FunctionSchema(
        "mark_do_not_call",
        "The person does not want any more calls. This apologises and ends the call for you.",
        {},
        [],
    ),
    FunctionSchema(
        "stop_recording",
        "The person objects to being recorded. Stops recording and deletes this call's audio.",
        {},
        [],
    ),
    FunctionSchema(
        "end_call",
        "Hang up, after the conversation is over. A goodbye is spoken for you.",
        {"outcome": {"type": "string", "enum": OUTCOMES}},
        ["outcome"],
    ),
]
CLIENT_TOOLS = [
    FunctionSchema("end_call", "Hang up, after you have both said bye.", {}, []),
]

# An outcome that claims something was saved, and the tool that must have saved it.
_NEEDS = {
    "meeting_booked": ("meeting", "book_meeting"),
    "callback": ("callback", "save_callback"),
    "verbal_yes": ("deal", "save_deal_draft"),
}


def parse_time(text: str, now: datetime | None = None) -> datetime:
    """Read an Indian time and insist it is in the future. Raises ValueError otherwise."""
    at = datetime.fromisoformat(str(text).strip().replace("Z", ""))
    at = at.replace(tzinfo=IST) if at.tzinfo is None else at.astimezone(IST)
    if at <= (now or datetime.now(IST)):
        raise ValueError("time is in the past")
    return at


class ToolBox:
    """The tool handlers of one call. `session` is the call they act on."""

    def __init__(self, session):
        self.s = session
        self.saved: list[dict] = []
        self._refused_end = False

    def schema(self) -> ToolsSchema:
        return ToolsSchema(standard_tools=SALES_TOOLS if self.s.selling else CLIENT_TOOLS)

    def register(self, llm):
        for tool in self.schema().standard_tools:
            llm.register_function(tool.name, self._handler(tool.name))

    def _handler(self, name: str):
        async def handle(params):
            result, talk = await self.run(name, dict(params.arguments or {}))
            await params.result_callback(
                result, properties=FunctionCallResultProperties(run_llm=talk)
            )

        return handle

    async def run(self, name: str, args: dict) -> tuple[dict, bool]:
        """Run one tool. Returns its result, and whether the model should speak next."""
        if self.s.closing:
            return {"status": "call_is_ending"}, False
        result, talk = await getattr(self, f"_{name}")(args)
        await self.s.notify({"type": "tool", "name": name, "args": args, "result": result})
        return result, talk

    def _keep(self, kind: str, **details):
        self.saved.append({"kind": kind, **details})

    async def _save_time(self, kind: str, args: dict, topic: str) -> tuple[dict, bool]:
        try:
            at = parse_time(args.get("datetime", ""))
        except ValueError:
            return {
                "status": "error",
                "message": "Not saved. Ask for a clear future day and time, then try again.",
            }, True
        db.insert(
            "meetings", call_id=self.s.id, kind=kind, at=at.isoformat(timespec="minutes"),
            topic=topic, created_at=db.now(),
        )  # fmt: skip
        self._keep(kind, at=at.strftime("%A %d %B, %I:%M %p"), topic=topic)
        return {"status": "saved", "at": at.strftime("%A %d %B, %I:%M %p")}, True

    async def _book_meeting(self, args):
        result, talk = await self._save_time("meeting", args, str(args.get("topic", ""))[:300])
        if result["status"] == "saved":
            self.s.set_outcome("meeting_booked")
        return result, talk

    async def _save_callback(self, args):
        result, talk = await self._save_time("callback", args, "")
        if result["status"] == "saved":
            self.s.set_outcome("callback")
        return result, talk

    async def _save_deal_draft(self, args):
        fields = {k: str(args.get(k, ""))[:1000] for k in ("service", "scope", "budget", "notes")}
        db.insert("deal_drafts", call_id=self.s.id, created_at=db.now(), **fields)
        self._keep("deal", **fields)
        self.s.set_outcome("proposal_requested")
        return {"status": "saved_as_draft", "note": "The owner will send a written quotation."}, True

    async def _request_transfer_to_owner(self, args):
        self._keep("transfer_request", reason=str(args.get("reason", ""))[:300])
        return {
            "status": "not_available",
            "message": "Say the owner cannot join right now and will call. Ask for a good time.",
        }, True

    async def _mark_do_not_call(self, args):
        await self.s.do_not_call()
        return {"status": "saved"}, False

    async def _stop_recording(self, args):
        await self.s.discard_recording()
        return {"status": "recording_stopped_and_deleted"}, True

    async def _end_call(self, args):
        outcome = args.get("outcome")
        if self.s.selling:
            kind, tool = _NEEDS.get(outcome, (None, None))
            # Refused once only, so a confused model can still hang up.
            if kind and not self._refused_end and not any(s["kind"] == kind for s in self.saved):
                self._refused_end = True
                return {"status": "error", "message": f"Nothing saved yet. Call {tool} first."}, True
            if outcome == "do_not_call":
                return await self._mark_do_not_call(args)
            if outcome in OUTCOMES:
                self.s.set_outcome(outcome)
        await self.s.finish(None if self.s.just_spoke else self.s.goodbye_line)
        return {"status": "call_is_ending"}, False
