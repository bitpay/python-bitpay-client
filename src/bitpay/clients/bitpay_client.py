import json
import urllib
from datetime import datetime, timezone
from typing import Dict, Any, Optional

import requests
from requests import Response

from bitpay.config import Config
from bitpay.logger.log_sanitizer import sanitize
from bitpay.logger.logger_provider import LoggerProvider
from bitpay.utils.key_utils import sign, get_compressed_public_key_from_pem
from urllib.parse import urlparse


class BitPayClient:
    __headers: Dict[str, str] = {}
    __base_url: str
    __ec_key: Optional[str] = None
    __proxy: Optional[str] = None
    __platform_info: Optional[str] = None

    def __init__(
        self,
        base_url: str,
        ec_key: Optional[str] = None,
        proxy: Optional[str] = None,
        platform_info: Optional[str] = None,
    ):
        self.__base_url = base_url
        self.__ec_key = ec_key
        self.__proxy = proxy
        self.__platform_info = platform_info
        self.init()

    def init(self) -> None:
        self.__headers = {
            "x-accept-version": Config.BITPAY_API_VERSION.value,
            "x-bitpay-plugin-info": Config.BITPAY_PLUGIN_INFO.value,
            "x-bitpay-api-frame": Config.BITPAY_API_FRAME.value,
            "x-bitpay-api-frame-version": Config.BITPAY_API_FRAME_VERSION.value,
            "content-type": "application/json",
            "X-accept-version": "2.0.0",
        }
        if self.__proxy is not None:
            self.__headers["proxy"] = self.__proxy

        if self.__platform_info is not None:
            self.__headers["x-bitpay-platform-info"] = self.__platform_info

    def post(
        self, uri: str, form_data: Any = {}, signature_required: bool = True
    ) -> Response:
        """
        :param uri: Url at which user wants to post the data
        :param form_data: the data to be posted
        :param signature_required: Signature of the full request URL concatenated
        with the request body
        :return: json response
        :raises BitPayGenericException
        :raises BitPayApiException
        """
        full_url = self.__base_url + uri

        LoggerProvider.get_logger().log_request("POST", uri, sanitize(form_data))

        form_data = json.dumps(form_data, default=json_serialize)
        headers = self.__headers
        if signature_required:
            headers = self.__get_signed_headers(full_url + form_data)

        return requests.post(full_url, data=form_data, headers=headers)

    def get(
        self,
        uri: str,
        parameters: Optional[dict] = None,
        signature_required: bool = True,
    ) -> Response:
        """

        :param uri: Url from which user wants to get the data
        :param parameters: These are query parameters
        :param signature_required: Signature of the full request URL concatenated
        :return: json response
        :raises BitPayGenericException
        :raises BitPayApiException
        """
        full_url = self.__base_url + uri
        if parameters is not None:
            full_url = "%s?%s" % (full_url, urllib.parse.urlencode(parameters))

        headers = self.__headers
        if signature_required:
            headers = self.__get_signed_headers(full_url)

        return requests.get(full_url, headers=headers)

    def delete(self, uri: str, parameters: Optional[dict] = None) -> Response:
        """

        :param uri: Url from which user wants to delete the data
        :param parameters: These are query parameters
        :return: json response
        :raises BitPayGenericException
        :raises BitPayApiException
        """
        full_url = self.__base_url + uri

        if parameters is not None:
            full_url = "%s?%s" % (full_url, urllib.parse.urlencode(parameters))

        return requests.delete(full_url, headers=self.__get_signed_headers(full_url))

    def update(self, uri: str, form_data: Any = {}) -> Response:
        """
        :param uri: Url from which user wants to delete the data
        :param form_data: the data to be updated
        :return: json response
        :raises BitPayGenericException
        :raises BitPayApiException
        """

        full_url = self.__base_url + uri
        form_data = json.dumps(form_data, default=json_serialize)

        return requests.put(
            full_url,
            data=form_data,
            headers=self.__get_signed_headers(full_url + form_data),
        )

    def __get_signed_headers(self, message: str) -> Dict[str, str]:
        """
        Returns new headers for each request. The client can be shared between
        threads, so a signature must not be stored on the instance.

        :param message: full request URL concatenated with the request body
        :return: default headers with the signature and identity
        """
        return {
            **self.__headers,
            "x-signature": sign(message, self.__ec_key),
            "x-identity": get_compressed_public_key_from_pem(self.__ec_key),
        }


def json_serialize(obj) -> Any:  # type: ignore
    if isinstance(obj, datetime):
        return obj.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    raise TypeError("Type %s not serializable" % type(obj))
