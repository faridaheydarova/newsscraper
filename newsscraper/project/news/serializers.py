from rest_framework import serializers

from .keywords import tokenize
from .models import News

MAX_WORDS = 5


class SearchQuerySerializer(serializers.Serializer):
    q = serializers.CharField(min_length=2, max_length=60)

    def validate_q(self, value):
        words = tokenize(value)
        if not words:
            raise serializers.ValidationError("Ən azı bir söz yazın.")
        if len(words) > MAX_WORDS:
            raise serializers.ValidationError(f"Ən çox {MAX_WORDS} söz yaza bilərsiniz.")
        return " ".join(value.split())


class NewsListSerializer(serializers.ModelSerializer):
    source = serializers.CharField(source="source.name")
    category = serializers.CharField(source="category.name")

    class Meta:
        model = News
        fields = ["id", "title", "description", "url", "source", "category", "published_date"]