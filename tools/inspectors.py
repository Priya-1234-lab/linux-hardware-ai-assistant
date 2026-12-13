"""Hardware inspectors. Values are reported only when the OS exposes evidence."""
from __future__ import annotations

import json
import os
import platform
import re
from typing import Any

import psutil

from tools.command_runner import run_allowed_command


def is_wsl() -> bool:
    candidates = []
    for path in ("/proc/sys/kernel/osrelease", "/proc/version"):
        try:
            with open(path, "r", encoding="utf-8") as handle:
                candidates.append(handle.read().lower())
        except OSError:
            pass
    return any("microsoft" in item or "wsl" in item for item in candidates)


def _lscpu_fields(output: str) -> dict[str, str]:
    try:
        payload = json.loads(output)
        return {
            str(item.get("field", "")).rstrip(":").strip().lower(): str(item.get("data", "")).strip()
            for item in payload.get("lscpu", [])
        }
    except (json.JSONDecodeError, AttributeError, TypeError):
        return {}


def get_cpu_info() -> dict[str, Any]:
    result = run_allowed_command("lscpu")
    if not result["available"]:
        return {"available": False, "error": result["error"], "source": "lscpu"}

    fields = _lscpu_fields(result["stdout"])
    try:
        cores_per_socket = int(fields.get("core(s) per socket", ""))
        socket_count = int(fields.get("socket(s)", "1"))
        physical_cores_total = cores_per_socket * socket_count
    except (TypeError, ValueError):
        cores_per_socket = psutil.cpu_count(logical=False)
        socket_count = fields.get("socket(s)", "Not reported")
        physical_cores_total = cores_per_socket if cores_per_socket is not None else "Not reported"
    return {
        "available": True,
        "source": "lscpu",
        "processor_model": fields.get("model name") or platform.processor() or "Not reported",
        "architecture": fields.get("architecture", platform.machine()),
        "vendor": fields.get("vendor id", "Not reported"),
        "physical_cores_total": physical_cores_total,
        "cores_per_socket": cores_per_socket,
        "sockets": socket_count,
        "logical_processors": fields.get("cpu(s)", str(psutil.cpu_count(logical=True) or "Not reported")),
        "threads_per_core": fields.get("thread(s) per core", "Not reported"),
        "max_frequency_mhz": fields.get("cpu max mhz", "Not reported"),
        "environment": "WSL2 virtualized Linux environment" if is_wsl() else "Linux",
        "note": "CPU details are reported by the Linux environment; some values may be virtualized under WSL.",
    }


def get_memory_info() -> dict[str, Any]:
    memory = psutil.virtual_memory()
    swap = psutil.swap_memory()
    return {
        "available": True,
        "source": "psutil / Linux memory interfaces",
        "scope": "Memory visible to this Linux environment. Under WSL this may be a configured/virtualized limit, not the laptop's total physical RAM.",
        "total_gib": round(memory.total / (1024**3), 2),
        "available_gib": round(memory.available / (1024**3), 2),
        "used_gib": round(memory.used / (1024**3), 2),
        "used_percent": memory.percent,
        "swap_total_gib": round(swap.total / (1024**3), 2),
        "swap_used_gib": round(swap.used / (1024**3), 2),
        "physical_ram_slots": "Unknown; slot data requires firmware/SMBIOS information, which may not be exposed in WSL.",
    }


def get_storage_info() -> dict[str, Any]:
    result = run_allowed_command("lsblk")
    if not result["available"]:
        return {"available": False, "error": result["error"], "source": "lsblk"}

    try:
        payload = json.loads(result["stdout"])
        devices = payload.get("blockdevices", [])
    except (json.JSONDecodeError, AttributeError, TypeError):
        return {"available": False, "error": "Could not parse lsblk JSON output.", "source": "lsblk"}

    disks: list[dict[str, Any]] = []
    for device in devices:
        if str(device.get("type", "")).lower() != "disk":
            continue
        rota = device.get("rota")
        if rota in (0, "0", False):
            media_type = "SSD/non-rotational (as reported by Linux)"
        elif rota in (1, "1", True):
            media_type = "Rotational (as reported by Linux)"
        else:
            media_type = "Unknown"
        disks.append(
            {
                "name": device.get("name", "Unknown"),
                "size": device.get("size", "Unknown"),
                "model": device.get("model") or "Not reported",
                "transport": device.get("tran") or "Not reported",
                "media_type": media_type,
                "filesystem": device.get("fstype") or "Not reported",
                "mountpoint": device.get("mountpoint") or "Not reported",
            }
        )

    return {
        "available": True,
        "source": "lsblk",
        "disks": disks,
        "environment_note": (
            "WSL exposes virtual disks to Linux. These entries do not necessarily identify the physical Windows SSD or prove whether it is NVMe."
            if is_wsl()
            else "Disk details are reported by Linux and may depend on driver support."
        ),
    }


