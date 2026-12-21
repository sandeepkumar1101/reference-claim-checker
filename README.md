# Reference Claim Checker

A small, deterministic checker for factual claims in an answer against a supplied reference. It runs on CPU without network access after setup. The reference is its only source of evidence.

## Run it

Prerequisites: Python 3.11 and `uv`. From the checkout, install the locked environment once (this step may download dependencies):

```bash
uv sync --locked --python 3.11
source .venv/bin/activate
```

On Windows, activate with `.venv\Scripts\activate` instead. Then run one command:

```bash
python -m claim_checker --reference examples/company/reference.txt --answer examples/company/answer.txt > report.json
```

Inspect the report and run the checks:

```bash
python -m json.tool report.json
python -m pytest -q
python -m mypy
```

The company fixture produces these ordered claims:

| Claim | Verdict | Reason |
| --- | --- | --- |
| The company supports Python. | SUPPORTED | EXACT_MATCH |
| The company supports Java. | CONTRADICTED | NEGATION_CONFLICT |
| The company supports Ruby. | NOT_MENTIONED | NO_EVIDENCE |

There is no need for an API key, model download, GPU, or background service. `claim-checker` is an equivalent installed command. A Python function is also available: `from claim_checker import check`; `check(reference, answer)` returns a validated report.

## Three standalone examples

Each directory contains `reference.txt`, `answer.txt`, and independently specified `expected.json`, checked through the real CLI by pytest.

| Directory | Example | Outcome |
| --- | --- | --- |
| `examples/supported/` | The library accepts cards; the answer says the same. | SUPPORTED |
| `examples/contradicted/` | The library does not accept cash; the answer says it does. | CONTRADICTED |
| `examples/missing_condition/` | Refunds require approval; the answer omits that condition. | NOT_MENTIONED, MISSING_CONDITION, review required |

The third example is the “in-between” case: the policy mentions refunds, but does not support the unconditional answer. Missing evidence is never proof that a claim is false. The combined company fixture additionally demonstrates a wholly missing fact; its expected JSON checks stable fields without freezing explanation wording.

## How it works

1. Preserve the UTF-8 input exactly, including original line endings. Find sentence spans using `.`, `!`, or `?` as boundaries; a final unterminated sentence is accepted.
2. Apply the same bounded grammar to answer sentences and reference sentences. Split clear positive coordinated objects and supported `but` clauses. Keep the entire original sentence as each extracted clause's source.
3. Compare every claim with every parsed reference clause. Normalize case, whitespace, and the listed verb forms; align subject, relationship, object, and condition before comparing polarity.
4. Aggregate all passages. Support plus contradiction for the same scoped fact produces `CONFLICTING_EVIDENCE` with both passages. A related unparsed passage blocks automatic judgment with `AMBIGUOUS_SCOPE`. Lexical overlap is used only to request review, never to prove support or contradiction.
5. Return one Pydantic-validated JSON report. Explanations are fixed descriptions of rule findings, not model-generated assertions.

## Supported grammar

This is a deliberately limited grammar, not a general English parser:

- Subjects and objects are one alphabetic word, optionally preceded by `the`. Indefinite noun phrases (`a`/`an`) and pronouns request review because their referents may differ. Unicode letters, internal hyphens, and apostrophes are accepted. Determiners remain significant: `company` and `the company` are not automatically equated.
- Present-tense verbs: `support`, `offer`, `accept`, `require`, `include`, `provide`, `allow`, and `permit`, plus their third-person singular forms. Entities and product names are not hard-coded.
- Explicit negation: `does not` / `do not` followed by a supported verb.
- Positive object coordination: `The library accepts cards and cash.` yields two claims. Shared negation over coordinated objects is ambiguous and is not split.
- `but` can join complete clauses or reuse the preceding subject: `The library accepts cards but does not accept cash.`
- The narrow availability construction: `<subject> is/are [not] available`, or positive `<subject> is/are available only with <noun>`. Matching conditions can support an identical claim; omitting a reference condition requests review. Negation combined with `only with` is ambiguous and requests review.
- Questions ending in `?` and standalone `hello`, `hi`, `thanks`, or `thank you` are ignored. Other unrecognized sentences remain visible for review, including fragments or opinions that the grammar cannot classify confidently.

