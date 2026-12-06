from django.urls import path

from .views import (
    PartnerAgreementDetailAPIView,
    PartnerAgreementPreviewAPIView,
    PartnerAgreementSignAPIView,
    PartnerAgreementDownloadAPIView,
)

urlpatterns = [
    path(
        "sign/<str:token>/",
        PartnerAgreementDetailAPIView.as_view(),
        name="agreement-detail",
    ),
    path(
        "sign/<str:token>/preview/",
        PartnerAgreementPreviewAPIView.as_view(),
        name="agreement-preview",
    ),
    path(
        "sign/<str:token>/sign/",
        PartnerAgreementSignAPIView.as_view(),
        name="agreement-sign",
    ),
    path(
        "sign/<str:token>/download/",
        PartnerAgreementDownloadAPIView.as_view(),
        name="agreement-download",
    ),
]
