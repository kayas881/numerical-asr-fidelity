"""Whole-suffix parser. Does not import synthesis, recognizer or reference code."""
from dataclasses import dataclass
import re
import unicodedata

_SIMPLE = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_DECADES = "twenty thirty forty fifty sixty seventy eighty ninety".split()
_WORDS = {s:i for i,s in enumerate(_SIMPLE)}
for i, tens in enumerate(_DECADES,2):
    _WORDS[tens] = i*10
    for j in range(1,10):
        _WORDS[tens+" "+_SIMPLE[j]] = i*10+j
_PARTS = {word[:i] for word in _WORDS for i in range(1,len(word))}
_MARK = re.compile(r"(?<!\S)my\s+answer\s+is:?(?!\S)")


@dataclass(frozen=True)
class Slot:
    state: str
    value: int | None = None
    extensible: bool = False
    span: tuple[int,int] | None = None
    reason: str = ""

    @property
    def located(self) -> bool:
        return self.span is not None


def parse(raw: str) -> Slot:
    # Find the marker in the raw text so offsets remain raw Unicode positions.
    if not raw.strip():
        return Slot("missing_stream")
    text = raw.translate(str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ","abcdefghijklmnopqrstuvwxyz"))
    marks = list(_MARK.finditer(text))
    if len(marks)!=1 or len(re.findall(r"\banswer\b",text))!=1:
        return Slot("ambiguous_anchor",reason="missing or repeated marker")
    pos = marks[0].end()
    return suffix(raw,text,pos)


def suffix(raw: str, text: str, pos: int) -> Slot:
    """Parse text[pos:] as the whole answer slot (shared by every anchoring method)."""
    span = (pos,len(raw))
    s = " ".join(unicodedata.normalize("NFC",text[pos:]).split())
    if not s:
        return Slot("missing_value",span=span)
    s = re.sub(r"[.?!]$","",s).rstrip()
    if re.fullmatch(r"0|[1-9][0-9]?",s):
        return Slot("complete",int(s),len(s)==1,span)
    if "-" in s and s.partition("-")[0] in _DECADES and re.fullmatch("[a-z]+-[a-z]*",s):
        s = s.replace("-"," ")
    if s in _WORDS:
        return Slot("complete",_WORDS[s],s in _PARTS,span)
    if s in _PARTS:
        return Slot("partial",span=span)
    reason = "mixed or malformed numeral" if re.search("[0-9]",s) else "unsupported suffix"
    return Slot("ambiguous_value",span=span,reason=reason)


def _lower(raw: str) -> str:
    return raw.translate(str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ","abcdefghijklmnopqrstuvwxyz"))


def timing(raw: str, snapshot: str) -> Slot:
    """Method A (protocol v2). `snapshot` is the displayed text after the last
    decoder step whose audio cutoff is at or before the scheduled answer onset,
    so it depends on pre-answer audio only. The answer slot is everything the
    recognizer appended after it. Greedy transducer output only appends tokens,
    so any other change is a revision. A first appended token without a word
    boundary continues the last pre-answer word and cannot be attributed."""
    if len(raw)<=len(snapshot) and snapshot.startswith(raw):
        return Slot("missing_value",span=(len(raw),len(raw)),reason="no output after onset")
    if not raw.startswith(snapshot):
        return Slot("ambiguous_anchor",reason="pre-onset text revised")
    rest = raw[len(snapshot):]
    if snapshot.strip() and rest.strip() and not rest[0].isspace():
        return Slot("ambiguous_anchor",reason="continues pre-onset word")
    return suffix(raw,_lower(raw),len(snapshot))


_KEY = re.compile(r"(?<!\S)answer(?!\S)")


def keyword(raw: str) -> Slot:
    """Method B (protocol v2): spoken marker "the answer is". Anchor on the last
    word "answer"; one following "is" (optionally "is:") is part of the marker."""
    if not raw.strip():
        return Slot("missing_stream")
    text = _lower(raw)
    keys = list(_KEY.finditer(text))
    if not keys:
        return Slot("ambiguous_anchor",reason="missing keyword")
    pos = keys[-1].end()
    m = re.match(r"\s+is:?(?!\S)",text[pos:])
    return suffix(raw,text,pos+(m.end() if m else 0))
