import pytest
import alerts


@pytest.fixture(autouse=True)
def fresh_state(monkeypatch):
   """Clear the alert engine's memory and make 2 high readings enough to alert."""
   alerts.over_count.clear()
   alerts.last_sent.clear()
   alerts.active.clear()
   monkeypatch.setattr(alerts, "ALERT_DURATION", 120)
   monkeypatch.setattr(alerts, "INTERVAL", 60)
   monkeypatch.setattr(alerts, "ALERT_COOLDOWN", 1800)


def test_one_high_reading_is_not_enough():
   assert alerts.stayed_high("cpu", 95, 80) is False


def test_stays_high_long_enough():
   alerts.stayed_high("cpu", 95, 80)
   assert alerts.stayed_high("cpu", 96, 80) is True


def test_dip_resets_the_count():
   alerts.stayed_high("cpu", 95, 80)
   alerts.stayed_high("cpu", 10, 80)
   assert alerts.stayed_high("cpu", 95, 80) is False


def test_cooldown_blocks_second_alert():
   assert alerts.cooled_down("cpu") is True
   assert alerts.cooled_down("cpu") is False


def test_cooldown_is_per_metric():
   assert alerts.cooled_down("cpu") is True
   assert alerts.cooled_down("ram") is True


def run_check(monkeypatch, value):
   """Call check_metric with the database and Discord replaced by fakes."""
   sent = []
   monkeypatch.setattr(alerts, "save_alert_fired", lambda *args: 1)
   monkeypatch.setattr(alerts, "save_alert_resolved", lambda *args: None)
   monkeypatch.setattr(alerts, "send_discord", sent.append)
   alerts.check_metric("cpu", value, 80, "warning", "CPU")
   return sent


def test_alert_fires_after_two_high_readings(monkeypatch):
   run_check(monkeypatch, 90)
   sent = run_check(monkeypatch, 90)
   assert sent == ["WARNING: CPU is 90% (limit 80%)"]
   assert "cpu" in alerts.active


def test_recovery_message_after_alert(monkeypatch):
   run_check(monkeypatch, 90)
   run_check(monkeypatch, 90)
   sent = run_check(monkeypatch, 20)
   assert sent == ["RESOLVED: CPU back to 20% (limit 80%)"]
   assert "cpu" not in alerts.active
