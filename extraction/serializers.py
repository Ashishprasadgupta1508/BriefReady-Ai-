from rest_framework import serializers


class ExtractRequestSerializer(serializers.Serializer):
    request_text = serializers.CharField(allow_blank=True, max_length=20000)
    project_type = serializers.CharField(required=False, allow_blank=True, default="")
    checklist = serializers.ListField(
        child=serializers.CharField(max_length=100),
        min_length=1,
        max_length=50,
    )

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