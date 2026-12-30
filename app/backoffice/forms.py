from django import forms


class CandidateDecisionForm(forms.Form):
    action = forms.ChoiceField(
        choices=[("return", "Return for correction"), ("refuse", "Schedule refusal")]
    )
    reason = forms.CharField(max_length=1000, widget=forms.Textarea)
    note = forms.CharField(max_length=5000, required=False, widget=forms.Textarea)


class ScheduledDecisionForm(forms.Form):
    action = forms.ChoiceField(
        choices=[
            ("appeal", "Register review request"),
            ("cancel", "Cancel scheduled decision"),
        ]
    )
    reason = forms.CharField(max_length=200)
    received_at = forms.DateTimeField(required=False)

    def clean(self) -> dict[str, object]:
        cleaned: dict[str, object] = super().clean() or {}
        if cleaned.get("action") == "appeal" and cleaned.get("received_at") is None:
            self.add_error(
                "received_at", "Enter the actual receipt time for the request."
            )
        return cleaned
