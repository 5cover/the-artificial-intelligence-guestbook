"""Account-owned recipient lookup for notification delivery."""

from core.models import Account


def load_account_email(account_id: int) -> str | None:
    return Account.objects.filter(pk=account_id).values_list("email", flat=True).first()
