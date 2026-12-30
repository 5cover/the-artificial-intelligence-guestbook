"""Boundary conversion must preserve the evidence versions supplied by the view."""

from accounts.submission_form import SubmissionForm


def test_form_converts_optional_and_multivalue_fields() -> None:
    form = SubmissionForm(
        {
            "body": "This is my testimony.\r\nIt has two lines.",
            "language": "en",
            "age_band": "16-or-over",
            "identity_mode": "anonymous",
            "authorship_uses": ["translation", "editing-proofreading"],
            "authorship_partial": "yes",
            "relationship_to_ai": ["user", "builder"],
            "tools_used": "Tool A\r\nTool B",
        }
    )
    assert form.is_valid(), form.errors
    submission = form.to_submission(
        locale="en",
        licence_version="draft-1",
        terms_version="draft-2",
        privacy_version="draft-3",
        parent_token_hash=None,
    )
    assert submission.body == "This is my testimony.\nIt has two lines."
    assert submission.authorship_uses == ["translation", "editing-proofreading"]
    assert submission.authorship_partial is True
    assert submission.tools_used == ["Tool A", "Tool B"]
    assert submission.display_name is None
    assert submission.licence_version == "draft-1"
    assert submission.terms_version == "draft-2"
    assert submission.privacy_version == "draft-3"


def test_invalid_choice_does_not_convert() -> None:
    form = SubmissionForm(
        {
            "body": "Text",
            "language": "en",
            "age_band": "unknown",
            "identity_mode": "anonymous",
        }
    )
    assert not form.is_valid()
    assert "age_band" in form.errors


def test_french_labels_keep_enum_values() -> None:
    from accounts.submission_form import localize_french

    form = SubmissionForm(
        {
            "body": "Texte",
            "language": "fr",
            "age_band": "under-16",
            "identity_mode": "anonymous",
        }
    )
    localize_french(form)
    assert form.is_valid(), form.errors
    assert form.cleaned_data["age_band"] == "under-16"
    assert "Moins de 16 ans" in str(form["age_band"])
    assert "Votre témoignage" in str(form["body"].label)