def get_gpu_info() -> dict[str, Any]:
    pci_result = run_allowed_command("lspci")
    gpu_devices: list[str] = []
    if pci_result["available"]:
        for line in pci_result["stdout"].splitlines():
            if re.search(r"(vga compatible controller|3d controller|display controller)", line, re.I):
                gpu_devices.append(line.strip())

    nvidia_result = run_allowed_command("nvidia_smi")
    nvidia_rows = []
    if nvidia_result["available"]:
        nvidia_rows = [line.strip() for line in nvidia_result["stdout"].splitlines() if line.strip()]

    dxg_present = os.path.exists("/dev/dxg")
    if not gpu_devices and not nvidia_rows and not dxg_present:
        status = "No GPU model could be identified from the available Linux interfaces. This does not prove that the machine has no GPU."
    else:
        status = "GPU information below is limited to what the current Linux environment exposes."

    return {
        "available": bool(gpu_devices or nvidia_rows or dxg_present),
        "pci_display_devices": gpu_devices,
        "nvidia_smi": nvidia_rows,
        "wsl_gpu_device_interface_detected": dxg_present,
        "source": "lspci, nvidia-smi (when installed), and /dev/dxg presence check",
        "note": status + (" WSL may expose a paravirtual GPU interface without exposing the complete physical GPU model." if is_wsl() and dxg_present else ""),
    }


def _parse_dmidecode_memory(text: str) -> dict[str, Any]:
    maximum = re.search(r"Maximum Capacity:\s*(.+)", text, re.I)
    devices = re.split(r"\n\s*Memory Device\s*\n", text)
    modules: list[dict[str, str]] = []
    for block in devices[1:]:
        def field(name: str) -> str:
            match = re.search(rf"^\s*{re.escape(name)}:\s*(.+)$", block, re.I | re.M)
            return match.group(1).strip() if match else "Not reported"

        size = field("Size")
        locator = field("Locator")
        if size.lower() != "no module installed":
            modules.append({"size": size, "locator": locator, "type": field("Type"), "speed": field("Speed")})

    total_slots = max(0, len(devices) - 1)
    return {
        "max_capacity": maximum.group(1).strip() if maximum else "Not reported by firmware",
        "reported_memory_device_slots": total_slots,
        "installed_modules": modules,
        "empty_slots_estimate": max(0, total_slots - len(modules)),
    }


def get_memory_upgrade_info() -> dict[str, Any]:
    result = run_allowed_command("dmidecode_memory")
    if not result["available"]:
        return {
            "available": False,
            "error": result["error"],
            "source": "dmidecode",
            "safe_guidance": "Do not infer slot count or maximum RAM from current RAM usage. Run on a supported physical Linux installation with the required read permission, or check the laptop manufacturer's specifications.",
        }
    parsed = _parse_dmidecode_memory(result["stdout"])
    parsed.update({"available": True, "source": "dmidecode SMBIOS memory records"})
    if is_wsl():
        parsed["note"] = "WSL commonly does not expose physical SMBIOS memory-slot details; verify these records against the physical laptop firmware/manufacturer if they appear incomplete."
    return parsed


def get_motherboard_info() -> dict[str, Any]:
    result = run_allowed_command("dmidecode_baseboard")
    if not result["available"]:
        return {
            "available": False,
            "error": result["error"],
            "source": "dmidecode",
            "safe_guidance": "Motherboard information may require root access and firmware/SMBIOS exposure. The assistant will not guess it.",
        }

    def extract(label: str) -> str:
        match = re.search(rf"^\s*{re.escape(label)}:\s*(.+)$", result["stdout"], re.I | re.M)
        return match.group(1).strip() if match else "Not reported"

    return {
        "available": True,
        "manufacturer": extract("Manufacturer"),
        "product": extract("Product Name"),
        "version": extract("Version"),
        "serial_number": "Not collected for privacy",
        "source": "dmidecode baseboard records",
    }


def get_system_overview() -> dict[str, Any]:
    return {
        "operating_system": platform.platform(),
        "linux_distribution": platform.freedesktop_os_release().get("PRETTY_NAME", "Unknown") if hasattr(platform, "freedesktop_os_release") else "Unknown",
        "kernel": platform.release(),
        "environment": "WSL2" if is_wsl() else "Linux",
        "python_version": platform.python_version(),
        "cpu": get_cpu_info(),
        "memory": get_memory_info(),
        "storage": get_storage_info(),
        "note": "Only information exposed to this Linux environment is reported. Missing fields remain unknown rather than being guessed.",
    }