Disjunctions, pronouns, modality, quantities, dates, unrestricted conditions, and unfamiliar constructions are not simplified into confident verdicts. An unparsed answer sentence gets `NOT_MENTIONED / AMBIGUOUS_SCOPE` and `review_required: true`, even when its exact wording appears in the reference.

## Report contract

- `claims`: stable IDs (`C1`, `C2`, …) in answer order; reconstructed claim; original `answer_span`; verdict; reason code; explanation; review flag; and evidence array.
- Every span has zero-based, end-exclusive **Python character offsets**, not UTF-8 byte offsets. Its `text` is the exact original source slice. Whitespace between sentences is excluded, but internal whitespace is preserved. Reference evidence also has a sentence ID starting at 1, including nonfactual sentences in the numbering.
- `summary`: counts for all three verdicts, `total_claims`, and `support_rate` (supported / total, or `null` when empty).
- `metadata`: schema version, rule version, strict policy, rules engine, and an empty `model_revisions` mapping because no models are loaded.

`NOT_MENTIONED` covers `NO_EVIDENCE`, `MISSING_CONDITION`, `AMBIGUOUS_SCOPE`, and `CONFLICTING_EVIDENCE`. An empty reference cannot support or contradict claims. An empty or recognized nonfactual answer produces an empty claim list.

Successful checks exit **0**, including contradictions. Invalid UTF-8, unreadable files, validation failures, and runtime failures exit nonzero with diagnostics on stderr, never substitute verdicts. Stdout contains only the completed JSON report. Argument errors exit 2.

## Verification and development

The first acceptance test was run failing before the package implementation. Further changes were exercised through the CLI: generalization to different entities and verbs, reversed negation, missing conditions, conflicting passages in both orders, unresolved scope, empty inputs, Unicode/CRLF source slices, and invalid files. No internal parser functions are mocked by these tests.

Verified locally on Python 3.11.15 on macOS: 38 pytest cases passed with OS-level networking denied, strict mypy passed, and the built wheel ran offline from outside the checkout after installation. These are regression checks, not an accuracy benchmark.

The runtime and development dependencies are pinned in `uv.lock`; the build backend is pinned in `pyproject.toml`. Setup needs downloads on a fresh machine. Once installed, invoke the virtual environment's Python directly for offline runs; `uv sync --locked --offline` also works when the necessary artifacts are cached.

On macOS, an OS-level network-denied check can be reproduced after setup:

```bash
sandbox-exec -p '(version 1) (allow default) (deny network*)' .venv/bin/python -m pytest -q
```

## Limitations and what I would change

This baseline prioritizes traceable decisions within a small grammar. It does not understand paraphrases, numbers, dates, units, implied limits, multiword names, coreference, tables, or missing required facts. Simple punctuation boundaries mishandle abbreviations and decimal numbers. Coordinated idioms can look like independent objects. Conditions spread across sentences or expressed with different vocabulary can escape the related-passage guard. A review flag is not a guarantee that every ambiguity was detected.

With more time, I would build a labelled set of real policy examples and use it to expand claim extraction and qualifier handling, inspecting every false SUPPORTED result. Only then would I add pinned local semantic inference and measure whether it improves the same held-out cases. The larger model/evaluation roadmap is future work; no accuracy or performance targets are claimed here.

The implementation uses separate modules for the JSON contract (`schema.py`), shared extraction (`rules.py`), evidence aggregation (`checker.py`), and CLI I/O (`__main__.py`). The agreed scope and interview decisions are in `.scratch/reference-claim-checker/spec.md`.
