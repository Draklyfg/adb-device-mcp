# Examples

**English** | [简体中文](README.zh-CN.md)

## `mcp-client-config.json`

A ready-to-edit configuration that registers adb-device-mcp with an MCP
client. Most desktop MCP clients accept this `mcpServers` shape: you add
the entry to the client's configuration file, restart the client, and
the server's tools show up next to the client's other tools.

Two things to adjust:

- **`command`** — as written, this assumes `adb-device-mcp` is installed
  and on your PATH (`pip install .` from a checkout puts it there). If
  you run from a source checkout instead, point `command` at the
  virtualenv binary, e.g. `/path/to/adb-device-mcp/.venv/bin/adb-device-mcp`,
  or use `"command": "python", "args": ["-m", "adb_device_mcp"]` with the
  right interpreter.
- **`ADB_PATH`** — the path to your `adb` binary from Android
  platform-tools. If `adb` is already on your PATH you can delete the
  whole `env` block; the server finds it on its own. Keep it when your
  client starts with a minimal environment (GUI apps often do not
  inherit your shell's PATH).

Before connecting a client, check the setup by hand:

```bash
adb devices        # your device or emulator shows up as "device"
adb-device-mcp        # starts and waits on stdio; Ctrl-C to stop
```

The device needs USB debugging enabled (or be an emulator). The first
time a new host connects, the device asks you to allow USB debugging —
that prompt is Android's, and adb-device-mcp cannot and should not bypass
it.
