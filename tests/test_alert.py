from pltu import alert


class FakeResponse:
    def raise_for_status(self):
        pass


def test_webhook_receives_message(monkeypatch):
    sent = []
    monkeypatch.setenv("WEBHOOK_URL", "https://contoh.invalid/hook")
    monkeypatch.setattr(alert.requests, "post",
                        lambda url, json, timeout: sent.append(json) or FakeResponse())
    alert.notify("uji alert")
    assert sent == [{"content": "uji alert", "text": "uji alert"}]


def test_without_webhook_only_logs(monkeypatch, caplog):
    monkeypatch.delenv("WEBHOOK_URL", raising=False)
    alert.notify("hanya log")
    assert "hanya log" in caplog.text
