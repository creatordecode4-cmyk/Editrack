"""Decide what the person's words mean for turn-taking, before the LLM sees them."""

import re

from pipecat.frames.frames import InterimTranscriptionFrame, TranscriptionFrame
from pipecat.turns.user_start import MinWordsUserTurnStartStrategy

# Small sounds that mean "go on". Alone, they never cut the agent off.
BACKCHANNEL = set(
    "haan han haa ha hmm hm hmmm mm mhm ji jee accha acha achha achchha ok okay okey theek thik hai "
    "sahi right yes yeah yep uh huh oh bilkul "
    "हाँ हां हा हम्म हम्म्म हूँ हूं जी अच्छा ओके ठीक है सही यस राइट बिल्कुल बिलकुल ओह ओ".split()
)
# One of these is enough to stop the agent at once.
STOP_WORDS = set(
    "ruko rukiye rukiyega ruk stop wait suno suniye nahi nahin no listen hello "
    "रुको रुकिए रुकिये रुक स्टॉप वेट सुनो सुनिए सुनिये नहीं नही नो हेलो हैलो".split()
)

_WORD = re.compile(r"[a-z0-9\u0900-\u0963\u0966-\u097f]+")


def words(text: str) -> list[str]:
    return _WORD.findall(text.lower())


def should_interrupt(text: str) -> bool:
    """Whether these words, said while the agent is speaking, should stop it."""
    spoken = words(text)
    if any(w in STOP_WORDS for w in spoken):
        return True
    return len([w for w in spoken if w not in BACKCHANNEL]) >= 2


class HinglishTurnStart(MinWordsUserTurnStartStrategy):
    """Start the person's turn on real words, and ignore "haan" while the agent speaks."""

    def __init__(self, **kwargs):
        super().__init__(min_words=2, use_interim=True, **kwargs)

    async def _handle_transcription(self, frame: TranscriptionFrame | InterimTranscriptionFrame):
        if should_interrupt(frame.text) if self._bot_speaking else words(frame.text):
            await self.report_user_turn_started()
        else:
            await self.trigger_reset_aggregation()


# "Do not call me again", in Roman and Devanagari. The LLM also has a tool for this, but it can
# miss a tool call in Hinglish, and this is the one request that must never be missed.
_CALL = r"(?:call|calls|phone|fone|कॉल|काल|फोन|फ़ोन)"
_NOT = r"(?:mat|na|nahi|nahin|मत|ना|न|नहीं|नही)"
_DO = r"(?:kar\w*|kij\w*|kiy\w*|aan\w*|aay\w*|lag\w*|कर\S*|कीज\S*|किय\S*|आन\S*|आए\S*|आय\S*|लग\S*)"
_DNC = [
    rf"\b{_CALL}\s+(?:\S+\s+)?{_NOT}\s+{_DO}",
    rf"\b{_CALL}\s+{_DO}\s+(?:band|बंद)",
    rf"\b(?:band|बंद)\s+{_DO}\s+(?:\S+\s+){{0,3}}{_CALL}",
    r"\b(?:do not|don't|dont|never|stop)\s+(?:ever\s+)?call(?:ing)?\b",
    r"\b(?:mera|मेरा)\s+(?:number|nambar|नंबर|नम्बर)\s+(?:\S+\s+){0,3}(?:hata|delete|remove|हटा|डिलीट|रिमूव)",
    r"\b(?:remove|delete)\s+my\s+number\b",
]
_DNC_RE = re.compile("|".join(f"(?:{p})" for p in _DNC))
# "Abhi call mat karo, kal karna" asks for another time, so the LLM should handle it.
_RESCHEDULE = re.compile(
    r"(?<!\S)(?:kal|parso|shaam|sham|subah|dopahar|raat|baje|abhi|later|tomorrow|evening|morning|"
    r"कल|परसों|शाम|सुबह|दोपहर|रात|बजे|अभी)(?!\S)"
)
_FOREVER = re.compile(
    r"(?<!\S)(?:dobara|dubara|kabhi|phir|again|ever|never|aage|दोबारा|दुबारा|कभी|फिर|आगे)(?!\S)"
)


def is_do_not_call(text: str) -> bool:
    low = " ".join(re.sub(r"[,.!?।]", " ", text.lower()).split())
    if not _DNC_RE.search(low):
        return False
    return bool(_FOREVER.search(low)) or not _RESCHEDULE.search(low)
