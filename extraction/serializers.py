from rest_framework import serializers


class ExtractRequestSerializer(serializers.Serializer):
    # Accept both our original field names and Bappy's Spring Boot contract.
    request_text = serializers.CharField(
        required=False, allow_blank=True, max_length=20000
    )
    rawText = serializers.CharField(
        required=False, allow_blank=True, max_length=20000
    )
    project_type = serializers.CharField(required=False, allow_blank=True, default="")
    projectType = serializers.CharField(required=False, allow_blank=True, default="")
    checklist = serializers.ListField(
        child=serializers.CharField(max_length=200),
        min_length=1,
        max_length=50,
    )

    def validate(self, attrs):
        if "request_text" not in attrs and "rawText" not in attrs:
            raise serializers.ValidationError(
                "Either request_text or rawText is required."
            )
        attrs["request_text"] = attrs.get("request_text", attrs.get("rawText", ""))
        attrs["project_type"] = attrs.get("project_type") or attrs.get("projectType", "")
        return attrs

    def validate_checklist(self, value):
        # De-duplicate while keeping the order Step 2 sent.
        seen = []
        for item in value:
            item = item.strip()
            if item and item not in seen:
                seen.append(item)
        if not seen:
            raise serializers.ValidationError("checklist must not be empty.")
        return seen