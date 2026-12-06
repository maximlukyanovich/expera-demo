from django.urls import re_path

from demo.views import DemoLinkListAPIView, DemoPartnerLinkAPIView

urlpatterns = [
    re_path(r"^links/?$", DemoLinkListAPIView.as_view(), name="demo-links"),
    re_path(
        r"^certificates/(?P<public_id>[0-9a-fA-F-]{36})/partner-link/?$",
        DemoPartnerLinkAPIView.as_view(),
        name="demo-partner-link",
    ),
]
