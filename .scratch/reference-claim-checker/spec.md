# Reference Claim Checker: take-home baseline

Status: Implemented and verified locally. Public publication remains deferred.

## Goal and delivery

Build Milestone 1 from the user's brief as a locally verified take-home submission. The intended reader is the hiring team evaluating whether it runs, whether its behavior is understandable, whether it was tested, and whether its limitations are explained.

Deliver a Python 3.11 package under src/claim_checker with argparse, Pydantic validation, pyproject.toml, a dependency lockfile, and pytest. Use deterministic rules and the supplied reference as the only evidence. Runtime must work on CPU offline after setup.

Public repository publication is a separate subsequent step. Models, broad semantic inference, the labelled evaluation project, retrieval, a UI, and an API are deferred.

## Agreed behavior

- Preserve the three-verdict contract: SUPPORTED, CONTRADICTED, NOT_MENTIONED. Absence of evidence does not establish contradiction.
- Implement the company fixture exactly, producing Python, Java, and Ruby claims in answer order with EXACT_MATCH, NEGATION_CONFLICT, and NO_EVIDENCE respectively.
- Share extraction rules for answer and reference clauses. Handle simple coordinated objects and a negated predicate without hard-coded entity or product names.
- Compare every claim against every reference clause. Require aligned subject, predicate, object, polarity, and all relevant qualifiers for decisive matches.
- Treat indefinite noun phrases (a/an) and pronouns as unresolved referents; matching wording alone cannot establish entity identity.
- Retain an unparsed factual sentence as an unresolved claim: NOT_MENTIONED / AMBIGUOUS_SCOPE, review_required true. A runtime error must instead fail the command.
- Add the narrow missing-condition case: reference 'Refunds are available only with approval.' and answer 'Refunds are available.' Return NOT_MENTIONED / MISSING_CONDITION, include the original reference sentence, and request review. Broader condition interpretation remains deferred.
- Preserve conflicting evidence about the same scoped fact: NOT_MENTIONED / CONFLICTING_EVIDENCE, with both passages and review required, independent of sentence order.

## Interface and evidence contract

Run python -m claim_checker --reference <UTF-8 file> --answer <UTF-8 file>.

Emit one JSON report on stdout and diagnostics on stderr. Completed checks, including contradictions, exit 0; invalid input and runtime failures exit nonzero.

Preserve original text and line endings. Spans use zero-based, end-exclusive Python character offsets. Reference sentences are numbered from 1. Every evidence span must equal the corresponding source slice.

Each claim has a stable answer-order ID, reconstructed claim text, original answer sentence span, verdict, reason code, explanation, review flag, and evidence array. Claims split from one sentence retain the same source sentence and span.

Include all verdict counts, total claims, support rate (supported / total, or null when total is zero), rule version, active strict policy, and metadata stating that no models are used.

An empty reference yields NOT_MENTIONED for factual claims. An answer without factual claims yields an empty claim list. Document the limited grammar and conservative treatment of unrecognized text.

## Examples and verification

- Save examples/company/reference.txt, answer.txt, and expected.json. Files contain the exact requested single-line texts. The first answer sentence span is [0, 37); the reference sentence span is [0, 54).
- Provide three standalone examples: supported, explicitly contradicted, and the agreed missing-condition example. Save reference, answer, and expected JSON for each.
- Start with a failing CLI test for ordered claims, verdicts, reasons, summary counts, and exact source slices.
- Verify different entities and verbs, reversed negation, empty inputs, original line endings and Unicode offsets, ambiguous grammar, missing conditions, and conflicting evidence in both sentence orders.
- Verify invalid UTF-8 and missing files produce nonzero exits with stderr diagnostics and no misleading verdict report.
- Run the installed CLI, python -m json.tool on its output, and python -m pytest -q offline after setup.

## Documentation and submission answers

README documents setup, the single-command check, test commands, supported grammar, limitations, and one concrete improvement for more time. Describe later milestones as future work without implying they are implemented or measured.

Create root SUBMISSION_ANSWERS.md after implementation and verification, and add /SUBMISSION_ANSWERS.md to .gitignore. Verify it is ignored and excluded from tracked files when Git is initialized.

Answer each submission field truthfully: repository link, live link, what was built and where work stopped, how Codex was used and what was changed or discarded, and what would change with more time. Mark unpublished links as pending or not provided; do not invent URLs, results, or agent history. A live site is not needed when a public repository is subsequently supplied.
