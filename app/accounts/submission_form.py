"""Validate the browser representation before handing it to domain operations.

This form does not establish publication consent. The view must display and
identify the actual legal texts before it constructs a Submission.
"""

from collections.abc import Iterable
from typing import Literal, cast
from unicodedata import normalize

from django import forms

from core.operations import Submission


def choices(*values: str) -> list[tuple[str, str]]:
    return [(value, value.replace("-", " ").capitalize()) for value in values]


class SubmissionForm(forms.Form):
    body = forms.CharField(max_length=50000, widget=forms.Textarea)
    language = forms.CharField(
        max_length=35, help_text="Language tag, for example en or fr."
    )
    age_band = forms.ChoiceField(
        choices=[("under-16", "Under 16"), ("16-or-over", "16 or over")]
    )
    parent_email = forms.EmailField(required=False)
    identity_mode = forms.ChoiceField(
        choices=choices("anonymous", "pseudonymous", "named")
    )
    display_name = forms.CharField(max_length=100, required=False)
    country = forms.CharField(max_length=2, required=False)
    region = forms.CharField(max_length=100, required=False)
    profession = forms.CharField(max_length=100, required=False)
    activity_domain = forms.ChoiceField(
        required=False,
        choices=[
            ("", ""),
            *choices(
                "education",
                "health-care",
                "science",
                "technology",
                "engineering",
                "construction",
                "agriculture-environment",
                "transport-infrastructure",
                "arts-media",
                "commerce-services",
                "business-finance",
                "law-public-service",
                "community",
                "other",
            ),
        ],
    )
    organization = forms.CharField(max_length=200, required=False)
    organization_type = forms.ChoiceField(
        required=False,
        choices=[
            ("", ""),
            *choices(
                "none",
                "self-employed",
                "company",
                "public-sector",
                "education",
                "non-profit",
                "other",
            ),
        ],
    )
    link = forms.URLField(max_length=2000, required=False, assume_scheme="https")
    authorship_uses = forms.MultipleChoiceField(
        required=False,
        choices=choices(
            "research-ideation",
            "structuring",
            "drafting",
            "translation",
            "editing-proofreading",
            "other",
        ),
        widget=forms.CheckboxSelectMultiple,
    )
    authorship_partial = forms.ChoiceField(
        required=False, choices=[("", ""), ("yes", "Yes"), ("no", "No")]
    )
    authorship_uses_note = forms.CharField(max_length=200, required=False)
    authorship_provider = forms.CharField(max_length=100, required=False)
    authorship_product = forms.CharField(max_length=100, required=False)
    authorship_model = forms.CharField(max_length=100, required=False)
    authorship_model_version = forms.CharField(max_length=100, required=False)
    authorship_mode_or_setting = forms.CharField(max_length=200, required=False)
    authorship_inputs = forms.CharField(
        max_length=1000, required=False, widget=forms.Textarea
    )
    authorship_workflow = forms.CharField(
        max_length=1000, required=False, widget=forms.Textarea
    )
    authorship_changes_after = forms.CharField(
        max_length=1000, required=False, widget=forms.Textarea
    )
    authorship_comment = forms.CharField(
        max_length=1000, required=False, widget=forms.Textarea
    )
    summary = forms.CharField(max_length=200, required=False)
    relationship_to_ai = forms.MultipleChoiceField(
        required=False,
        choices=choices(
            "user",
            "non-user",
            "refuser",
            "builder",
            "researcher",
            "affected-by",
            "unsure",
            "other",
        ),
        widget=forms.CheckboxSelectMultiple,
    )
    ai_use_frequency = forms.ChoiceField(
        required=False,
        choices=[
            ("", ""),
            *choices(
                "never",
                "tried",
                "rarely",
                "sometimes",
                "often",
                "almost-always",
                "unsure",
            ),
        ],
    )
    attitude = forms.ChoiceField(
        required=False,
        choices=[
            ("", ""),
            *choices(
                "enthusiastic",
                "positive",
                "mixed",
                "indifferent",
                "negative",
                "hostile",
                "unsure",
                "other",
            ),
        ],
    )
    tools_used = forms.CharField(
        required=False, help_text="One tool per line.", widget=forms.Textarea
    )
    prediction = forms.CharField(max_length=2000, required=False, widget=forms.Textarea)
    prediction_horizon = forms.IntegerField(min_value=2026, required=False)
    hide_until_approved = forms.BooleanField(required=False)

    def to_submission(
        self,
        *,
        locale: Literal["en", "fr"],
        licence_version: str,
        terms_version: str,
        privacy_version: str,
        parent_token_hash: str | None,
    ) -> Submission:
        """Convert only valid form data; versions identify the texts actually shown."""
        if not self.is_valid():
            raise ValueError("a valid submission form is required")
        data = self.cleaned_data

        def value(name: str) -> str | None:
            raw = cast(str, data[name])
            return (
                normalize("NFC", raw.replace("\r\n", "\n").replace("\r", "\n")) or None
            )

        uses = cast(list[str], data["authorship_uses"])
        partial = cast(str, data["authorship_partial"])
        tool_text = value("tools_used")
        return Submission(
            body=value("body") or "",
            language=value("language") or "",
            age_band=cast(Literal["under-16", "16-or-over"], data["age_band"]),
            locale=locale,
            licence_version=licence_version,
            terms_version=terms_version,
            privacy_version=privacy_version,
            parent_email=value("parent_email"),
            parent_token_hash=parent_token_hash,
            identity_mode=cast(
                Literal["anonymous", "pseudonymous", "named"], data["identity_mode"]
            ),
            display_name=value("display_name"),
            country=value("country"),
            region=value("region"),
            profession=value("profession"),
            activity_domain=value("activity_domain"),
            organization=value("organization"),
            organization_type=value("organization_type"),
            link=value("link"),
            authorship_uses=uses or None,
            authorship_partial={"yes": True, "no": False}.get(partial),
            authorship_uses_note=value("authorship_uses_note"),
            authorship_provider=value("authorship_provider"),
            authorship_product=value("authorship_product"),
            authorship_model=value("authorship_model"),
            authorship_model_version=value("authorship_model_version"),
            authorship_mode_or_setting=value("authorship_mode_or_setting"),
            authorship_inputs=value("authorship_inputs"),
            authorship_workflow=value("authorship_workflow"),
            authorship_changes_after=value("authorship_changes_after"),
            authorship_comment=value("authorship_comment"),
            summary=value("summary"),
            relationship_to_ai=cast(list[str], data["relationship_to_ai"]) or None,
            ai_use_frequency=value("ai_use_frequency"),
            attitude=value("attitude"),
            tools_used=[line.strip() for line in tool_text.splitlines() if line.strip()]
            if tool_text
            else None,
            prediction=value("prediction"),
            prediction_horizon=cast(int | None, data["prediction_horizon"]),
        )


