import os
from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()

def _client():
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        return None
    return TavilyClient(api_key=api_key)


async def search(query: str, mode: str = "general") -> dict:
    client = _client()
    if not client:
        return {"error": "Tavily API key not configured"}
    try:
        response = client.search(
            query=query,
            search_depth="basic",
            max_results=5,
            include_answer=True,
            include_raw_content=False,
        )
        answer = response.get("answer", "")
        results = response.get("results", [])

        sources = [
            {
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "snippet": r.get("content", "")[:200],
                "score": round(r.get("score", 0), 2),
            }
            for r in results[:5]
        ]

        if answer:
            spoken = answer[:300]
            if len(answer) > 300:
                spoken = spoken.rsplit('.', 1)[0] + '.'
        elif sources:
            spoken = f"Here's what I found about {query}. {sources[0]['snippet']}"
        else:
            spoken = f"I couldn't find anything about {query}."

        return {
            "query": query,
            "answer": answer,
            "sources": sources,
            "spoken": spoken,
        }

    except Exception as e:
        return {"error": str(e)}


async def search_news(query: str) -> dict:
    client = _client()
    if not client:
        return {"error": "Tavily API key not configured"}
    try:
        response = client.search(
            query=query,
            search_depth="basic",
            max_results=5,
            include_answer=True,
            topic="news",
        )
        answer = response.get("answer", "")
        results = response.get("results", [])

        sources = [
            {
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "snippet": r.get("content", "")[:200],
                "published_date": r.get("published_date", ""),
            }
            for r in results[:5]
        ]

        spoken = answer[:300] if answer else f"Here are the latest results for {query}."
        if len(answer) > 300:
            spoken = spoken.rsplit('.', 1)[0] + '.'

        return {
            "query": query,
            "answer": answer,
            "sources": sources,
            "spoken": spoken,
        }

    except Exception as e:
        return {"error": str(e)}