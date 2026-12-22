import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import llm  # noqa: E402

_spec = importlib.util.spec_from_file_location("dedupe", ROOT / "step-02-dedupe.py")
dedupe = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dedupe)

URL = llm.DEFAULT_BASE_URL


@pytest.fixture(autouse=True)
def clean(monkeypatch, tmp_path):
    for v in ("LLM_MODEL", "LLM_BASE_URL", "LLM_API_KEY", "XIAOMI_API_KEY"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setattr(llm, "_HERMES_CONFIG", tmp_path / "missing.yaml")
    monkeypatch.setattr(llm, "_HERMES_ENV_FILES", (tmp_path / "a.env", tmp_path / "b.env"))
    llm._settings.cache_clear()
    yield
    llm._settings.cache_clear()


def write_cfg(tmp_path, monkeypatch, body):
    p = tmp_path / "config.yaml"
    p.write_text(body)
    monkeypatch.setattr(llm, "_HERMES_CONFIG", p)


# --- dedupe ---

def test_norm_and_key_ignore_case_punctuation_whitespace():
    a = {"site": "itviec", "company": "ACME, Inc.", "title": "Python  Dev!"}
    b = {"site": "itviec", "company": "acme inc", "title": "python dev"}
    assert dedupe.key_of(a) == dedupe.key_of(b)
    assert dedupe.key_of({**b, "site": "topdev"}) != dedupe.key_of(b)
    assert dedupe.norm(None) == ""


def test_richer_prefers_description_then_more_fields():
    with_desc = {"description": "x"}
    many = {"a": 1, "b": 2, "c": 3, "description": ""}
    assert dedupe.richer(many, with_desc) is with_desc
    assert dedupe.richer(with_desc, many) is with_desc
    few, more = {"a": 1}, {"a": 1, "b": 2}
    assert dedupe.richer(few, more) is more


# --- llm config ---

def test_defaults_without_env_or_config():
    with pytest.raises(RuntimeError, match="No API key"):
        llm._settings()


def test_env_overrides_config(monkeypatch, tmp_path):
    write_cfg(tmp_path, monkeypatch,
              f"p:\n  base_url: {URL}\n  api_key: cfgkey\n  default: cfg-model\n")
    assert llm._settings() == ("cfg-model", URL, "cfgkey")
    llm._settings.cache_clear()
    monkeypatch.setenv("LLM_MODEL", "env-model")
    monkeypatch.setenv("LLM_BASE_URL", "http://x/v1")
    monkeypatch.setenv("LLM_API_KEY", "envkey")
    assert llm._settings() == ("env-model", "http://x/v1", "envkey")


def test_missing_config_falls_back_to_defaults(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "k")
    assert llm._settings() == (llm.DEFAULT_MODEL, llm.DEFAULT_BASE_URL, "k")


def test_provider_env_var_then_env_file(monkeypatch, tmp_path):
    write_cfg(tmp_path, monkeypatch, f"p:\n  provider: xiaomi\n  base_url: {URL}\n")
    (tmp_path / "b.env").write_text("# c\nXIAOMI_API_KEY='filekey'\n")
    assert llm._resolve_api_key(llm._parse_hermes_block()) == "filekey"
    monkeypatch.setenv("XIAOMI_API_KEY", "procenv")
    assert llm._resolve_api_key(llm._parse_hermes_block()) == "procenv"


def test_key_never_printed(monkeypatch, capsys):
    secret = "sk-test-secret-123"
    monkeypatch.setenv("LLM_API_KEY", secret)
    llm._settings()
    llm.get_model(); llm.get_base_url()
    out = capsys.readouterr()
    assert secret not in out.out + out.err
    monkeypatch.delenv("LLM_API_KEY")
    llm._settings.cache_clear()
    with pytest.raises(RuntimeError) as e:
        llm._settings()
    assert secret not in str(e.value)
