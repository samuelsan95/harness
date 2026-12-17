# Harness

Un agente de consola minimalista construido sobre la API de Anthropic (Claude), con un **agentic loop** de tool-calling y una **capa de permisos** que decide qué herramientas pueden ejecutarse automáticamente, cuáles requieren confirmación del usuario y cuáles están bloqueadas.

## Características

- 💬 **Chat interactivo** en terminal con `prompt_toolkit` (historial de sesión, salida formateada con `rich` y renderizado Markdown de las respuestas).
- 🔁 **Bucle agéntico completo**: el modelo puede encadenar llamadas a herramientas hasta que termina la respuesta.
- 🛠️ **Herramientas integradas**:
  - `readFile` — lee un archivo de texto (con límite opcional de caracteres).
  - `writeFile` — escribe/sobrescribe un archivo, creando directorios si hacen falta.
  - `bash` — ejecuta comandos de shell *(actualmente devuelve una salida simulada, ver Limitaciones)*.
- 🔐 **Capa de permisos** (`permissions.py`):
  - Políticas por herramienta: `ALLOW` / `ASK` / `DENY`.
  - `readFile` permitido por defecto; `writeFile` y `bash` piden confirmación.
  - Patrones de comandos peligrosos (`rm -rf`, `sudo`, `shutdown`, `dd if=`, etc.) detectados y siempre confirmados.
  - Al confirmar una acción se puede elegir **permitir una vez**, **permitir siempre en la sesión** o **denegar**.
- 📊 **Contador de tokens** por sesión (entrada/salida), mostrado tras cada intercambio.

## Estructura del proyecto

```
harness/
├── main.py            # Bucle principal del agente, herramientas y CLI
├── permissions.py     # Capa de permisos: políticas, clasificación y confirmación
└── requirements.txt   # Dependencias
```

## Requisitos

- Python 3.10+ (probado con 3.12/3.13)
- Una clave de API de Anthropic (`ANTHROPIC_API_KEY`)

## Instalación

```bash
git clone <url-del-repo>
cd harness

python -m venv .venv
source .venv/bin/activate   # macOS/Linux
# .venv\Scripts\activate    # Windows

pip install -r requirements.txt

export ANTHROPIC_API_KEY=***
```

## Uso

```bash
python main.py
```

Escribe tus mensajes en el prompt `❯`. El agente responderá y, si necesita usar una herramienta, te pedirá permiso según su política (`s`í, `n`o, `a`lways). Para salir escribe `salir`, `exit` o pulsa `Ctrl+C` / `Ctrl+D`.

```
❯ lee el fichero requirements.txt
Herramienta: readFile - {'path': 'requirements.txt'}
...
Tokens sesión -> entrada: 1234, salida: 56, total: 1290
```

## Configuración

| Elemento | Dónde | Valor por defecto |
|---|---|---|
| Modelo | `MODEL` en `main.py` | `claude-haiku-5-5` |
| System prompt | `SYSTEM_PROMPT` en `main.py` | Asistente útil y conciso |
| Políticas de permisos | `POLICIES` en `permissions.py` | `readFile: ALLOW`, `writeFile: ASK`, `bash: ASK` |
| Comandos peligrosos | `DANGEROUS_BASH_PATTERNS` en `permissions.py` | `rm -rf`, `sudo`, `shutdown`, `reboot`, `mkfs`, `dd if=`, `:(){`, `> /dev/` |

## Limitaciones conocidas

- La herramienta `bash` aún **no ejecuta comandos reales**: devuelve un mensaje simulado (`Ejecutando comando: ...`). Es un placeholder para la ejecución real.
- El historial de conversación vive solo en memoria: al cerrar el terminal se pierde el contexto.
- La detección de comandos peligrosos es por substring, no un análisis profundo del comando.

## Seguridad

Este proyecto es un ejercicio educativo de un harness de agente con permisos. No lo uses para exponer herramientas realmente peligrosas sin revisar primero la capa de permisos: la lista de patrones es deliberadamente simple y las decisiones `always` se aplican a toda la sesión.

## Licencia

Sin licencia declarada (todos los derechos reservados por defecto).