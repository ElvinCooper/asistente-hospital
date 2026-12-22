# Asistente hospitalario

Backend de demostración. Usar solo datos sintéticos, evitar datos clínicos y mantener las solicitudes de cita como simuladas y pendientes de confirmación.

## Inicio de sesión

Desde el equipo local, ejecutar `ssh dev-services`. En el servidor ejecutar lo siguiente.

```sh
cd /home/elvindev/ia-projects/asistente-hospital
git status --short --branch
command -v git gh tailscale cloudflared docker python3 curl
```

Leer `README.md` para conocer los contratos y las pruebas. Verificar el estado actual de los servicios antes de asumir que las notas fechadas siguen vigentes. Respetar los cambios locales. Nunca incluir archivos PEM, tokens o secretos en commits, exportaciones o respuestas.

## Conectores MCP

Comprobar qué herramientas expone la sesión y confirmar la instancia, el proyecto o la aplicación de destino antes de modificar recursos. La disponibilidad y los permisos pueden variar.

- **n8n**. Consultar flujos, webhooks y ejecuciones del hospital. Comparar el flujo activo con su exportación en `workflows/`. Editar un JSON local no actualiza el flujo desplegado.
- **Supabase**. Consultar PostgreSQL en el esquema `demo_hospital`. Revisar los scripts numerados de `sql/` y las migraciones ya aplicadas antes de ejecutar SQL. Si falta el MCP, consultar las instrucciones del SQL Editor en el README.
- **Meta Developer Tools**. Revisar la aplicación de WhatsApp, la suscripción al webhook y los flujos `hospital-whatsapp-verify.json` y `hospital-whatsapp-inbound.json`. Usar números de prueba y enviar mensajes solo con autorización.

## Herramientas en dev-services

- **Tailscale**. Usar `tailscale status` para revisar la red privada. La base de n8n es `https://dev-services.tail180342.ts.net`.
- **Cloudflare Tunnel**. Usar `cloudflared --version` y `cloudflared tunnel list` si hay credenciales de administración. Revisar `ops/whatsapp_method_proxy.py` al diagnosticar el acceso público de WhatsApp. No exponer el editor de n8n ni los endpoints privados.
- **Git y GitHub CLI**. Revisar `git diff`, `gh auth status` y `gh repo view` para identificar cambios, cuenta y repositorio.
- **Docker**. Usar `docker ps` para identificar servicios y limitar la consulta de logs al problema investigado. Evitar divulgar credenciales o mensajes.
- **Python 3 y curl**. Probar los endpoints privados con datos ficticios. Revisar el destino de cada prueba antes de ejecutarla, pues puede llamar a servicios activos.

## Validación según el cambio

- Webchat y directorio. Revisar `tests/webchat.py`, `tests/webchat_agent.py` y `tests/directory.py`. Ejecutar el script pertinente con `python3` desde la raíz del proyecto.
- Búsqueda híbrida y OmniRoute. Consultar el README, `scripts/build_semantic.py` y `tests/embeddings.sql` antes de regenerar embeddings.
- Al finalizar, indicar qué archivos cambiaron, qué se verificó y si hubo cambios en servicios activos.
