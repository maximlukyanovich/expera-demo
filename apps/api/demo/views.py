from django.conf import settings
from django.http import Http404
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from certificates.models import Certificate, PartnerAccessToken
from demo.models import DemoLink
from demo.serializers import DemoLinkSerializer, DemoPartnerLinkSerializer


def _require_demo_mode() -> None:
    # Вне демо-стенда эндпоинтов как будто нет: 404 не даёт даже узнать,
    # что такой режим существует.
    if not getattr(settings, "DEMO_MODE", False):
        raise Http404


@extend_schema(
    tags=["Demo"],
    summary="Ссылки демо-меню (только при DEMO_MODE)",
    responses={
        200: DemoLinkSerializer(many=True),
        404: OpenApiResponse(description="Демо-режим выключен"),
    },
)
class DemoLinkListAPIView(generics.ListAPIView):
    serializer_class = DemoLinkSerializer
    pagination_class = None
    permission_classes = [AllowAny]

    def get_queryset(self):
        _require_demo_mode()
        return DemoLink.objects.all()


@extend_schema(
    tags=["Demo"],
    summary="Ссылка в кабинет партнёра для сертификата (только при DEMO_MODE)",
    description=(
        "В обычной работе партнёр получает ссылку с токеном по email. На демо письма "
        "не отправляются, поэтому посетитель, активировавший сертификат, открывает "
        "кабинет партнёра через этот эндпоинт: выпускается новый токен для последней "
        "активации сертификата."
    ),
    request=None,
    responses={
        200: DemoPartnerLinkSerializer,
        404: OpenApiResponse(description="Демо-режим выключен или сертификат не найден"),
        409: OpenApiResponse(description="Сертификат ещё не активирован"),
    },
)
class DemoPartnerLinkAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, public_id: str):
        _require_demo_mode()
        certificate = Certificate.objects.filter(public_id=public_id).first()
        if certificate is None:
            raise Http404
        activation = certificate.activations.order_by("-activated_at").first()
        if activation is None:
            return Response({"error": {"code": "not_activated"}}, status=status.HTTP_409_CONFLICT)
        _, raw_token = PartnerAccessToken.issue_for_activation(activation)
        path = f"/partner/activation/{activation.id}?token={raw_token}"
        return Response(DemoPartnerLinkSerializer({"path": path}).data)
