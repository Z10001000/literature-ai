"""AI analysis service using DeepSeek API."""
import json
import httpx
from app.core.config import DEEPSEEK_API_KEY, DEEPSEEK_MODEL, DEEPSEEK_BASE_URL


class AIService:
    def __init__(self):
        self.api_key = DEEPSEEK_API_KEY
        self.model = DEEPSEEK_MODEL
        self.base_url = DEEPSEEK_BASE_URL

    @property
    def available(self) -> bool:
        return bool(self.api_key)

    def analyze(self, title: str, abstract: str) -> dict:
        if not self.available:
            return {"content": f"Study aim: {title[:80]}", "method": "Set DEEPSEEK_API_KEY", "innovation": "Set DEEPSEEK_API_KEY"}
        prompt = "Analyze the following academic paper. Return a JSON object with three fields (all in Chinese): {\"content\":\"study aim in 50 chars\",\"method\":\"method in 50 chars\",\"innovation\":\"innovation in 50 chars\"}"
        try:
            with httpx.Client(timeout=30.0) as client:
                resp = client.post(f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                    json={"model": self.model, "messages": [
                        {"role": "system", "content": prompt},
                        {"role": "user", "content": f"Title: {title}\nAbstract: {(abstract or '')[:2000]}"}],
                        "temperature": 0.3, "max_tokens": 1000})
                data = resp.json()
                content = data["choices"][0]["message"]["content"]
                try:
                    return json.loads(content)
                except json.JSONDecodeError:
                    return {"content": content[:100], "method": "", "innovation": ""}
        except Exception:
            return {"content": "Analysis failed", "method": "", "innovation": ""}

    def translate(self, title: str, abstract: str) -> dict:
        if not self.available:
            return {"zh_title": "", "zh_abstract": "", "note": "Set DEEPSEEK_API_KEY for AI translation"}
        prompt = "Translate the paper title and abstract to Chinese. Return JSON: {\"zh_title\":\"...\",\"zh_abstract\":\"...\"}"
        try:
            with httpx.Client(timeout=30.0) as client:
                resp = client.post(f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                    json={"model": self.model, "messages": [
                        {"role": "system", "content": prompt},
                        {"role": "user", "content": f"Title: {title}\nAbstract: {(abstract or '')[:2000]}"}],
                        "temperature": 0.3, "max_tokens": 1000})
                data = resp.json()
                content = data["choices"][0]["message"]["content"]
                try:
                    return json.loads(content)
                except json.JSONDecodeError:
                    return {"zh_title": content[:100], "zh_abstract": ""}
        except Exception:
            return {"zh_title": "", "zh_abstract": ""}


ai_service = AIService()
