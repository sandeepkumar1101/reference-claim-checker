import json
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]


def run_cli(reference, answer):
    return subprocess.run(
        [sys.executable, "-m", "claim_checker", "--reference", str(reference), "--answer", str(answer)],
        capture_output=True, text=True, timeout=15,
    )


def assert_expected(report, expected):
    assert report["summary"] == expected["summary"]
    assert len(report["claims"]) == len(expected["claims"])
    for actual, wanted in zip(report["claims"], expected["claims"], strict=True):
        for key, value in wanted.items():
            assert actual[key] == value
        assert actual["explanation"]


def assert_slices(report, reference, answer):
    for claim in report["claims"]:
        span = claim["answer_span"]
        assert answer[span["start"]:span["end"]] == span["text"]
        for span in claim["evidence"]:
            assert reference[span["start"]:span["end"]] == span["text"]


def test_company_cli():
    directory = ROOT / "examples/company"
    result = run_cli(directory / "reference.txt", directory / "answer.txt")
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    report = json.loads(result.stdout)
    expected = json.loads((directory / "expected.json").read_text())
    assert_expected(report, expected)
    assert_slices(report, (directory / "reference.txt").read_text(), (directory / "answer.txt").read_text())


def check_text(tmp_path, reference, answer):
    reference_path = tmp_path / "reference.txt"
    answer_path = tmp_path / "answer.txt"
    reference_path.write_bytes(reference.encode("utf-8"))
    answer_path.write_bytes(answer.encode("utf-8"))
    result = run_cli(reference_path, answer_path)
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    report = json.loads(result.stdout)
    assert_slices(report, reference, answer)
    return report


def test_missing_condition_is_not_unconditional_support(tmp_path):
    report = check_text(tmp_path, "Refunds are available only with approval.", "Refunds are available.")
    claim, = report["claims"]
    assert (claim["verdict"], claim["reason_code"], claim["review_required"]) == (
        "NOT_MENTIONED", "MISSING_CONDITION", True,
    )
    assert claim["evidence"][0]["text"] == "Refunds are available only with approval."


def test_conflicting_evidence_requests_review_in_either_order(tmp_path):
    passages = ["Acme supports Java.", "Acme does not support Java."]
    for reference in (" ".join(passages), " ".join(reversed(passages))):
        report = check_text(tmp_path, reference, "Acme supports Java.")
        claim, = report["claims"]
        assert (claim["verdict"], claim["reason_code"], claim["review_required"]) == (
            "NOT_MENTIONED", "CONFLICTING_EVIDENCE", True,
        )
        assert {e["text"] for e in claim["evidence"]} == set(passages)
        assert [e["sentence_id"] for e in claim["evidence"]] == [1, 2]


def test_nonfactual_answer_has_no_claims(tmp_path):
    report = check_text(tmp_path, "Acme supports Java.", "Hello! Does Acme support Java? Thanks.")
    assert report["claims"] == []
    assert report["summary"] == {"SUPPORTED": 0, "CONTRADICTED": 0, "NOT_MENTIONED": 0,
                                 "total_claims": 0, "support_rate": None}


def test_unresolved_related_reference_blocks_automatic_support(tmp_path):
    report = check_text(tmp_path, "Acme supports Java. Acme does not support Java unless approved.",
                        "Acme supports Java.")
    claim, = report["claims"]
    assert claim["verdict"] == "NOT_MENTIONED"
    assert claim["reason_code"] == "AMBIGUOUS_SCOPE"
    assert claim["review_required"] is True
    assert len(claim["evidence"]) == 2


@pytest.mark.parametrize("reference,answer,verdict,reason,review", [
    ("The library accepts cards but does not accept cash.", "The library accepts cash.", "CONTRADICTED", "NEGATION_CONFLICT", False),
    ("The library accepts cards.", "The library does not accept cards.", "CONTRADICTED", "NEGATION_CONFLICT", False),
    ("The library does not accept cash.", "The library does not accept cash.", "SUPPORTED", "EXACT_MATCH", False),
    ("Birds require water.", "Birds require water.", "SUPPORTED", "EXACT_MATCH", False),
    ("Acme supports Java.", "Beta supports Java.", "NOT_MENTIONED", "NO_EVIDENCE", False),
    ("Acme offers Java.", "Acme supports Java.", "NOT_MENTIONED", "NO_EVIDENCE", False),
    ("", "Acme supports Java.", "NOT_MENTIONED", "NO_EVIDENCE", False),
    ("", "Acme was founded in 2020.", "NOT_MENTIONED", "AMBIGUOUS_SCOPE", True),
    ("Acme supports Java.", "It supports Java.", "NOT_MENTIONED", "AMBIGUOUS_SCOPE", True),
    ("Acme supports Java.", "Acme supports Java or Ruby.", "NOT_MENTIONED", "AMBIGUOUS_SCOPE", True),
    ("Acme supports Java.", "Acme does not support Java and Ruby.", "NOT_MENTIONED", "AMBIGUOUS_SCOPE", True),
    ("Acme supports Java.", "Acme may support Java.", "NOT_MENTIONED", "AMBIGUOUS_SCOPE", True),
    ("Acme supports Java.", "Acme supports Java unless approved.", "NOT_MENTIONED", "AMBIGUOUS_SCOPE", True),
    ("Acme supports Java only in winter.", "Acme supports Java.", "NOT_MENTIONED", "AMBIGUOUS_SCOPE", True),
    ("Acme supports Java or Ruby.", "Acme supports Java.", "NOT_MENTIONED", "AMBIGUOUS_SCOPE", True),
    ("Acme was founded in 2020.", "Acme was founded in 2020.", "NOT_MENTIONED", "AMBIGUOUS_SCOPE", True),
    ("Refunds are available only with approval.", "Refunds are available only with approval.", "SUPPORTED", "EXACT_MATCH", False),
    ("Refunds are available only with approval.", "Refunds are not available only with approval.", "NOT_MENTIONED", "AMBIGUOUS_SCOPE", True),
    ("Refunds are available only with approval.", "Refunds are available only with consent.", "NOT_MENTIONED", "NO_EVIDENCE", False),
    ("Café accepts euros.", "CAFÉ accepts euros.", "SUPPORTED", "EXACT_MATCH", False),
])
def test_generalization_and_conservative_grammar(tmp_path, reference, answer, verdict, reason, review):
    report = check_text(tmp_path, reference, answer)
    claim, = report["claims"]
    assert (claim["verdict"], claim["reason_code"], claim["review_required"]) == (verdict, reason, review)


