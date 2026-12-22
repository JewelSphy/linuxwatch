import pytest
import explain


@pytest.fixture(scope="module")
def chunks():
   return explain.load_chunks()


def runbook_for(chunks, query):
   return {c["source"] for c in explain.find_steps(query, chunks)}


def test_every_runbook_has_three_sections(chunks):
   for name in ("cpu.md", "ram.md", "disk.md", "swap.md", "load.md", "offline.md"):
      assert len([c for c in chunks if c["source"] == name]) == 3


@pytest.mark.parametrize("query, expected", [
   ("CPU cpu nginx", "cpu.md"),
   ("RAM ram postgres", "ram.md"),
   ("Disk disk", "disk.md"),
   ("Swap swap", "swap.md"),
   ("Load (1 min) load_1", "load.md"),
   ("Offline offline", "offline.md"),
])
def test_alert_finds_its_runbook(chunks, query, expected):
   assert runbook_for(chunks, query) == {expected}


def test_unknown_alert_finds_nothing(chunks):
   assert explain.find_steps("zzzz qqqq", chunks) == []


def test_facts_only_use_given_values():
   alert = {"host": "web-01", "metric": "disk", "level": "warning", "value": 92.5,
            "threshold": 90.0, "fired_at": 1_700_000_000, "resolved_at": None}
   facts = explain.build_facts(alert, [70.0, 92.5], [], ["cron"])
   assert "Host: web-01" in facts
   assert "still open" in facts
   assert "highest 92.5" in facts
   assert "Services not running: cron" in facts


def test_prompt_says_when_no_runbook_matches():
   assert "(no matching runbook steps)" in explain.build_prompt("FACTS", [])
