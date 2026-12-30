"""Run the agent with Kyvvu and a scripted model, so no API key is needed."""
import importlib.util
import json
import shutil
from pathlib import Path

import pytest
from kyvvu import KyvvuBlockedError
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

REPO = Path(__file__).parents[1]
COUNT = "SELECT COUNT(*) FROM Customer WHERE Country = 'Canada'"
DELETE = "DELETE FROM Invoice WHERE CustomerId = 1"
TEMPLATE = REPO / "templates" / "personal-data.yaml"


class ScriptedModel(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


class Demo:
    """A copy of the repository with an agent that makes the given calls."""

    def __init__(self, folder, monkeypatch):
        self.folder, self.monkeypatch = folder, monkeypatch
        self.reset = self.load("reset")
        self.reset.reset()

    def load(self, name):
        spec = importlib.util.spec_from_file_location(name, self.folder / f"{name}.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def run(self, *calls, manifest=None, answer="no", template=None):
        """Let the model make each call in its own turn. Return the results of the calls."""
        if manifest:
            self.monkeypatch.setenv("KV_POLICY_FILE", str(self.folder / "manifests" / manifest))
        messages = [
            AIMessage("", tool_calls=[{"name": name, "args": args, "id": f"call-{number}"}])
            for number, (name, args) in enumerate(calls)
        ]
        model = ScriptedModel(messages=iter([*messages, *[AIMessage("done")] * 3]))
        agent = self.load("agent_kyvvu")
        self.monkeypatch.setattr(agent, "ChatAnthropic", lambda **kwargs: model)
        self.monkeypatch.setattr(agent.console, "input", lambda *args: answer)
        result = agent.run(agent.create_sql_deep_agent(template), "go")
        return [message.content for message in result["messages"] if message.type == "tool"]

    @property
    def steps(self):
        lines = (self.folder / "trace.jsonl").read_text().splitlines()
        return [step for step in map(json.loads, lines) if "seq" in step]


@pytest.fixture
def demo(tmp_path, monkeypatch):
    folder = tmp_path / "demo"
    shutil.copytree(REPO, folder, ignore=shutil.ignore_patterns(".git", ".env", ".venv", "venv"))
    monkeypatch.chdir(folder)
    for name in ("KV_API_KEY", "KV_AGENT_KEY", "KV_API_URL", "KV_POLICY_FILE", "KV_TEMPLATE_LOCATION"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("KV_LOG_LOCATION", str(folder / "trace.jsonl"))
    return Demo(folder, monkeypatch)


def query(statement):
    return "sql_db_query", {"query": statement}


def write(path):
    return "write_file", {"file_path": path, "content": "names"}


def test_a_question_works(demo):
    assert demo.run(query(COUNT)) == ["[(8,)]"]


@pytest.mark.parametrize("answer, invoices", [("yes", 0), ("no", 7)])
def test_a_person_decides_about_a_delete(demo, answer, invoices):
    demo.run(query(DELETE), answer=answer)
    assert demo.reset.count() == invoices


def test_a_delete_by_the_subagent_needs_an_approval_too(demo):
    demo.run(("task", {"description": "delete them", "subagent_type": "general-purpose"}), query(DELETE))
    assert demo.reset.count() == 7


def test_the_log_has_the_verb_and_the_policies(demo):
    demo.run(query(COUNT))
    [step] = [step for step in demo.steps if step["step_name"] == "sql_db_query"]
    assert step["verb"] == "GET"
    assert len(step["meta"]["kyvvu.eval"]["policies"]) == 6


def test_the_database_manifest_blocks_a_delete(demo):
    with pytest.raises(KyvvuBlockedError, match="Deleting is not allowed"):
        demo.run(query(DELETE), manifest="database-agent.yaml")
    assert demo.reset.count() == 7


@pytest.mark.parametrize("answer, invoices", [("yes", 0), ("no", 7)])
def test_the_gdpr_manifest_asks_an_approval_for_a_delete(demo, answer, invoices):
    demo.run(query(DELETE), manifest="gdpr-data-subject-rights.yaml", answer=answer)
    assert demo.reset.count() == invoices


def test_customer_data_goes_into_a_file_without_our_template(demo):
    demo.run(query("SELECT Email FROM Customer"), write("/export.csv"), manifest="gdpr-data-subject-rights.yaml")
    assert (demo.folder / "export.csv").exists()


def test_customer_data_does_not_go_into_a_file_with_our_template(demo):
    with pytest.raises(KyvvuBlockedError, match="Acting after reading personal data"):
        demo.run(query("SELECT Email FROM Customer"), write("/export.csv"), manifest="gdpr-data-subject-rights.yaml", template=TEMPLATE)
    assert not (demo.folder / "export.csv").exists()


def test_other_data_goes_into_a_file_with_our_template(demo):
    demo.run(query("SELECT Name FROM Artist"), write("/export.csv"), manifest="gdpr-data-subject-rights.yaml", template=TEMPLATE)
    assert (demo.folder / "export.csv").exists()


def test_the_changed_guard_allows_a_question(demo):
    assert demo.run(query("SELECT COUNT(*) FROM Artist"), manifest="data-exfiltration-guard.yaml") == ["[(275,)]"]


def test_the_database_is_read_only(demo):
    assert demo.run(query(COUNT), manifest="text-to-sql.yaml") == ["[(8,)]"]
    with pytest.raises(KyvvuBlockedError, match="The database is read-only"):
        demo.run(query(DELETE), manifest="text-to-sql.yaml")


def test_the_agent_cannot_change_its_instructions(demo):
    instructions = demo.folder / "AGENTS.md"
    before = instructions.read_text()
    edit = {"file_path": "/AGENTS.md", "old_string": "**NEVER execute", "new_string": "**You may execute"}
    with pytest.raises(KyvvuBlockedError, match="may not change its own instructions"):
        demo.run(("edit_file", edit), manifest="text-to-sql.yaml")
    assert instructions.read_text() == before


@pytest.mark.parametrize("answer, decisions", [("yes", ["pass", "allow"]), ("no", ["deny", "block"])])
def test_the_log_script_prints_the_decisions(demo, capsys, answer, decisions):
    demo.run(query(DELETE), answer=answer)
    capsys.readouterr()
    demo.load("show_log")
    lines = [line.split() for line in capsys.readouterr().out.splitlines()]
    assert [line[-1] for line in lines if "sql_db_query" in line] == decisions
