from rest_framework import serializers

from demo.models import DemoLink


class DemoLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = DemoLink
        fields = ["key", "group", "path", "meta"]


class DemoPartnerLinkSerializer(serializers.Serializer):
    path = serializers.CharField(help_text="Путь кабинета партнёра без локали, с токеном доступа")
