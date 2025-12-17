from rest_framework import serializers

class ScrapeRequestSerializer(serializers.Serializer):
    # Accept either a single Google Maps place URL or a list of URLs
    place_urls = serializers.ListField(
        child=serializers.URLField(),
        allow_empty=False
    )
    # optional: limit number of reviews to fetch per place
    max_reviews = serializers.IntegerField(default=100, min_value=1, required=False)
