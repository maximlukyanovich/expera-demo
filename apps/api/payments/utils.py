# Каноничная реализация — gifts_api/net.py. Реэкспорт для обратной совместимости
# существующих импортов `from payments.utils import get_client_ip`.
from gifts_api.net import get_client_ip  # noqa: F401
