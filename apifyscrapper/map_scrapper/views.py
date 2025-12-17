from rest_framework.views import APIView
import os
import time
import requests
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .serializers import ScrapeRequestSerializer
import dotenv

# Config: set in settings or env
if not (APIFY_TOKEN := getattr(settings, "APIFY_TOKEN", None)):
    dotenv.load_dotenv()
APIFY_TOKEN = dotenv.get_key(dotenv.find_dotenv(), "APIFY_TOKEN")
if not APIFY_TOKEN:
    raise ValueError("APIFY_TOKEN not set in settings or .env")

# Choose actor id from Apify store; use the correct Google Maps scraper
APIFY_ACTOR = getattr(settings, "APIFY_ACTOR", "compass/crawler-google-places")



# Utility: run actor
def start_apify_actor_run(actor, run_input, token):
    """
    Start an actor run (returns run object).
    For large runs you may prefer async and webhooks; this uses the sync flow for short runs.
    """
    url = f"https://api.apify.com/v2/acts/{actor}/runs?token={token}"
    headers = {"Content-Type": "application/json"}
    r = requests.post(url, json=run_input, headers=headers, timeout=60)
    r.raise_for_status()
    return r.json().get("data") or r.json()

def get_run(run_id, token, wait_for_finish=1, timeout_secs=300):
    """
    Get run info and optionally wait for finish using polling.
    """
    start_time = time.time()
    
    while True:
        url = f"https://api.apify.com/v2/actor-runs/{run_id}?token={token}"
        r = requests.get(url, timeout=60)
        r.raise_for_status()
        run_data = r.json().get("data") or r.json()
        
        status = run_data.get("status")
        if status in ["SUCCEEDED", "FAILED", "ABORTED", "TIMED-OUT"]:
            return run_data
            
        if time.time() - start_time > timeout_secs:
            return {**run_data, "status": "TIMEOUT"}
            
        if wait_for_finish:
            time.sleep(5)  # Wait 5 seconds before polling again
        else:
            return run_data

def get_dataset_items(dataset_id, token, limit=1000):
    url = f"https://api.apify.com/v2/datasets/{dataset_id}/items?format=json&limit={limit}&token={token}"
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    return r.json()





import os
import requests
from django.conf import settings

OPENAI_API_KEY = getattr(settings, "OPENAI_API_KEY", os.environ.get("OPENAI_API_KEY"))
OPENAI_MODEL = getattr(settings, "OPENAI_MODEL", os.environ.get("OPENAI_MODEL", "gpt-4o-mini"))

def analyze_sentiment(review_text):
    """
    Calls OpenAI to classify a review as good, bad, or neutral.
    Returns dict: {"label": "good"/"bad"/"neutral", "confidence": float, "explanation": str}
    """
    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json",
    }
    prompt = f"""
    You are a sentiment classifier. 
    Classify the following review strictly as one of: "good", "bad", or "neutral".
    Respond ONLY in JSON with keys: label, confidence (0-1 float), explanation.

    Review: {review_text}
    """
    data = {
        "model": OPENAI_MODEL,
        "messages": [
            {"role": "system", "content": "You are a precise sentiment analysis assistant."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.0,  # deterministic output
    }

    try:
        r = requests.post(url, headers=headers, json=data, timeout=30)
        r.raise_for_status()
        content = r.json()["choices"][0]["message"]["content"].strip()
        # Try to parse JSON response
        import json
        result = json.loads(content)
        return {
            "label": result.get("label", "neutral").lower(),
            "confidence": float(result.get("confidence", 0.6)),
            "explanation": result.get("explanation", ""),
        }
    except Exception as e:
        # fallback in case parsing fails
        return {
            "label": "neutral",
            "confidence": 0.5,
            "explanation": f"Error calling OpenAI: {str(e)}",
        }




class ScrapeAndAnalyzeView(APIView):
    """
    POST -> scrape + analyze reviews
    GET  -> quick health check / instructions
    """

    def get(self, request):
        return Response({
            "message": "Use POST with JSON to scrape and analyze reviews.",
            "example_payload": {
                "place_urls": ["https://www.google.com/maps/place/...."],
                "max_reviews": 200
            }
        })

    def post(self, request):
        serializer = ScrapeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        place_urls = data["place_urls"]
        max_reviews = data.get("max_reviews", 100)

        if not APIFY_TOKEN:
            return Response(
                {"error": "APIFY_TOKEN not configured."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        results = []
        for url in place_urls:
            actor_input = {
                "startUrls": [url],
                "maxReviews": max_reviews,
                "language": "en",
                "reviewsSort": "newest"
            }
            try:
                run = start_apify_actor_run(APIFY_ACTOR, actor_input, APIFY_TOKEN)
                run_id = run.get("id")
                
                if not run_id:
                    results.append({"place_url": url, "error": "Failed to start actor run"})
                    continue

                # Wait for run to complete
                run_info = get_run(run_id, APIFY_TOKEN, wait_for_finish=1, timeout_secs=300)
                
                if run_info.get("status") != "SUCCEEDED":
                    results.append({
                        "place_url": url, 
                        "error": f"Run failed with status: {run_info.get('status')}"
                    })
                    continue
                    
                dataset_id = run_info.get("defaultDatasetId")
                if not dataset_id:
                    results.append({"place_url": url, "error": "Could not determine datasetId from run."})
                    continue

                items = get_dataset_items(dataset_id, APIFY_TOKEN, limit=max_reviews)
                processed = []
                for item in items:
                    review_text = item.get("reviewText") or item.get("text") or item.get("comment") or ""
                    rating = item.get("rating") or item.get("stars") or None
                    analysis = analyze_sentiment(review_text)
                    processed.append({
                        "raw": item,
                        "review_text": review_text,
                        "rating": rating,
                        "llm_label": analysis["label"],
                        "llm_confidence": analysis.get("confidence"),
                        "llm_explanation": analysis.get("explanation")
                    })

                results.append({"place_url": url, "dataset_id": dataset_id, "reviews": processed})
            except requests.HTTPError as e:
                results.append({"place_url": url, "error": f"HTTP error: {str(e)}"})
            except Exception as e:
                results.append({"place_url": url, "error": str(e)})

        return Response({"results": results})