def test_coordinated_objects_generalize(tmp_path):
    report = check_text(tmp_path, "The library accepts cards and cash.", "The library accepts cards and cash.")
    assert [c["claim"] for c in report["claims"]] == ["The library accepts cards.", "The library accepts cash."]
    assert [c["verdict"] for c in report["claims"]] == ["SUPPORTED", "SUPPORTED"]
    assert report["claims"][0]["answer_span"] == report["claims"][1]["answer_span"]
    assert report["summary"]["support_rate"] == 1.0


def test_empty_answer(tmp_path):
    report = check_text(tmp_path, "Acme supports Java.", " \r\n\t")
    assert report["claims"] == []
    assert report["summary"]["total_claims"] == 0
    assert report["summary"]["support_rate"] is None
    assert report["metadata"] == {"schema_version": "1.0", "rule_version": "1.0.0",
                                  "policy": "strict", "model_revisions": {}, "engine": "rules"}


def test_unicode_crlf_and_repeated_sentences_keep_original_offsets(tmp_path):
    reference = "  Café accepts\r\n euros.\r\nCafé does not accept coins.\r\n"
    answer = "\r\nCafé accepts euros.\r\nCafé accepts coins.\r\nCafé accepts euros.\r\n"
    report = check_text(tmp_path, reference, answer)
    assert [c["answer_span"]["start"] for c in report["claims"]] == [2, 23, 44]
    assert [c["verdict"] for c in report["claims"]] == ["SUPPORTED", "CONTRADICTED", "SUPPORTED"]
    assert report["claims"][0]["evidence"][0]["text"] == "Café accepts\r\n euros."
    assert report["claims"][1]["evidence"][0]["sentence_id"] == 2


@pytest.mark.parametrize("invalid_bytes", [None, b"\xff\xfe"])
def test_input_errors_are_not_verdicts(tmp_path, invalid_bytes):
    reference = tmp_path / "reference.txt"
    answer = tmp_path / "answer.txt"
    answer.write_text("Acme supports Java.")
    if invalid_bytes is not None:
        reference.write_bytes(invalid_bytes)
    result = run_cli(reference, answer)
    assert result.returncode != 0
    assert result.stdout == ""
    assert "claim-checker:" in result.stderr
    assert ("FileNotFoundError" if invalid_bytes is None else "UnicodeDecodeError") in result.stderr


def test_missing_arguments():
    result = subprocess.run([sys.executable, "-m", "claim_checker"], capture_output=True, text=True)
    assert result.returncode == 2
    assert result.stdout == ""
    assert "--reference" in result.stderr


@pytest.mark.parametrize("name", ["supported", "contradicted", "missing_condition"])
def test_standalone_examples(name):
    directory = ROOT / "examples" / name
    result = run_cli(directory / "reference.txt", directory / "answer.txt")
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report == json.loads((directory / "expected.json").read_text())
    assert_slices(report, (directory / "reference.txt").read_text(), (directory / "answer.txt").read_text())


@pytest.mark.parametrize("reference,answer", [
    ("A company supports Java.", "A company does not support Java."),
    ("An organization supports Java.", "An organization does not support Java."),
    ("Someone supports Java.", "Someone does not support Java."),
    ("Acme supports a language.", "Acme does not support a language."),
])
def test_indefinite_referents_do_not_establish_contradiction(tmp_path, reference, answer):
    report = check_text(tmp_path, reference, answer)
    claim, = report["claims"]
    assert (claim["verdict"], claim["reason_code"], claim["review_required"]) == (
        "NOT_MENTIONED", "AMBIGUOUS_SCOPE", True,
    )
