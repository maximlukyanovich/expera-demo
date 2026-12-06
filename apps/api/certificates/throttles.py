from rest_framework.throttling import SimpleRateThrottle

from gifts_api.net import get_client_ip


class PartnerLookupRateThrottle(SimpleRateThrottle):
    scope = "partner_lookup"

    def get_cache_key(self, request, view):
        ident = get_client_ip(request)
        if not ident:
            return None
        return self.cache_format % {
            "scope": self.scope,
            "ident": ident,
        }


class PartnerActionRateThrottle(SimpleRateThrottle):
    scope = "partner_action"

    def get_cache_key(self, request, view):
        ident = get_client_ip(request)
        if not ident:
            return None
        activation_id = view.kwargs.get("activation_id", "unknown")
        return self.cache_format % {
            "scope": self.scope,
            "ident": f"{ident}:{activation_id}",
        }


class LegacyRedeemRateThrottle(SimpleRateThrottle):
    """Троттл per-IP для legacy redeem по 6-значному коду (анти-brute-force).

    Rate — DEFAULT_THROTTLE_RATES["legacy_redeem"] (env LEGACY_REDEEM_RATE).
    """

    scope = "legacy_redeem"

    def get_cache_key(self, request, view):
        ident = get_client_ip(request)
        if not ident:
            return None
        return self.cache_format % {
            "scope": self.scope,
            "ident": ident,
        }
