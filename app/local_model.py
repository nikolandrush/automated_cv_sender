"""Optional local-only model integration.

The model assists with phrasing only. Evidence-based scoring and confirmed
candidate facts remain authoritative. Requests are restricted to loopback.
"""

from dataclasses import dataclass
from ipaddress import ip_address
from urllib.parse import urlparse

import httpx

from app.config import settings


class LocalModelConfigurationError(ValueError):
    pass


def validate_local_endpoint(base_url: str, *, allow_private: bool = False) -> str:
    parsed = urlparse(base_url)
    if parsed.scheme != "http" or parsed.hostname is None:
        raise LocalModelConfigurationError("Local model endpoint must be an http loopback URL")
    host = parsed.hostname.lower()
    is_loopback = host == "localhost"
    if not is_loopback:
        try:
            address = ip_address(host)
        except ValueError:
            address = None
        if address is not None:
            is_loopback = address.is_loopback or (allow_private and address.is_private)
    if not is_loopback:
        raise LocalModelConfigurationError("Local model endpoint must resolve to localhost, a loopback IP or an explicitly allowed private address")
    return base_url.rstrip("/")


@dataclass(frozen=True)
class LocalModelResult:
    text: str
    model: str


class OllamaProvider:
    name = "ollama_local"

    def __init__(self, base_url: str, model: str, timeout_seconds: float = 30.0) -> None:
        self.base_url = validate_local_endpoint(base_url, allow_private=settings.local_llm_allow_private_network)
        self.model = model
        self.timeout_seconds = timeout_seconds

    def generate(self, prompt: str) -> LocalModelResult:
        response = httpx.post(
            f"{self.base_url}/api/generate",
            json={"model": self.model, "prompt": prompt, "stream": False},
            timeout=self.timeout_seconds,
        )
        response.raise_for_status()
        payload = response.json()
        text = payload.get("response")
        if not isinstance(text, str) or not text.strip():
            raise RuntimeError("Local model returned an empty response")
        return LocalModelResult(text=text.strip(), model=str(payload.get("model") or self.model))


def build_evidence_prompt(question: str, evidence: list[str], vacancy_context: str | None = None) -> str:
    facts = "\n".join(f"- {item}" for item in evidence)
    return (
        "Answer the application question using only the confirmed evidence below.\n"
        "If evidence is insufficient, answer exactly: NEEDS_USER_INPUT.\n"
        "Do not invent skills, years, employers, education, metrics, salary, location, "
        "availability, or personal data. Keep the answer concise.\n\n"
        f"Vacancy context:\n{vacancy_context or '(none)'}\n\n"
        f"Confirmed evidence:\n{facts or '(none)'}\n\nQuestion:\n{question}"
    )
