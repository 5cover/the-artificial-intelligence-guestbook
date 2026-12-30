from django import forms


class ReportForm(forms.Form):
    reason = forms.ChoiceField(
        label="Reason / Motif",
        choices=[
            ("csam", "Child sexual abuse material / Contenu pédosexuel"),
            ("threat", "Threat to life or safety / Menace pour la vie ou la sécurité"),
            ("doxxing", "Exposed identifying details / Données identifiantes exposées"),
            ("about-me", "My private life / Ma vie privée"),
            ("impersonation", "Impersonation / Usurpation d'identité"),
            ("secrets", "Password or other secret / Mot de passe ou autre secret"),
            (
                "defamation",
                "False damaging accusation / Accusation préjudiciable fausse",
            ),
            ("other-illegal", "Other illegal content / Autre contenu illégal"),
            ("harassment", "Harassment / Harcèlement"),
            ("spam", "Spam or advertising / Pourriel ou publicité"),
            ("other", "Other / Autre"),
        ],
    )
    grounds = forms.CharField(
        label="Grounds and passage / Motif et passage",
        max_length=5000,
        widget=forms.Textarea,
    )
    email = forms.EmailField(label="Email / Adresse électronique", required=False)
    good_faith = forms.BooleanField(
        label="I believe this report is accurate / Je considère ce signalement exact",
        required=True,
    )

    def clean(self) -> dict[str, object]:
        cleaned: dict[str, object] = super().clean() or {}
        if cleaned.get("reason") != "csam" and not cleaned.get("email"):
            self.add_error(
                "email", "Email is required except for anonymous CSAM reports."
            )
        return cleaned
