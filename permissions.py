from enum import Enum
from pathlib import Path
from typing import Any
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.text import Text

console = Console()

class PermissionPolicy(str, Enum):
    ALLOW = "allow"
    ASK = "ask"
    DENY = "deny"


POLICIES: dict[str, PermissionPolicy] = {
    "readFile": PermissionPolicy.ALLOW,
    "writeFile": PermissionPolicy.ASK,
    "bash": PermissionPolicy.ASK,
}

DANGEROUS_BASH_PATTERNS = (
    "rm -rf",
    "sudo ",
    "shutdown",
    "reboot",
    "mkfs",
    "dd if=",
    ":(){",
    "> /dev/",
)


def classify_permission(name: str, tool_input: dict[str, Any]) -> PermissionPolicy:
    policy = POLICIES.get(name, PermissionPolicy.ASK)

    if name == "bash":
        cmd = str(tool_input.get("command", "")).lower()
        if any(pat in cmd for pat in DANGEROUS_BASH_PATTERNS):
            return PermissionPolicy.ASK

    return policy


def ask_user_permission(name: str, tool_input: dict[str, Any]) -> str:
    """Devuelve 'allow_once', 'allow_session' o 'deny'."""
    if name == "bash":
        body = f"[bold yellow]Comando:[/bold yellow] {tool_input.get('command', '')}"
        title = "Permiso requerido: bash"
    elif name == "writeFile":
        path = str(tool_input.get("path", ""))
        content = str(tool_input.get("content", ""))
        exists = Path(path).expanduser().exists()
        estado = "Sobrescribirá un archivo existente" if exists else "Creará un archivo nuevo"
        preview = content[:600] + ("\n... [truncado]" if len(content) > 600 else "")
        console.print(f"[bold cyan]Ruta:[/bold cyan] {path}")
        console.print(Text(estado, style="dim"))
        console.print(Syntax(preview, "text", line_numbers=False))
        body = ""
        title = ""
    else:
        body = Text(str(tool_input), style="cyan")
        title = f"Permiso requerido: {name}"
        if title:
            console.print(Panel(body, title=title, border_style="yellow", pad=(1, 2)))

    
    while True:
        choice = input("¿Permitir? [s]í / [n]o / [a]lways (sesión): ").strip().lower()
        if choice in ("s", "y", "si", "sí"):
            return "allow_once"
        if choice == "a":
            return "allow_session"
        if choice in ("n", "no"):
            return "deny"
        console.print("[red]Respuesta no válida. Usa 's', 'n' o 'a'.[/red]")
