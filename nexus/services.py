import aiohttp
from . import config


async def ask_ai(
    prompt: str,
    system: str = "Você é o NEXUS, assistente útil de um servidor Discord. Responda em português.",
    *,
    temperature: float = 0.7,
    max_completion_tokens: int = 2048,
    response_format: dict | None = None,
    reasoning_effort: str | None = None,
) -> str | None:
    if not config.AI_API_KEY:
        return None

    url = f"{config.AI_BASE_URL}/chat/completions"
    headers = {
        "Authorization": f"Bearer {config.AI_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": config.AI_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "temperature": temperature,
        "max_completion_tokens": max_completion_tokens,
    }
    if response_format:
        payload["response_format"] = response_format
    if reasoning_effort:
        payload["reasoning_effort"] = reasoning_effort

    timeout = aiohttp.ClientTimeout(total=90)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.post(url, headers=headers, json=payload) as response:
            if response.status >= 400:
                detail = await response.text()
                raise RuntimeError(
                    f"Provedor de IA retornou HTTP {response.status}: {detail[:300]}"
                )
            data = await response.json()
            content = data["choices"][0]["message"].get("content")
            if not content:
                raise RuntimeError("A IA não retornou conteúdo.")
            return content.strip()
