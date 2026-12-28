from django.conf import settings
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .serializers import ExtractRequestSerializer
from .services import extract


@api_view(["GET"])
def health(request):
    return Response(
        {
            "status": "ok",
            "model": settings.MODEL_ID.rsplit("/", 1)[-1],
            "model_enabled": settings.MODEL_ENABLED,
        }
    )


@api_view(["POST"])
def extract_view(request):
    serializer = ExtractRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    return Response(
        extract(data["request_text"], data["project_type"], data["checklist"])
    )