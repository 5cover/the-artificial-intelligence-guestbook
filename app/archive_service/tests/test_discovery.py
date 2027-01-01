import pytest
from django.test import Client

from archive_service.rendering import rendered_text
from core.models import Account, Testimony
from core.operations import Submission, approve_candidate, submit_testimony
from guestbook.notification_delivery import dispatch_message
from privacy_service.models import EditionGate

pytestmark = pytest.mark.django_db(transaction=True)


def publish(
    email: str,
    public_id: str,
    body: str,
    *,
    language: str = "en",
    relationship: list[str] | None = None,
    name: str | None = None,
) -> Testimony:
    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email=email)
    testimony = submit_testimony(
        account.pk,
        Submission(
            body=body,
            language=language,
            age_band="16-or-over",
            locale="en",
            identity_mode="pseudonymous" if name else "anonymous",
            display_name=name,
            relationship_to_ai=relationship,
        ),
    )
    revision = testimony.revisions.get()
    approve_candidate(
        testimony.pk,
        revision.pk,
        "moderator",
        lambda _t, _r: public_id,
        lambda _t, _r, latest: latest + 1,
        dispatch=dispatch_message,
    )
    return testimony


def test_rendered_search_text_excludes_markup_and_link_target() -> None:
    assert (
        rendered_text("Hello **world**. [Here](https://example.org/secret)\n\nNext")
        == "Hello world. Here Next"
    )


def test_public_browsing_search_and_combined_filters(client: Client) -> None:
    publish(
        "first@example.org",
        "1",
        "A **running** account.",
        relationship=["user"],
        name="Quinn",
    )
    hidden = publish(
        "second@example.org",
        "2",
        "A running hidden account.",
        language="fr",
        relationship=["builder"],
    )
    hidden.contributor_hiding = "manual"
    hidden.save(update_fields=["contributor_hiding"])
    response = client.get("/en/testimonies")
    assert response.status_code == 200
    assert b"Quinn" in response.content and b"hidden account" not in response.content
    assert "X-Robots-Tag" not in response
    result = client.get(
        "/en/testimonies",
        {"q": "run", "language": "en", "relationship": "user"},
        REMOTE_ADDR="192.0.2.1",
    )
    assert result.status_code == 200 and b"Quinn" in result.content
    assert result["X-Robots-Tag"] == "noindex"
    assert b"builder" not in response.content
    assert b"first@example.org" not in result.content
    assert (
        client.get(
            "/en/testimonies", {"q": "Quinn"}, REMOTE_ADDR="192.0.2.1"
        ).content.count(b"Quinn")
        > 0
    )


def test_link_url_is_not_searchable_and_hidden_content_never_matches(
    client: Client,
) -> None:
    testimony = publish(
        "writer@example.org",
        "3",
        "A [link](https://example.org/secretword) and a story.",
    )
    miss = client.get("/en/testimonies", {"q": "secretword"}, REMOTE_ADDR="192.0.2.2")
    assert b"No testimonies found" in miss.content
    assert (
        b"story"
        in client.get(
            "/en/testimonies", {"q": "story"}, REMOTE_ADDR="192.0.2.2"
        ).content
    )
    testimony.contributor_hiding = "manual"
    testimony.save(update_fields=["contributor_hiding"])
    assert (
        b"No testimonies found"
        in client.get(
            "/en/testimonies", {"q": "story"}, REMOTE_ADDR="192.0.2.2"
        ).content
    )


def test_localized_home_and_invalid_search(client: Client) -> None:
    assert client.get("/", HTTP_ACCEPT_LANGUAGE="fr")["Location"] == "/fr/"
    assert "livre d'or" in client.get("/fr/").content.decode()
    assert client.get("/en/testimonies", {"page": "-1"}).status_code == 400
    assert client.get("/en/testimonies", {"period": "not-a-year"}).status_code == 400


def test_localized_home_and_neutral_redirect_keep_urls_stable() -> None:
    from django.test import Client

    client = Client()
    neutral = client.get("/", HTTP_ACCEPT_LANGUAGE="fr")
    assert neutral.status_code == 302 and neutral["Location"] == "/fr/"
    assert client.get("/fr/").status_code == 200
    assert client.get("/en/").status_code == 200
    assert client.get("/zz/").status_code == 404
