"""Report-owned facts needed to deliver report notifications."""

from notifications.contracts import NoticeDeliveryFacts
from reports.models import Notice


def load_notice_delivery(notice_id: int) -> NoticeDeliveryFacts | None:
    values = (
        Notice.objects.filter(pk=notice_id)
        .values_list("pk", "case_id", "testimony_public_id", "notifier_contact")
        .first()
    )
    if values is None:
        return None
    return NoticeDeliveryFacts(*values)
