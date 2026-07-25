import httpx
from typing import Optional

BASE = "https://en.wikipedia.org/api/rest_v1"

async def search(query: str) -> dict:
    try:
        async with httpx.AsyncClient() as client:
            r = await client.get(
                f"{BASE}/page/summary/{query.replace(' ', '_')}",
                headers={"User-Agent": "Jarvis/1.0"},
                timeout=10
            )
            data = r.json()

        if data.get("type") == "disambiguation":
            return await _search_fallback(query)

        if r.status_code == 404 or "title" not in data:
            return await _search_fallback(query)

        summary = data.get("extract", "")
        if len(summary) > 300:
            summary = summary[:300].rsplit('.', 1)[0] + '.'

        return {
            "title": data.get("title"),
            "summary": summary,
            "url": data.get("content_urls", {}).get("desktop", {}).get("page", ""),
            "thumbnail": data.get("thumbnail", {}).get("source", None),
            "spoken": summary
        }

    except Exception as e:
        return {"error": str(e)}


async def _search_fallback(query: str) -> dict:
    try:
        async with httpx.AsyncClient() as client:
            r = await client.get(
                "https://en.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "list": "search",
                    "srsearch": query,
                    "format": "json",
                    "srlimit": 1
                },
                headers={"User-Agent": "Jarvis/1.0"},
                timeout=10
            )
            data = r.json()

        results = data.get("query", {}).get("search", [])
        if not results:
            return {"error": f"No Wikipedia article found for '{query}'"}

        top = results[0]["title"]
        return await search(top)

    except Exception as e:
        return {"error": str(e)}