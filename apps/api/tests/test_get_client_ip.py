"""Тесты каноничного get_client_ip (gifts_api/net.py) — CF-aware, без доверия XFF."""

from gifts_api.net import get_client_ip


class _Req:
    def __init__(self, **meta):
        self.META = meta


def test_cf_connecting_ip_used_when_trusted(settings):
    settings.TRUST_PROXY_HEADERS = True
    req = _Req(
        HTTP_CF_CONNECTING_IP="1.2.3.4",
        HTTP_X_FORWARDED_FOR="9.9.9.9",
        REMOTE_ADDR="10.0.0.1",
    )
    assert get_client_ip(req) == "1.2.3.4"


def test_spoofed_xff_ignored_when_trusted(settings):
    settings.TRUST_PROXY_HEADERS = True
    # Нет CF-заголовка, но есть поддельный XFF → берём REMOTE_ADDR, XFF игнорируем.
    req = _Req(HTTP_X_FORWARDED_FOR="9.9.9.9", REMOTE_ADDR="10.0.0.1")
    assert get_client_ip(req) == "10.0.0.1"


def test_remote_addr_when_not_trusted(settings):
    settings.TRUST_PROXY_HEADERS = False
    # Даже CF-заголовку не доверяем без флага (dev/локально) — только REMOTE_ADDR.
    req = _Req(
        HTTP_CF_CONNECTING_IP="1.2.3.4",
        HTTP_X_FORWARDED_FOR="9.9.9.9",
        REMOTE_ADDR="10.0.0.1",
    )
    assert get_client_ip(req) == "10.0.0.1"


def test_empty_when_no_ip(settings):
    settings.TRUST_PROXY_HEADERS = True
    assert get_client_ip(_Req()) == ""
