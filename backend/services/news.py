import httpx
import os
from dotenv import load_dotenv
from typing import Optional

load_dotenv()

BASE = "https://newsapi.org/v2"

async def get_top_headlines(topic: Optional[str] = None, country: str = "us") -> dict:
    api_key = os.getenv("NEWS_API_KEY")
    
    params = {
        "apiKey": api_key,
        "pageSize": 5,
    }
    if topic:
        params["q"] = topic
        params["sortBy"] = "relevancy"
        endpoint = f"{BASE}/everything"
    else:
        params["country"] = country
        endpoint = f"{BASE}/top-headlines"

    async with httpx.AsyncClient() as client:
        r = await client.get(endpoint, params=params)
        data = r.json()

    if data.get("status") != "ok":
        return {"error": data.get("message", "News fetch failed")}

    articles = data.get("articles", [])[:5]
    if not articles:
        return {"error": "No articles found"}

    headlines = [
        {
            "title": a["title"],
            "source": a["source"]["name"],
            "url": a["url"],
            "description": a.get("description", "")
        }
        for a in articles
        if a.get("title") and "[Removed]" not in a["title"]
    ]

    if topic:
        intro = f"Here are the top news stories about {topic}."
    else:
        intro = "Here are today's top headlines."

    spoken_titles = ". ".join([h["title"].split(" - ")[0] for h in headlines[:3]])
    spoken = f"{intro} {spoken_titles}."

    return {
        "topic": topic or "top headlines",
        "articles": headlines,
        "spoken": spoken
    }