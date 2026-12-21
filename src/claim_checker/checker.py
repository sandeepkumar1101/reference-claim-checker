"""Exhaustive comparison against the supplied reference only."""
from .rules import Clause, extract, sentences, possibly_related
from .schema import CheckInput, Claim, Evidence, Metadata, Report, Span, Summary, Verdict, Reason


def unique_sources(clauses: list[Clause]) -> list[Evidence]:
    sources = {c.source.sentence_id: c.source for c in clauses}
    return [sources[key] for key in sorted(sources)]


def check(reference: str, answer: str) -> Report:
    inputs = CheckInput(reference=reference, answer=answer)
    reference_clauses: list[Clause] = []
    unresolved_reference = []
    for sentence in sentences(inputs.reference):
        extracted = extract(sentence)
        if extracted is None:
            unresolved_reference.append(sentence)
        else:
            reference_clauses.extend(extracted)
    claims: list[Claim] = []
    for sentence in sentences(inputs.answer):
        source = Span(start=sentence.start, end=sentence.end, text=sentence.text)
        clauses = extract(sentence)
        if clauses is None:
            claims.append(Claim(id=f"C{len(claims) + 1}", claim=sentence.text,
                                answer_span=source, verdict="NOT_MENTIONED", reason_code="AMBIGUOUS_SCOPE",
                                explanation="This sentence is outside the supported grammar; its scope needs review.",
                                review_required=True, evidence=[]))
            continue
        for clause in clauses:
            unresolved = [s for s in unresolved_reference if possibly_related(s, clause)]
            aligned = [r for r in reference_clauses if r.key == clause.key]
            missing_condition = [r for r in aligned if r.condition is not None and clause.condition is None]
            aligned = [r for r in aligned if r.condition == clause.condition]
            support = [r for r in aligned if r.negative == clause.negative]
            conflict = [r for r in aligned if r.negative != clause.negative]
            verdict: Verdict = "SUPPORTED" if support else "CONTRADICTED" if conflict else "NOT_MENTIONED"
            reason: Reason = "EXACT_MATCH" if support else "NEGATION_CONFLICT" if conflict else "NO_EVIDENCE"
            explanation = ("The reference states the same fact." if support else
                           "The reference states the opposite polarity for the same fact." if conflict else
                           "The reference provides no decisive evidence for this claim.")
            evidence = unique_sources(support or conflict)
            review = False
            if support and conflict:
                verdict, reason = "NOT_MENTIONED", "CONFLICTING_EVIDENCE"
                explanation = "The reference both supports and contradicts this same scoped fact."
                evidence = unique_sources(support + conflict)
                review = True
            elif unresolved:
                verdict, reason = "NOT_MENTIONED", "AMBIGUOUS_SCOPE"
                explanation = "A related reference passage has unresolved qualifiers or scope."
                sources = {s.sentence_id: s for s in evidence + unresolved}
                evidence = [sources[key] for key in sorted(sources)]
                review = True
            elif missing_condition:
                verdict, reason = "NOT_MENTIONED", "MISSING_CONDITION"
                explanation = "The reference includes an approval or availability condition omitted from this claim."
                evidence = unique_sources(missing_condition)
                review = True
            claims.append(Claim(id=f"C{len(claims) + 1}", claim=clause.claim, answer_span=source,
                                verdict=verdict, reason_code=reason, explanation=explanation,
                                review_required=review, evidence=evidence))
    total = len(claims)
    supported = sum(c.verdict == "SUPPORTED" for c in claims)
    return Report(metadata=Metadata(), claims=claims, summary=Summary(
        SUPPORTED=supported, CONTRADICTED=sum(c.verdict == "CONTRADICTED" for c in claims),
        NOT_MENTIONED=sum(c.verdict == "NOT_MENTIONED" for c in claims),
        total_claims=total, support_rate=supported / total if total else None,
    ))
