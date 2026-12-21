"""Small, conservative grammar shared by answer and reference extraction."""
from dataclasses import dataclass
import re

from .schema import Evidence

# A documented verb vocabulary, never entity/product-specific matches.
VERBS = {word: base for base, word in (
    ("support", "supports"), ("offer", "offers"), ("accept", "accepts"),
    ("require", "requires"), ("include", "includes"), ("provide", "provides"),
    ("allow", "allows"), ("permit", "permits"),
)}
VERBS.update({base: base for base in list(VERBS.values())})
VERB_PATTERN = "|".join(VERBS)
PREDICATE = re.compile(
    rf"(?P<subject>.+?)\s+(?:(?P<negative>does not|do not)\s+)?"
    rf"(?P<verb>{VERB_PATTERN})\s+(?P<object>.+)", re.IGNORECASE,
)
CONTINUATION = re.compile(
    rf"(?:(?:does not|do not)\s+)?(?:{VERB_PATTERN})\s+", re.IGNORECASE,
)
UNSAFE = re.compile(
    r"\b(or|nor|if|unless|except|only|all|some|every|any|no|never|always|"
    r"sometimes|usually|may|must|might|can|could|should|would|will|"
    r"before|after|during|until|since|when|where|which|who|that|"
    r"not|both|either|neither|it|its|they|their|he|she|we|you|i|this|these|those|"
    r"someone|somebody|something|anyone|anybody|anything|everyone|everybody|"
    r"everything|nobody|nothing|one|another|others|each|none|me|him|her|us|them|"
    r"my|your|his|our|mine|yours|hers|ours|theirs|myself|yourself|himself|"
    r"herself|itself|ourselves|yourselves|themselves)\b",
    re.IGNORECASE,
)
WORD = r"[^\W\d_]+(?:[-'][^\W\d_]+)*"
NOUN = re.compile(rf"(?:the\s+)?{WORD}", re.IGNORECASE)


@dataclass(frozen=True)
class Clause:
    subject: str
    verb: str
    object: str
    negative: bool
    claim: str
    source: Evidence
    condition: str | None = None

    @property
    def key(self) -> tuple[str, str, str]:
        return (normalize(self.subject), self.verb, normalize(self.object))


def normalize(text: str) -> str:
    return " ".join(text.casefold().split())


def sentences(text: str) -> list[Evidence]:
    result: list[Evidence] = []
    for match in re.finditer(r"[^.!?]+(?:[.!?]+|$)", text):
        raw = match.group()
        start = match.start() + len(raw) - len(raw.lstrip())
        end = match.end() - len(raw) + len(raw.rstrip())
        if start < end:
            result.append(Evidence(sentence_id=len(result) + 1, start=start, end=end, text=text[start:end]))
    return result


def noun(text: str) -> bool:
    return NOUN.fullmatch(text) is not None and UNSAFE.search(text) is None


def extract(source: Evidence) -> list[Clause] | None:
    """None means unresolved scope, never a successful empty extraction."""
    body = " ".join(source.text.rstrip(".!?").split())
    if source.text.endswith("?") or normalize(body) in {"hello", "hi", "thanks", "thank you"}:
        return []
    copula = re.fullmatch(
        r"(.+?) (is|are) (not )?available(?: only with (.+))?", body, re.IGNORECASE,
    )
    if copula:
        subject, verb, negation, condition = copula.groups()
        if negation and condition:
            return None  # Negation may scope over availability or the restriction.
        if not noun(subject) or (condition is not None and not noun(condition)):
            return None
        return [Clause(subject, "be", "available", bool(negation), body + ".", source,
                       normalize(condition) if condition else None)]
    parts = re.split(r"\s+but\s+", body, flags=re.IGNORECASE)
    clauses = []
    subject = ""
    for part in parts:
        if subject and CONTINUATION.match(part):
            part = f"{subject} {part}"
        match = PREDICATE.fullmatch(part)
        if match is None:
            return None
        subject, verb, obj = match.group("subject", "verb", "object")
        negative = match.group("negative") is not None
        if not noun(subject):
            return None
        objects = re.split(r"\s+and\s+", obj, flags=re.IGNORECASE)
        if negative and len(objects) > 1:
            return None  # Shared negation is not distributed automatically.
        if not all(noun(item) for item in objects):
            return None
        for item in objects:
            clauses.append(Clause(subject, VERBS[verb.casefold()], item, negative,
                                  f"{subject} {match.group('negative') + ' ' if negative else ''}{verb} {item}.", source))
    return clauses


def possibly_related(source: Evidence, clause: Clause) -> bool:
    """Lexical overlap only blocks decisions; it can never prove a fact."""
    tokens = {VERBS.get(word, "be" if word in {"is", "are"} else word)
              for word in re.findall(WORD, source.text.casefold())}
    required = set(re.findall(WORD, normalize(clause.subject + " " + clause.object)))
    required.add(clause.verb)
    return required <= tokens
