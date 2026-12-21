import pytest

from bitpay.client import Client
from bitpay.exceptions.bitpay_exception import BitPayException
from bitpay.models.facade import Facade
from bitpay.utils.token_container import TokenContainer


@pytest.mark.unit
def test_containers_do_not_share_tokens():
    first = TokenContainer()
    second = TokenContainer()
    first.add_merchant("merchant-token-1")

    with pytest.raises(BitPayException):
        second.get_access_token(Facade.MERCHANT)

    second.add_merchant("merchant-token-2")
    assert first.get_access_token(Facade.MERCHANT) == "merchant-token-1"
    assert second.get_access_token(Facade.MERCHANT) == "merchant-token-2"


@pytest.mark.unit
def test_new_container_does_not_change_pos_token():
    pos = TokenContainer()
    pos.add_pos("pos-token")

    other = TokenContainer()
    other.add_pos(None)

    assert pos.get_access_token(Facade.POS) == "pos-token"


@pytest.mark.unit
def test_pos_clients_keep_their_own_token():
    first = Client.create_pos_client("pos-token-1")
    second = Client.create_pos_client("pos-token-2")

    assert first.get_access_token(Facade.POS) == "pos-token-1"
    assert second.get_access_token(Facade.POS) == "pos-token-2"
