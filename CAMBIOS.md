# Registro de cambios — Práctica xv6 (ASO)

- **2026-12-13 10:50** — **Ejercicio 1 (`dup2`)**: Adaptado `case REDIR:` en `xv6-trabajo/user/sh.c` para abrir el fichero antes de cerrar `rcmd->fd` y redirigirlo usando `dup2(fd, rcmd->fd)` + `close(fd)` (comprobando errores de `open` y `dup2`).
