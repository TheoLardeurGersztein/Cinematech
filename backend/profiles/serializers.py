from rest_framework import serializers

from .models import Profile


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = ["id", "name", "avatar"]
        extra_kwargs = {"name": {"max_length": 50}}

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("This field may not be blank.")
        others = Profile.objects.filter(user=self.context["request"].user, name__iexact=value)
        if self.instance is not None:
            others = others.exclude(pk=self.instance.pk)
        if others.exists():
            raise serializers.ValidationError("You already have a profile with this name.")
        return value


class ProgressInputSerializer(serializers.Serializer):
    position = serializers.FloatField(required=False, min_value=0)
    completed = serializers.BooleanField(required=False)

    def validate(self, attrs):
        if "position" not in attrs and "completed" not in attrs:
            raise serializers.ValidationError("Provide position and/or completed.")
        return attrs
