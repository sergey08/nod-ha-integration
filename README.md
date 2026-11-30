# Nod for Home Assistant

<img src="custom_components/nod/brand/logo@2x.png" alt="Nod for Home Assistant" width="180">

**Nod for Home Assistant** brings the [original Nod project by n8n](https://nod.n8n.io/) into Home Assistant. Open Nod through Ingress to chat, schedule tasks and connect model providers and MCP tools.

The integration shows the versions of your installed Nod apps. The supported set is Nod Server, Nod Browser and Nod Workspace `1.0.0`, based on Nod 0.10.3.

<!-- ha-marketplace:exclude-start -->
[![Open in Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=sergey08&repository=nod-ha-integration&category=integration)
<!-- ha-marketplace:exclude-end -->

### Screenshots

![Nod chat in Home Assistant](docs/screenshots/chat.png)

<details>
<summary>Apps and MCP connectors</summary>

![Apps and MCP connectors](docs/screenshots/apps.png)

</details>

<details>
<summary>Messaging channels</summary>

![Messaging channels](docs/screenshots/channels.png)

</details>

<details>
<summary>Model settings</summary>

![Model settings](docs/screenshots/models.png)

</details>

### Requirements and setup

Use Home Assistant OS with Supervisor on an amd64 host. The integration requires Home Assistant 2026.9 or later. Use Marketplace from Home Assistant 2026.11, or HACS on earlier supported versions.

If Nod is already installed, keep your existing apps and settings and go to step 3.

1. In **Settings → Apps → Install app → ⋮ → Repositories**, add `https://github.com/sergey08/homeassistant-addons#feat/nod-home-assistant` yourself. Install **Nod Server**. Install **Nod Browser** or **Nod Workspace** if you want the corresponding optional features. The [app release 1.0.0](https://github.com/sergey08/homeassistant-addons/releases/tag/nod-apps-v1.0.0) identifies the supported app set.
2. In the Server app's **Configuration**, enable `ingress_chat` for chat through Home Assistant Ingress with the standard configuration. Leave the private HTTPS port unassigned. Start Nod Server and select **Open Web UI** from its **Info** tab. Enable **Show in sidebar** if you want quick access.
3. Install or update the **Nod** integration in Marketplace or HACS and restart Home Assistant if prompted. Go to **Settings → Devices & services → Add integration → Nod** and select the installed server. An existing Nod entry keeps its associated apps and version sensors when you update the integration.

### Optional Browser and Workspace

Configure each feature yourself in **Settings → Apps**. To get an internal hostname, take the app ID from its Home Assistant details URL and replace each underscore with a hyphen. Generate a different random key for each worker, using 64 hexadecimal characters. Keep the keys private.

| To enable | In the worker's configuration | In Nod Server's configuration |
| --- | --- | --- |
| Browser | Enable `remote_enabled`. Set `server_host` to the Server hostname and enter the Browser key as `remote_key`. | Enable `browser_enabled`. Set `browser_host` to the Browser hostname and enter the same key as `browser_key`. |
| Workspace code and documents | Enable `remote_enabled` and `command_enabled`. Set `server_host` to the Server hostname and enter the Workspace key as `remote_key`. | Enable `workspace_runtime_enabled`. Set `workspace_host` to the Workspace hostname and enter the same key as `workspace_key`. |

Start the workers you configured, then restart Nod Server to apply the settings. For automatic startup, enable **Start on boot** individually on the apps you use.

### Updates and backup

Update the integration through Marketplace or HACS. Manage the apps from **Settings → Apps**. Before updating the apps, check the release notes for the supported version set and create a backup through **Settings → System → Backups**. Keep the original repository and Supervisor app identities when updating an existing installation. If you previously interrupted a coordinated update in integration 1.0.0, check the three app versions and use the backup from that attempt if you need to recover.

### Support and licensing

Report integration issues in the [issue tracker](https://github.com/sergey08/nod-ha-integration/issues). This independent Home Assistant integration is distributed under the [MIT License](LICENSE). [Nod upstream](https://nod.n8n.io/) is a separate project by n8n and retains its [Apache 2.0 license](https://github.com/n8n-io/nod/blob/nod-v0.10.3/LICENSE).

## Español

**Nod para Home Assistant** integra el [proyecto original Nod de n8n](https://nod.n8n.io/) en Home Assistant. Desde Ingress puedes conversar con Nod, programar tareas y conectar proveedores de modelos y herramientas MCP.

La integración muestra las versiones de las aplicaciones Nod instaladas. El conjunto compatible es Nod Server, Nod Browser y Nod Workspace `1.0.0`, basado en Nod 0.10.3.

<!-- ha-marketplace:exclude-start -->
[![Abrir en Marketplace de Home Assistant](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=sergey08&repository=nod-ha-integration&category=integration)
<!-- ha-marketplace:exclude-end -->

### Capturas

![Chat de Nod en Home Assistant](docs/screenshots/chat.png)

<details>
<summary>Aplicaciones y conectores MCP</summary>

![Aplicaciones y conectores MCP](docs/screenshots/apps.png)

</details>

<details>
<summary>Canales de mensajería</summary>

![Canales de mensajería](docs/screenshots/channels.png)

</details>

<details>
<summary>Configuración de modelos</summary>

![Configuración de modelos](docs/screenshots/models.png)

</details>

### Requisitos e instalación

Usa Home Assistant OS con Supervisor en un equipo amd64. La integración requiere Home Assistant 2026.9 o posterior. Usa Marketplace a partir de Home Assistant 2026.11 o HACS en las versiones compatibles anteriores.

Si ya tienes Nod, conserva las aplicaciones instaladas y su configuración y ve al paso 3.

1. En **Configuración → Aplicaciones → Instalar aplicación → ⋮ → Repositorios**, añade manualmente `https://github.com/sergey08/homeassistant-addons#feat/nod-home-assistant`. Instala **Nod Server**. Instala **Nod Browser** o **Nod Workspace** si quieres usar sus funciones opcionales. La [release 1.0.0 de las aplicaciones](https://github.com/sergey08/homeassistant-addons/releases/tag/nod-apps-v1.0.0) identifica el conjunto compatible.
2. En **Configuración** de la aplicación Server, activa `ingress_chat` para usar el chat mediante Ingress de Home Assistant con la configuración habitual. Deja sin asignar el puerto HTTPS privado. Inicia Nod Server y pulsa **Abrir interfaz web** en la pestaña **Información**. Activa **Mostrar en la barra lateral** si quieres un acceso directo.
3. Instala o actualiza la **integración Nod** desde Marketplace o HACS y reinicia Home Assistant si te lo solicita. Ve a **Configuración → Dispositivos y servicios → Añadir integración → Nod** y selecciona el servidor instalado. Si ya tienes una entrada de Nod, conserva sus aplicaciones asociadas y sus sensores de versión al actualizar la integración.

### Browser y Workspace opcionales

Configura cada función desde **Configuración → Aplicaciones**. Para obtener el nombre de host interno, toma el identificador de la URL de detalles de la aplicación y sustituye cada guion bajo por un guion. Genera una clave aleatoria distinta para cada componente, de 64 caracteres hexadecimales. Guarda las claves en privado.

| Para activar | En la configuración del componente | En la configuración de Nod Server |
| --- | --- | --- |
| Browser | Activa `remote_enabled`. Pon el nombre de host de Server en `server_host` y la clave de Browser en `remote_key`. | Activa `browser_enabled`. Pon el nombre de host de Browser en `browser_host` y la misma clave en `browser_key`. |
| Código y documentos de Workspace | Activa `remote_enabled` y `command_enabled`. Pon el nombre de host de Server en `server_host` y la clave de Workspace en `remote_key`. | Activa `workspace_runtime_enabled`. Pon el nombre de host de Workspace en `workspace_host` y la misma clave en `workspace_key`. |

Inicia los componentes que hayas configurado y después reinicia Nod Server para aplicar sus ajustes. Si quieres que arranquen automáticamente, activa **Iniciar en el arranque** en cada aplicación que uses.

### Actualizaciones y copias de seguridad

Actualiza la integración desde Marketplace o HACS. Gestiona las aplicaciones desde **Configuración → Aplicaciones**. Antes de actualizarlas, consulta las notas de la versión para identificar el conjunto compatible y haz una copia en **Configuración → Sistema → Copias de seguridad**. Conserva el repositorio original y las aplicaciones instaladas en Supervisor al actualizar. Si quedó interrumpida una actualización coordinada de la integración 1.0.0, comprueba la versión de las tres aplicaciones y usa la copia de aquel intento si necesitas recuperar la instalación.

### Soporte y licencias

Comunica los problemas de la integración en el [registro de incidencias](https://github.com/sergey08/nod-ha-integration/issues). Esta integración independiente para Home Assistant se distribuye bajo la [licencia MIT](LICENSE). [El proyecto original Nod](https://nod.n8n.io/) es un proyecto independiente de n8n y conserva su [licencia Apache 2.0](https://github.com/n8n-io/nod/blob/nod-v0.10.3/LICENSE).
