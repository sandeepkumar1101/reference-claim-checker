# Reference Claim Checker

Checks each factual claim in an AI answer against a reference document. Returns JSON with a verdict, explanation, and exact evidence spans. Runs offline after setup; no API key or model needed.

## Run

Requires Python 3.11 and `uv`. From the project folder:

```bash
uv sync --locked --python 3.11
source .venv/bin/activate
python -m claim_checker --reference examples/company/reference.txt --answer examples/company/answer.txt
```

Replace the paths with your own UTF-8 text files. Add `> report.json` to save the output.

## Examples

| Reference | Answer | Verdict |
| --- | --- | --- |
| The library accepts cards. | The library accepts cards. | SUPPORTED |
| The library does not accept cash. | The library accepts cash. | CONTRADICTED |
| Refunds are available only with approval. | Refunds are available. | NOT_MENTIONED — missing condition; needs review |

The [example files](examples/) include expected results. `NOT_MENTIONED` means insufficient evidence, not necessarily false.

## Tests

```bash
python -m pytest -q
```

38 tests pass with networking disabled, covering verdicts, evidence spans, ambiguity, and input errors.

## Limits and next step

Uses simple grammar rules. Paraphrases, dates, quantities, and complex sentences are outside its scope; unfamiliar wording is flagged for review. See [supported grammar](docs/grammar.md).

With more time, I would use labelled policy examples to improve claim extraction and condition handling, focusing on false SUPPORTED results.
