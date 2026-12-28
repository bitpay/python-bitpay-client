import json
import os

import pytest

from requests import Response, PreparedRequest

from bitpay.clients.response_parser import ResponseParser
from bitpay.exceptions.bitpay_api_exception import BitPayApiException


@pytest.mark.unit
def test_handle_multiple_errors(mocker):
    with pytest.raises(BitPayApiException) as exc_info:
        with open(
                os.path.abspath(os.path.dirname(__file__))
                + "/response_with_errors.json",
                "r",
        ) as file:
            response_json = json.load(file)
        request = mocker.Mock(spec=PreparedRequest)
        request.method = "POST"
        request.url = "https://some-url.com"
        response = mocker.Mock(spec=Response)
        response.request = request
        response.json.return_value = response_json
        ResponseParser.response_to_json_string(response)

    assert str(exc_info.value) == "Missing required parameter price. Missing required parameter currency."


@pytest.mark.unit
def test_logger_should_not_receive_tokens(mocker):
    from bitpay.logger.bitpay_logger import BitPayLogger
    from bitpay.logger.logger_provider import LoggerProvider

    logger = mocker.Mock(spec=BitPayLogger)
    LoggerProvider.set_logger(logger)
    try:
        request = mocker.Mock(spec=PreparedRequest)
        request.method = "GET"
        request.url = "https://test.bitpay.com/invoices/abc?token=merchant-token"
        response = mocker.Mock(spec=Response)
        response.request = request
        response.status_code = 200
        response.json.return_value = {"data": {"id": "abc", "token": "invoice-token"}}

        result = ResponseParser.response_to_json_string(response)
    finally:
        LoggerProvider.set_logger(BitPayLogger())

    assert result == {"id": "abc", "token": "invoice-token"}
    logger.log_response.assert_called_once_with(
        "GET",
        "https://test.bitpay.com/invoices/abc?token=***",
        {"data": {"id": "abc", "token": "***"}},
    )


@pytest.mark.unit
def test_should_raise_when_http_status_is_an_error_even_with_data(mocker):
    request = mocker.Mock(spec=PreparedRequest)
    request.method = "GET"
    request.url = "https://test.bitpay.com/invoices/abc"
    response = mocker.Mock(spec=Response)
    response.request = request
    response.status_code = 500
    response.json.return_value = {"data": {"id": "abc"}}

    with pytest.raises(BitPayApiException) as exc_info:
        ResponseParser.response_to_json_string(response)

    assert str(exc_info.value) == "HTTP request failed with status 500"
