"""Chat LLM: Groq (default, free tier), Ollama (local), or OpenAI. Healthcare-safe prompts."""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from app.config import Config

logger = logging.getLogger(__name__)

MEDICAL_SAFETY_PREFIX = (
    "You assist with understanding medical documents for educational purposes only. "
    "You are not a doctor. Never provide a diagnosis or definitive medical advice. "
    "Encourage consulting a qualified clinician for decisions. "
    "If the user asks for diagnosis or treatment decisions, refuse and redirect."
)


def get_chat(cfg: type[Config] = Config, temperature: float = 0.2) -> BaseChatModel:
    p = cfg.LLM_PROVIDER
    if p == "groq":
        if not cfg.GROQ_API_KEY:
            raise RuntimeError("GROQ_API_KEY is required when LLM_PROVIDER=groq")
        from langchain_groq import ChatGroq

        return ChatGroq(
            groq_api_key=cfg.GROQ_API_KEY,
            model_name=cfg.GROQ_MODEL,
            temperature=temperature,
        )
    if p == "openai":
        if not cfg.OPENAI_API_KEY:
            raise RuntimeError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=cfg.OPENAI_MODEL,
            api_key=cfg.OPENAI_API_KEY,
            temperature=temperature,
        )
    if p == "ollama":
        from langchain_community.chat_models import ChatOllama

        return ChatOllama(
            model=cfg.OLLAMA_MODEL,
            base_url=cfg.OLLAMA_BASE_URL,
            temperature=temperature,
        )
    raise ValueError(f"Unknown LLM_PROVIDER: {p!r}. Use groq, ollama, or openai.")


def _parse_json_loose(raw: str) -> dict[str, Any]:
    raw = raw.strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass
    m = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", raw)
    if m:
        try:
            return json.loads(m.group(1).strip())
        except json.JSONDecodeError:
            pass
    m2 = re.search(r"\{[\s\S]*\}", raw)
    if m2:
        try:
            return json.loads(m2.group(0))
        except json.JSONDecodeError:
            pass
    logger.warning("LLM returned non-JSON; wrapping as message")
    return {"raw": raw}


def invoke_text(
    cfg: type[Config],
    system: str,
    user: str,
    temperature: float = 0.2,
) -> str:
    chat = get_chat(cfg, temperature=temperature)
    messages = [
        SystemMessage(content=f"{MEDICAL_SAFETY_PREFIX}\n\n{system}"),
        HumanMessage(content=user),
    ]
    resp = chat.invoke(messages)
    return (resp.content or "").strip()


def invoke_json(
    cfg: type[Config],
    system: str,
    user: str,
    temperature: float = 0.1,
) -> dict[str, Any]:
    json_instruction = "\nRespond with valid JSON only, no markdown or explanation outside the JSON object."
    messages = [
        SystemMessage(content=f"{MEDICAL_SAFETY_PREFIX}\n\n{system}{json_instruction}"),
        HumanMessage(content=user),
    ]

    if cfg.LLM_PROVIDER == "groq":
        if not cfg.GROQ_API_KEY:
            raise RuntimeError("GROQ_API_KEY is required when LLM_PROVIDER=groq")
        from langchain_groq import ChatGroq

        base = {
            "groq_api_key": cfg.GROQ_API_KEY,
            "model_name": cfg.GROQ_MODEL,
            "temperature": temperature,
        }
        chat = ChatGroq(
            **base,
            model_kwargs={"response_format": {"type": "json_object"}},
        )
        try:
            resp = chat.invoke(messages)
        except Exception as e:
            logger.warning("Groq JSON mode failed (%s); retrying without response_format", e)
            resp = ChatGroq(**base).invoke(messages)
        return _parse_json_loose((resp.content or "").strip())

    if cfg.LLM_PROVIDER == "openai":
        from langchain_openai import ChatOpenAI

        if not cfg.OPENAI_API_KEY:
            raise RuntimeError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")
        chat = ChatOpenAI(
            model=cfg.OPENAI_MODEL,
            api_key=cfg.OPENAI_API_KEY,
            temperature=temperature,
            model_kwargs={"response_format": {"type": "json_object"}},
        )
        resp = chat.invoke(messages)
        return _parse_json_loose((resp.content or "").strip())

    if cfg.LLM_PROVIDER == "ollama":
        from langchain_community.chat_models import ChatOllama

        chat = ChatOllama(
            model=cfg.OLLAMA_MODEL,
            base_url=cfg.OLLAMA_BASE_URL,
            temperature=temperature,
            format="json",
        )
        resp = chat.invoke(messages)
        return _parse_json_loose((resp.content or "").strip())

    raise ValueError(f"Unknown LLM_PROVIDER: {cfg.LLM_PROVIDER!r}")
