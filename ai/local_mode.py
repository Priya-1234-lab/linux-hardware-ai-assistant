"""Deterministic local-only answers when no cloud API key is configured."""
from __future__ import annotations

from tools import inspectors


def answer_locally(question: str) -> tuple[str, list[dict]]:
    q = question.lower()
    if any(word in q for word in ("cpu", "processor", "core", "thread")):
        name, result = "get_cpu_info", inspectors.get_cpu_info()
    elif any(word in q for word in ("ram", "memory", "swap")) and any(word in q for word in ("upgrade", "slot", "maximum", "max", "add", "expand")):
        name, result = "get_memory_upgrade_info", inspectors.get_memory_upgrade_info()
    elif any(word in q for word in ("ram", "memory", "swap")):
        name, result = "get_memory_info", inspectors.get_memory_info()
    elif any(word in q for word in ("ssd", "disk", "storage", "nvme")):
        name, result = "get_storage_info", inspectors.get_storage_info()
    elif any(word in q for word in ("gpu", "graphics", "graphic", "video card")):
        name, result = "get_gpu_info", inspectors.get_gpu_info()
    elif any(word in q for word in ("motherboard", "mainboard", "baseboard")):
        name, result = "get_motherboard_info", inspectors.get_motherboard_info()
    else:
        name, result = "get_system_overview", inspectors.get_system_overview()

    response = (
        "**Local inspection result (no LLM/API used):**\n\n"
        "```json\n" + __import__("json").dumps(result, indent=2, ensure_ascii=False) + "\n```\n\n"
        "This is a deterministic hardware snapshot. Add a Groq API key in the sidebar to enable natural-language AI tool calling."
    )
    return response, [{"tool": name, "result": result}]
