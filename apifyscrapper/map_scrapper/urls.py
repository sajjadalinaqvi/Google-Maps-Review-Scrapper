from django.urls import path
from .views import ScrapeAndAnalyzeView

urlpatterns = [
    # GET -> health check / instructions
    # POST -> scrape and analyze reviews
    path("api/scrape-reviews/", ScrapeAndAnalyzeView.as_view(), name="scrape-reviews"),

]