def localize_french(form: SubmissionForm) -> None:
    """Display French labels and choices without changing submitted enum values."""
    labels = {
        "body": "Votre témoignage",
        "language": "Langue du témoignage",
        "age_band": "Votre âge",
        "parent_email": "Adresse e-mail d'un parent ou responsable légal",
        "identity_mode": "Identité publique",
        "display_name": "Nom affiché",
        "country": "Pays (code ISO)",
        "region": "Région",
        "profession": "Profession",
        "activity_domain": "Domaine d'activité",
        "organization": "Organisation",
        "organization_type": "Type d'organisation",
        "link": "Lien",
        "authorship_uses": "Utilisations de l'IA dans l'écriture",
        "authorship_partial": "L'IA a-t-elle été utilisée pour une partie seulement ?",
        "authorship_uses_note": "Précisions sur l'utilisation",
        "authorship_provider": "Fournisseur d'IA",
        "authorship_product": "Produit d'IA",
        "authorship_model": "Modèle",
        "authorship_model_version": "Version du modèle",
        "authorship_mode_or_setting": "Mode ou réglage",
        "authorship_inputs": "Données fournies",
        "authorship_workflow": "Déroulement",
        "authorship_changes_after": "Modifications ultérieures",
        "authorship_comment": "Autres précisions",
        "summary": "Résumé des changements",
        "relationship_to_ai": "Votre rapport à l'IA",
        "ai_use_frequency": "Votre utilisation de l'IA",
        "attitude": "Votre attitude envers l'IA",
        "tools_used": "Outils utilisés",
        "prediction": "Une prédiction à conserver",
        "prediction_horizon": "Année de la prédiction",
        "hide_until_approved": "Masquer jusqu'à l'approbation des modifications",
    }
    translations = {
        "under-16": "Moins de 16 ans",
        "16-or-over": "16 ans ou plus",
        "anonymous": "Anonyme",
        "pseudonymous": "Pseudonyme",
        "named": "Nom",
        "yes": "Oui",
        "no": "Non",
        "education": "Éducation",
        "health-care": "Santé",
        "science": "Science",
        "technology": "Technologie",
        "engineering": "Ingénierie",
        "construction": "Construction",
        "agriculture-environment": "Agriculture et environnement",
        "transport-infrastructure": "Transport et infrastructures",
        "arts-media": "Arts et médias",
        "commerce-services": "Commerce et services",
        "business-finance": "Entreprise et finance",
        "law-public-service": "Droit et service public",
        "community": "Vie associative",
        "other": "Autre",
        "none": "Aucune",
        "self-employed": "Indépendant",
        "company": "Entreprise",
        "public-sector": "Secteur public",
        "non-profit": "Association",
        "research-ideation": "Recherche et idées",
        "structuring": "Structuration",
        "drafting": "Rédaction",
        "translation": "Traduction",
        "editing-proofreading": "Révision et correction",
        "user": "Utilisateur",
        "non-user": "Non-utilisateur",
        "refuser": "Refus d'utilisation",
        "builder": "Concepteur",
        "researcher": "Chercheur",
        "affected-by": "Concerné par ses effets",
        "unsure": "Je ne sais pas",
        "never": "Jamais",
        "tried": "Essayé",
        "rarely": "Rarement",
        "sometimes": "Parfois",
        "often": "Souvent",
        "almost-always": "Presque toujours",
        "enthusiastic": "Enthousiaste",
        "positive": "Positive",
        "mixed": "Partagée",
        "indifferent": "Indifférente",
        "negative": "Négative",
        "hostile": "Hostile",
    }
    for name, label in labels.items():
        form.fields[name].label = label
    for field in form.fields.values():
        if isinstance(field, forms.ChoiceField):
            field.choices = [
                (value, translations.get(str(value), label))
                for value, label in cast(Iterable[tuple[str, str]], field.choices)
            ]
    form.fields["language"].help_text = "Code de langue, par exemple fr ou en."
    form.fields["tools_used"].help_text = "Un outil par ligne."
