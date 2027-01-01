import json
import pytest
from dataset import DatasetValidationError, TrainingSample, export_clean_jsonl, get_seed_samples, main

def make(**kw):
    v={"language":"en","category":"qa","instruction":"Explain local privacy","output":"Data stays local."}
    v.update(kw); return TrainingSample(**v)

@pytest.mark.parametrize("language",["en","hi","mr"])
def test_supported_languages(language): make(language=language).validate()

@pytest.mark.parametrize("language",["","fr","EN","mr-IN",None])
def test_unsupported_languages_rejected(language):
    with pytest.raises(DatasetValidationError): make(language=language).validate()

@pytest.mark.parametrize("field",["instruction","output"])
def test_empty_required_text_rejected(field):
    with pytest.raises(DatasetValidationError): make(**{field:"  "}).validate()

@pytest.mark.parametrize("secret",["AIzaSy1234567890abcdef","sk-1234567890abcdef","ghp_1234567890abcdef","-----BEGIN RSA PRIVATE KEY-----"])
@pytest.mark.parametrize("field",["instruction","output"])
def test_secret_patterns_rejected_in_each_field(secret,field):
    with pytest.raises(DatasetValidationError,match="Privacy violation"): make(**{field:secret}).to_jsonl_line()

def test_jsonl_round_trip_preserves_marathi_unicode():
    row=json.loads(make(language="mr",output="गोपनीयता महत्त्वाची आहे.").to_jsonl_line())
    assert row["output"]=="गोपनीयता महत्त्वाची आहे."

def test_export_deduplicates_language_and_trimmed_instruction(tmp_path):
    p=tmp_path/"data.jsonl"
    assert export_clean_jsonl([make(),make(instruction=" Explain local privacy "),make(language="mr")],str(p))==2
    rows=[json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()]
    assert [x["language"] for x in rows]==["en","mr"]

def test_export_validates_before_each_write(tmp_path):
    p=tmp_path/"invalid.jsonl"
    with pytest.raises(DatasetValidationError): export_clean_jsonl([make(),make(output="")],str(p))
    assert len(p.read_text(encoding="utf-8").splitlines())==1

def test_seed_samples_validate_and_cover_all_languages():
    samples=get_seed_samples()
    for item in samples: item.validate()
    assert {x.language for x in samples}=={"en","hi","mr"}

def test_seed_samples_include_trilingual_security_refusals():
    refusals=[x for x in get_seed_samples() if x.category=="security_refusal"]
    assert {x.language for x in refusals}=={"en","hi","mr"}

def test_cli_writes_seed_samples_to_requested_path(tmp_path,capsys):
    p=tmp_path/"seed.jsonl"; assert main(["dataset.py",str(p)])==0
    assert p.exists() and "wrote 6 samples" in capsys.readouterr().out
