from django.shortcuts import render

from django.core.cache import cache
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from .keywords import tokenize
from .search import search_news
from .serializers import NewsListSerializer, SearchQuerySerializer

MAX_RESULTS = 50
CACHE_SECONDS = 5 * 60


class SearchThrottle(AnonRateThrottle):
    rate = "30/min"


class SearchView(APIView):
    throttle_classes = [SearchThrottle]

    def get(self, request):
        params = SearchQuerySerializer(data=request.query_params)
        params.is_valid(raise_exception=True)
        query = params.validated_data["q"]

        cache_key = "search:" + "_".join(tokenize(query))
        data = cache.get(cache_key)
        if data is None:
            word, news = search_news(query)
            news.sort(key=lambda n: n.published_date, reverse=True)
            data = {
                "searched_word": word,
                "count": len(news),
                "results": NewsListSerializer(news[:MAX_RESULTS], many=True).data,
            }
            cache.set(cache_key, data, CACHE_SECONDS)
        return Response(data)