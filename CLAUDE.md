# Codex en este proyecto

El servidor MCP `codex` no funciona (la versión 0.177.4 ya no tiene `codex mcp-server`). Usar Codex desde Bash, con el modelo Luna y todos los permisos:

```bash
codex exec -m gpt-6-luna --dangerously-bypass-approvals-and-sandbox "<tarea>"
```

- Modelo: `gpt-6-luna` (Luna).
- Permisos: `--dangerously-bypass-approvals-and-sandbox` (sin aprobaciones ni sandbox).
- Para revisar código: `codex review -c model=gpt-6-luna`.
