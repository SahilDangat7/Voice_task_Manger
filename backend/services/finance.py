import httpx
import os

async def get_rate(base: str, target: str) -> dict:
    base = base.upper()
    target = target.upper()
    try:
        async with httpx.AsyncClient() as client:
            r = await client.get(
                f"https://open.er-api.com/v6/latest/{base}",
                timeout=10
            )
            data = r.json()
        if data.get("result") != "success":
            return {"error": f"Could not get rate for {base} → {target}"}
        rate = data.get("rates", {}).get(target)
        if not rate:
            return {"error": f"Currency {target} not found"}
        rate = round(rate, 4)
        return {
            "base": base,
            "target": target,
            "rate": rate,
            "spoken": f"1 {base} is {rate} {target}"
        }
    except Exception as e:
        return {"error": str(e)}

async def convert(amount: float, base: str, target: str) -> dict:
    result = await get_rate(base, target)
    if "error" in result:
        return result
    converted = round(amount * result["rate"], 2)
    return {
        "base": base,
        "target": target,
        "amount": amount,
        "converted": converted,
        "rate": result["rate"],
        "spoken": f"{amount} {base} is {converted} {target}"
    }