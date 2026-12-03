"""Three tests that show what dependency_overrides can really do."""


def test_welcome_mail_goes_to_fake_sender(client, fake_sender):
    """Override 1: external service replaced by a fake."""
    r = client.post("/users", params={"email": "ada@example.com"})

    assert r.status_code == 201
    assert r.json()["welcome_mail_sent"] is True
    assert len(fake_sender.sent) == 1
    to, subject, body = fake_sender.sent[0]
    assert to == "ada@example.com"
    assert "Welcome" in subject
    # The test settings have smtp_host=test.local, visible in the body
    assert "test.local" in body


def test_feature_flag_off_no_mail_sent(client, fake_sender, test_settings):
    """Override 2: settings mutated inside the test, no new client needed."""
    test_settings.feature_welcome_mail = False

    r = client.post("/users", params={"email": "bob@example.com"})

    assert r.status_code == 201
    assert r.json()["welcome_mail_sent"] is False
    assert fake_sender.sent == []


def test_settings_singleton_is_overridden(client, fake_sender):
    """Override 3: get_settings itself is overridden, lru_cache bypassed."""
    r = client.post("/users", params={"email": "x@y"})

    assert r.status_code == 201
    assert r.json()["welcome_mail_sent"] is True
    # If the real get_settings() ran, smtp_host=smtp.example.com would be
    # in the mail body. We see test.local → the override took effect,
    # even though get_settings is decorated with @lru_cache.
    _, _, body = fake_sender.sent[0]
    assert "test.local" in body
