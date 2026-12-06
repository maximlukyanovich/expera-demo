import pytest
from django.core.cache import cache


@pytest.fixture(autouse=True)
def _clear_cache():
    """Сбрасываем кэш до/после каждого теста, чтобы состояние DRF-троттлов
    (payment_start и др.) не протекало между тестами."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture(autouse=True)
def _default_voucher_mode_off(settings):
    """Детерминизм: по умолчанию тесты работают в старой модели (флаг OFF), чтобы
    локальный CERTIFICATE_VOUCHER_MODE=1 в .env не ломал общий сьют. Тесты voucher-mode
    включают флаг явно в теле (settings.CERTIFICATE_VOUCHER_MODE = True)."""
    settings.CERTIFICATE_VOUCHER_MODE = False
