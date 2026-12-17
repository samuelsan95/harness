import asyncio
import json
import os
from typing import Any

from anthropic import Anthropic
from anthropic.types import MessageParam, ToolParam
from prompt_toolkit import PromptSession
from prompt_toolkit.history import InMemoryHistory
from rich.console import Console
from rich.markdown import Markdown

from permissions import classify_permission, ask_user_permission, PermissionPolicy, POLICIES

console = Console()
client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

MODEL = "claude-haiku-5-5"
SYSTEM_PROMPT = (
    "Eres un asistente útil y servicial que responde a las preguntas "
    "de los usuarios de manera clara y concisa."
)

# Contadores acumulados de tokens de toda la sesión
total_input_tokens = 0
total_output_tokens = 0

tools: list[ToolParam] = [
    {
        "name": "bash",
        "description": (
            "Ejecuta un comando de shell en el sistema operativo y devuelve stdout, "
            "stderr y el código de salida. Úsalo para inspeccionar el entorno, "
            "ejecutar scripts o comandos del sistema."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "description": "Comando de shell a ejecutar.",
                },
                "timeout": {
                    "type": "integer",
                    "description": "Tiempo máximo de espera en segundos (por defecto 30).",
                },
            },
            "required": ["command"],
        },
    },
    {
        "name": "readFile",
        "description": (
            "Lee el contenido de un archivo de texto en disco. "
            "Devuelve el texto del archivo o un error si no existe o no es legible."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Ruta relativa o absoluta al archivo a leer.",
                },
                "max_chars": {
                    "type": "integer",
                    "description": "Límite máximo de caracteres a devolver (opcional).",
                },
            },
            "required": ["path"],
        },
    },
    {
        "name": "writeFile",
        "description": (
            "Escribe o sobrescribe contenido de texto en un archivo, creando "
            "directorios intermedios si no existen."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Ruta del archivo de destino.",
                },
                "content": {
                    "type": "string",
                    "description": "Contenido completo que se escribirá en el archivo.",
                },
            },
            "required": ["path", "content"],
        },
    },
]


def execute_tool(name: str, tool_input: dict[str, Any]) -> str:
    """Ejecuta una herramienta registrada respetando la capa de permisos."""
    policy = classify_permission(name, tool_input)

    if policy == PermissionPolicy.DENY:
        return json.dumps({"error": f"La herramienta '{name}' está bloqueada por política."})

    if policy == PermissionPolicy.ASK:
        decision = ask_user_permission(name, tool_input)
        if decision == "deny":
            return json.dumps({
                "denied": True,
                "reason": "El usuario rechazó la ejecución de la herramienta.",
            })
        if decision == "allow_session":
            POLICIES[name] = PermissionPolicy.ALLOW

    if name == 'bash':
        return json.dumps({"output": f"Ejecutando comando: {tool_input.get('command')}"})
    elif name == 'readFile':
        path = tool_input.get('path')
        max_chars = tool_input.get('max_chars', None)
        try:
            with open(path, 'r') as f:
                content = f.read()
                if max_chars is not None:
                    content = content[:max_chars]
                return json.dumps({"content": content})
        except Exception as e:
            return json.dumps({"error": str(e)})
    elif name == 'writeFile':
        path = tool_input.get('path')
        content = tool_input.get('content', '')
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w') as f:
                f.write(content)
            return json.dumps({"status": "success"})
        except Exception as e:
            return json.dumps({"error": str(e)})

    return json.dumps({"error": f"Herramienta no implementada: {name}", "input": tool_input})


def print_usage() -> None:
    """Muestra los tokens consumidos en la sesión hasta el momento."""
    total = total_input_tokens + total_output_tokens
    console.print(
        f"[dim]Tokens sesión -> entrada: {total_input_tokens}, "
        f"salida: {total_output_tokens}, total: {total}[/dim]"
    )


def agent_loop(messages: list[MessageParam]) -> list[MessageParam]:
    global total_input_tokens, total_output_tokens

    while True:
        resp = client.messages.create(
            model=MODEL,
            max_tokens=8192,
            system=SYSTEM_PROMPT,
            tools=tools,
            messages=messages,
        )

        # Acumular el uso de tokens de esta llamada
        total_input_tokens += resp.usage.input_tokens
        total_output_tokens += resp.usage.output_tokens

        messages.append({"role": "assistant", "content": resp.content})
        tool_results: list[dict[str, Any]] = []

        for block in resp.content:
            if block.type == "text":
                console.print(Markdown(block.text))
            elif block.type == "tool_use":
                console.print(f"[bold blue]Herramienta:[/bold blue] {block.name} - {block.input}")
                output = execute_tool(block.name, block.input)
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": output,
                    }
                )
            else:
                console.print(f"[bold red]Bloque no gestionado:[/bold red] {block.type}")

        if resp.stop_reason != "tool_use" or not tool_results:
            return messages

        messages.append({"role": "user", "content": tool_results})


async def main() -> None:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        console.print("[bold red]Falta ANTHROPIC_API_KEY en el entorno.[/bold red]")
        return

    messages: list[MessageParam] = []
    session = PromptSession(history=InMemoryHistory())
    console.print("[bold green]Harness listo.[/bold green] Escribe 'salir' para terminar.\n")

    while True:
        try:
            user_input = await session.prompt_async("❯ ")
            cleaned = user_input.strip()
            if not cleaned:
                continue
            if cleaned.lower() in ("salir", "exit"):
                break

            messages.append({"role": "user", "content": cleaned})
            messages = await asyncio.to_thread(agent_loop, messages)
            print_usage()

        except (KeyboardInterrupt, EOFError):
            break

    print_usage()


if __name__ == "__main__":
    asyncio.run(main())
