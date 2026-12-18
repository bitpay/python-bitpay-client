import pytest

from bitpay.logger.log_sanitizer import sanitize, sanitize_url


@pytest.mark.unit
def test_sanitize_should_redact_tokens_in_nested_data():
    data = {
        "token": "merchant-token",
        "guid": "abc",
        "invoice": {"id": "inv1", "resourceToken": "res-token", "price": 10},
        "items": [{"payoutToken": "pt"}, {"name": "x"}],
        "pairingCode": "1234567",
    }

    result = sanitize(data)

    assert result == {
        "token": "***",
        "guid": "abc",
        "invoice": {"id": "inv1", "resourceToken": "***", "price": 10},
        "items": [{"payoutToken": "***"}, {"name": "x"}],
        "pairingCode": "***",
    }


@pytest.mark.unit
def test_sanitize_should_not_change_the_original_data():
    data = {"token": "merchant-token", "list": [{"token": "t2"}]}

    sanitize(data)

    assert data == {"token": "merchant-token", "list": [{"token": "t2"}]}


@pytest.mark.unit
def test_sanitize_url_should_redact_token_query_parameter():
    url = "https://test.bitpay.com/invoices/abc?token=merchant-token&status=paid"

    assert (
        sanitize_url(url)
        == "https://test.bitpay.com/invoices/abc?token=***&status=paid"
    )


@pytest.mark.unit
def test_sanitize_url_should_keep_url_without_query():
    url = "https://test.bitpay.com/invoices"

    assert sanitize_url(url) == url
