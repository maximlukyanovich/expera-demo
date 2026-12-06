from rest_framework.permissions import BasePermission

from certificates.models import PartnerAccessToken


class PartnerActivationTokenPermission(BasePermission):
    message = "Токен недействителен."

    def has_permission(self, request, view):
        activation = getattr(view, "activation", None)
        if activation is None:
            return False

        raw_token = (request.query_params.get("token") or "").strip()
        if not raw_token:
            return False

        resolved_token = PartnerAccessToken.resolve_token(activation, raw_token)
        if resolved_token is None:
            return False

        view.partner_token = resolved_token
        return True
