import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

from bitpay.clients.bitpay_client import BitPayClient
from bitpay.utils.key_utils import generate_pem

BASE_URL = "https://test.bitpay.com/"


@pytest.fixture
def pem():
    return generate_pem()


@pytest.fixture
def sent(mocker):
    """Collects (url, body, headers) of every request instead of sending it."""
    requests = []
    lock = threading.Lock()

    def record(url, data="", headers=None):
        with lock:
            requests.append((url, data, dict(headers)))

    for method in ("get", "post", "put", "delete"):
        mocker.patch("bitpay.clients.bitpay_client.requests." + method, record)
    return requests


def has_valid_signature(pem, url, body, headers):
    key = serialization.load_pem_private_key(pem.encode(), password=None)
    try:
        key.public_key().verify(
            bytes.fromhex(headers["x-signature"]),
            (url + body).encode(),
            ec.ECDSA(hashes.SHA256()),
        )
        return True
    except InvalidSignature:
        return False


def test_every_method_sends_a_valid_signature(pem, sent):
    client = BitPayClient(BASE_URL, pem)

    client.get("invoices", {"token": "a"})
    client.post("invoices", {"token": "a"})
    client.update("invoices/1", {"token": "a"})
    client.delete("invoices/1", {"token": "a"})

    assert len(sent) == 4
    assert all(has_valid_signature(pem, *request) for request in sent)


def test_unsigned_request_after_signed_request_has_no_signature(pem, sent):
    client = BitPayClient(BASE_URL, pem)

    client.get("invoices", {"token": "a"})
    client.get("rates", None, False)

    assert "x-signature" in sent[0][2]
    assert "x-signature" not in sent[1][2]
    assert "x-identity" not in sent[1][2]


def test_signatures_are_valid_when_threads_share_a_client(pem, sent, mocker):
    client = BitPayClient(BASE_URL, pem)
    both_signed = threading.Barrier(2, timeout=10)

    def wait_for_other_thread(_):
        both_signed.wait()
        return "identity"

    # Both requests are signed before either of them is sent.
    mocker.patch(
        "bitpay.clients.bitpay_client.get_compressed_public_key_from_pem",
        wait_for_other_thread,
    )
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda i: client.post("invoices", {"orderId": i}), range(2)))

    assert len(sent) == 2
    assert all(has_valid_signature(pem, *request) for request in sent)
