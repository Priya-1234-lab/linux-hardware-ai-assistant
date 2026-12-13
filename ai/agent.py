"""Groq tool-calling agent with a strict local tool dispatcher."""
from __future__ import annotations

import json
from typing import Any

from ai.prompts import SYSTEM_PROMPT
from tools import inspectors

MODEL_DEFAULT = "openai/gpt-oss-120b"
MAX_TOOL_ROUNDS = 5

TOOL_DEFINITIONS = [
    {"type": "function", "function": {"name": "get_system_overview", "description": "Get a broad overview of Linux OS, CPU, memory visible to Linux, and disks.", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}},
    {"type": "function", "function": {"name": "get_cpu_info", "description": "Inspect processor model, architecture, cores and logical processors.", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}},
    {"type": "function", "function": {"name": "get_memory_info", "description": "Inspect RAM visible to the Linux environment and swap usage. This does not identify physical RAM slots.", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}},
    {"type": "function", "function": {"name": "get_storage_info", "description": "Inspect Linux block devices, reported sizes, transport and rotational hints.", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}},
    {"type": "function", "function": {"name": "get_gpu_info", "description": "Inspect display controllers and NVIDIA GPU details when Linux utilities expose them.", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}},
    {"type": "function", "function": {"name": "get_memory_upgrade_info", "description": "Inspect firmware/SMBIOS RAM module slots and maximum capacity when dmidecode can access them.", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}},
    {"type": "function", "function": {"name": "get_motherboard_info", "description": "Inspect motherboard manufacturer and product from firmware/SMBIOS where available.", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}},
]

TOOL_FUNCTIONS = {
    "get_system_overview": inspectors.get_system_overview,
    "get_cpu_info": inspectors.get_cpu_info,
    "get_memory_info": inspectors.get_memory_info,
    "get_storage_info": inspectors.get_storage_info,
    "get_gpu_info": inspectors.get_gpu_info,
    "get_memory_upgrade_info": inspectors.get_memory_upgrade_info,
    "get_motherboard_info": inspectors.get_motherboard_info,
}


def dispatch_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Execute only a known function and reject all model-supplied arguments."""
    function = TOOL_FUNCTIONS.get(name)
    if function is None:
        raise ValueError(f"Tool is not allow-listed: {name}")
    if not isinstance(arguments, dict) or arguments:
        raise ValueError("This tool accepts no arguments.")
    result = function()
    if not isinstance(result, dict):
        raise TypeError("Hardware tools must return a dictionary.")
    return result


def answer_with_groq(
    api_key: str,
    question: str,
    prior_messages: list[dict[str, str]] | None = None,
    model: str = MODEL_DEFAULT,
) -> tuple[str, list[dict[str, Any]]]:
    """Run a bounded function-calling loop. Returns answer and tool trace."""
    if not api_key.strip():
        raise ValueError("A Groq API key is required for AI tool-calling mode.")

    from groq import Groq

    client = Groq(api_key=api_key.strip(), timeout=45.0, max_retries=1)
    messages: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
    for message in (prior_messages or [])[-10:]:
        if message.get("role") in {"user", "assistant"} and isinstance(message.get("content"), str):
            messages.append({"role": message["role"], "content": message["content"][:4000]})
    messages.append({"role": "user", "content": question[:4000]})

    trace: list[dict[str, Any]] = []
    for _round in range(MAX_TOOL_ROUNDS):
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=TOOL_DEFINITIONS,
            tool_choice="auto",
            temperature=0.1,
            max_completion_tokens=900,
        )
        assistant_message = response.choices[0].message
        tool_calls = assistant_message.tool_calls or []
        if not tool_calls:
            return assistant_message.content or "I couldn't generate a response from the available hardware information.", trace

        messages.append(assistant_message.model_dump(exclude_none=True))
        for tool_call in tool_calls:
            tool_name = tool_call.function.name
            try:
                parsed_arguments = json.loads(tool_call.function.arguments or "{}")
                if not isinstance(parsed_arguments, dict):
                    raise ValueError("Tool arguments must be a JSON object.")
                result = dispatch_tool(tool_name, parsed_arguments)
            except Exception as exc:  # return a safe tool error to the model, never run arbitrary input
                result = {"available": False, "error": f"Tool request rejected or failed: {exc.__class__.__name__}: {str(exc)[:180]}"}
            trace.append({"tool": tool_name, "result": result})
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "name": tool_name,
                    "content": json.dumps(result, ensure_ascii=False, default=str),
                }
            )

    # One final no-tools request prevents an unbounded agent loop.
    final_response = client.chat.completions.create(
        model=model,
        messages=messages + [{"role": "user", "content": "Summarize only the verified results collected so far. State any unknowns."}],
        tool_choice="none",
        temperature=0.1,
        max_completion_tokens=900,
    )
    return final_response.choices[0].message.content or "I reached the tool-call limit. Please ask a more specific question.", trace
