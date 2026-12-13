"""Safe, allow-listed command runner for read-only hardware inspection."""
from __future__ import annotations

import shutil
import subprocess
from typing import Any

# Commands and arguments are fixed in code. No model/user input is interpolated.
ALLOWED_COMMANDS: dict[str, tuple[str, ...]] = {
    "lscpu": ("lscpu", "--json"),
    "lsblk": ("lsblk", "--json", "-o", "NAME,TYPE,SIZE,ROTA,TRAN,MODEL,FSTYPE,MOUNTPOINT"),
    "lspci": ("lspci", "-nn"),
    "dmidecode_baseboard": ("dmidecode", "--type", "baseboard"),
    "dmidecode_memory": ("dmidecode", "--type", "memory"),
    "nvidia_smi": (
        "nvidia-smi",
        "--query-gpu=name,memory.total,driver_version",
        "--format=csv,noheader",
    ),
}


def run_allowed_command(command_key: str, timeout: int = 8) -> dict[str, Any]:
    """Run one preconfigured command without a shell and with a strict timeout."""
    if command_key not in ALLOWED_COMMANDS:
        raise ValueError(f"Command is not allow-listed: {command_key}")

    argv = ALLOWED_COMMANDS[command_key]
    executable = shutil.which(argv[0])
    if executable is None:
        return {
            "available": False,
            "command": command_key,
            "error": f"Required utility '{argv[0]}' is not installed.",
            "stdout": "",
            "stderr": "",
        }

    try:
        result = subprocess.run(
            (executable, *argv[1:]),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            shell=False,
            env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LANG": "C", "LC_ALL": "C"},
        )
    except subprocess.TimeoutExpired:
        return {
            "available": False,
            "command": command_key,
            "error": "The inspection command timed out.",
            "stdout": "",
            "stderr": "",
        }
    except OSError as exc:
        return {
            "available": False,
            "command": command_key,
            "error": f"Could not run inspection utility: {exc.__class__.__name__}",
            "stdout": "",
            "stderr": "",
        }

    stderr = result.stderr.strip()
    if result.returncode != 0:
        lowered = stderr.lower()
        if "permission denied" in lowered or "operation not permitted" in lowered:
            error = "Permission denied. This information may require administrator privileges."
        else:
            error = stderr or f"Command exited with status {result.returncode}."
        return {
            "available": False,
            "command": command_key,
            "error": error[:500],
            "stdout": result.stdout[:12000],
            "stderr": stderr[:1000],
            "returncode": result.returncode,
        }

    return {
        "available": True,
        "command": command_key,
        "stdout": result.stdout[:12000],
        "stderr": stderr[:1000],
        "returncode": result.returncode,
    }
