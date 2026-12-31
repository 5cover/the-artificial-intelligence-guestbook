import pytest

from backoffice.cases import review_request_pending


@pytest.mark.django_db(transaction=True)
def test_case_capability_requires_caller_transaction() -> None:
    with pytest.raises(RuntimeError, match="caller's transaction"):
        review_request_pending(1)
