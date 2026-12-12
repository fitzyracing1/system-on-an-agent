import json
from pathlib import Path

from soa.addons.loader import AddonLoader
from soa.system import System

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "audit_log"


def _events(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_audit_log_records_run(tmp_path, monkeypatch):
    log = tmp_path / "audit.jsonl"
    monkeypatch.setenv("SOA_AUDIT_LOG", str(log))
    loader = AddonLoader()
    loader.load_from_path(EXAMPLE)
    System(addons=loader, file_root=tmp_path).run("echo hi then remember hi was said")
    events = _events(log)
    kinds = [e["event"] for e in events]
    assert kinds[0] == "plan" and kinds[-1] == "done"
    assert kinds.count("step") == 2 and kinds.count("result") == 2
    assert [e["seq"] for e in events] == list(range(1, len(events) + 1))
    assert events[-1]["ok"] is True


def test_audit_log_records_failure(tmp_path, monkeypatch):
    log = tmp_path / "audit.jsonl"
    monkeypatch.setenv("SOA_AUDIT_LOG", str(log))
    loader = AddonLoader()
    loader.load_from_path(EXAMPLE)
    report = System(addons=loader, file_root=tmp_path).run("read ../escape.txt")
    events = _events(log)
    assert report.ok is False
    assert events[-1]["event"] == "done" and events[-1]["ok"] is False
    assert any(e["event"] == "result" and e["ok"] is False for e in events)
