from __future__ import annotations

import json
import os
import uuid
from typing import Protocol

import httpx
from dotenv import load_dotenv

from agent_runtime.app.core.schemas import ModelResponse, ToolCall


load_dotenv()


class ModelClient(Protocol):
    def chat(self, messages: list[dict], tools: list[dict]) -> ModelResponse:
        ...


class FakeModelClient:
    def __init__(self, scripted: list[dict]) -> None:
        self.scripted = list(scripted)

    def chat(self, messages: list[dict], tools: list[dict]) -> ModelResponse:
        if not self.scripted:
            return ModelResponse(text="任务已结束。", content=[{"type": "text", "text": "任务已结束。"}])
        item = self.scripted.pop(0)
        if "final" in item:
            return ModelResponse(text=item["final"], content=[{"type": "text", "text": item["final"]}])
        call = ToolCall(id=f"call_{uuid.uuid4().hex[:8]}", name=item["tool"], arguments=item["args"])
        return ModelResponse(
            content=[{"type": "tool_use", "id": call.id, "name": call.name, "input": call.arguments}],
            tool_calls=[call],
        )


class OpenAICompatibleModelClient:
    def __init__(self, base_url: str | None = None, api_key: str | None = None, model: str | None = None) -> None:
        self.base_url = base_url or os.getenv("OPENAI_COMPAT_BASE_URL", "")
        self.api_key = api_key or os.getenv("OPENAI_COMPAT_API_KEY", "")
        self.model = model or os.getenv("MODEL_ID", "deepseek-chat")

    def chat(self, messages: list[dict], tools: list[dict]) -> ModelResponse:
        if not self.base_url or not self.api_key:
            raise RuntimeError("OPENAI_COMPAT_BASE_URL and OPENAI_COMPAT_API_KEY are required")
        payload = {
            "model": self.model,
            "messages": messages,
            "tools": [{"type": "function", "function": _to_openai_tool(tool)} for tool in tools],
        }
        headers = {"Authorization": f"Bearer {self.api_key}"}
        with httpx.Client(timeout=60) as client:
            response = client.post(f"{self.base_url.rstrip('/')}/chat/completions", json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
        msg = data["choices"][0]["message"]
        tool_calls = []
        for call in msg.get("tool_calls", []) or []:
            tool_calls.append(
                ToolCall(
                    id=call["id"],
                    name=call["function"]["name"],
                    arguments=json.loads(call["function"].get("arguments") or "{}"),
                )
            )
        return ModelResponse(text=msg.get("content") or "", content=[msg], tool_calls=tool_calls)


def _to_openai_tool(tool: dict) -> dict:
    return {
        "name": tool["name"],
        "description": tool["description"],
        "parameters": tool["input_schema"],
    }


class GeminiModelClient:
    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        self.api_key = api_key or os.getenv("GEMINI_API_KEY", "")
        self.model = model or os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        self.proxy = os.getenv("AGENT_HTTP_PROXY") or os.getenv("HTTPS_PROXY") or os.getenv("HTTP_PROXY")

    def chat(self, messages: list[dict], tools: list[dict]) -> ModelResponse:
        if not self.api_key:
            raise RuntimeError("GEMINI_API_KEY is required")
        payload = {
            "contents": _to_gemini_contents(messages),
            "tools": [{"functionDeclarations": [_to_gemini_tool(tool) for tool in tools]}],
        }
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        with httpx.Client(timeout=60, proxy=self.proxy) as client:
            response = client.post(url, json=payload, headers={"x-goog-api-key": self.api_key})
            response.raise_for_status()
            data = response.json()
        return _from_gemini_response(data)


def _to_gemini_tool(tool: dict) -> dict:
    return {
        "name": tool["name"],
        "description": tool["description"],
        "parameters": tool["input_schema"],
    }


def _to_gemini_contents(messages: list[dict]) -> list[dict]:
    contents = []
    for message in messages:
        role = message.get("role", "user")
        content = message.get("content", "")
        if role == "assistant":
            gemini_role = "model"
        else:
            gemini_role = "user"
        contents.append({"role": gemini_role, "parts": _to_gemini_parts(content)})
    return contents


def _to_gemini_parts(content) -> list[dict]:
    if isinstance(content, str):
        return [{"text": content}]
    if isinstance(content, list):
        parts = []
        for item in content:
            if item.get("type") == "tool_use":
                parts.append(
                    {
                        "functionCall": {
                            "id": item.get("id"),
                            "name": item["name"],
                            "args": item.get("input", {}),
                        }
                    }
                )
            elif item.get("type") == "tool_result":
                response_payload = _parse_json_or_text(item.get("content", ""))
                parts.append(
                    {
                        "functionResponse": {
                            "id": item.get("tool_use_id"),
                            "name": item.get("tool_name", "unknown_tool"),
                            "response": {"result": response_payload},
                        }
                    }
                )
            elif "text" in item:
                parts.append({"text": item["text"]})
        return parts or [{"text": ""}]
    return [{"text": json.dumps(content, ensure_ascii=False)}]


def _parse_json_or_text(value: str):
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return value


def _from_gemini_response(data: dict) -> ModelResponse:
    candidates = data.get("candidates") or []
    if not candidates:
        return ModelResponse(text="", content=[])
    content = candidates[0].get("content", {})
    parts = content.get("parts", [])
    text_parts = []
    tool_calls = []
    output_content = []
    for index, part in enumerate(parts):
        if "text" in part:
            text_parts.append(part["text"])
            output_content.append({"type": "text", "text": part["text"]})
        function_call = part.get("functionCall")
        if function_call:
            call_id = function_call.get("id") or f"gemini_call_{uuid.uuid4().hex[:8]}_{index}"
            args = function_call.get("args") or {}
            call = ToolCall(id=call_id, name=function_call["name"], arguments=args)
            tool_calls.append(call)
            output_content.append({"type": "tool_use", "id": call.id, "name": call.name, "input": call.arguments})
    return ModelResponse(text="".join(text_parts), content=output_content, tool_calls=tool_calls)
