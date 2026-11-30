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

If Nod already runs on this Home Assistant instance, keep your apps and their settings and go to step 4.

1. **Add the app catalog.** Open the [Nod app catalog](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fsergey08%2Fhomeassistant-addons%23feat%2Fnod-home-assistant) and confirm **Add** in Home Assistant. You can also paste `https://github.com/sergey08/homeassistant-addons#feat/nod-home-assistant` in **Settings → Apps → Install app → ⋮ → Repositories**.
2. **Install Nod Server.** In the app store, search for **Nod** to see Server, Browser and Workspace. Open **Nod Server** and select **Install**. Server is enough for chat.
3. **Open the chat.** Under **Nod Server → Configuration**, turn on `ingress_chat`, leave the optional private HTTPS port unassigned, and save. In **Info**, select **Start → Open Web UI**. You can also enable **Show in sidebar** and **Start on boot** there.
4. **Install and configure the Nod integration.** Add the repository in Marketplace or HACS and install **Nod**. Restart Home Assistant if prompted. Go to **Settings → Devices & services → Add integration → Nod** and select the installed server. The integration shows app versions. If the integration already has an entry for this server, updating the integration preserves that entry and its sensors.

### Optional Browser and Workspace

Install **Nod Browser** to browse the web and capture screenshots. Install **Nod Workspace** to run code and generate files. Each app can be enabled separately.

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

Si Nod ya funciona en este Home Assistant, conserva tus aplicaciones y sus ajustes y pasa al paso 4.

1. **Añade el catálogo de aplicaciones.** Abre el [catálogo de Nod](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fsergey08%2Fhomeassistant-addons%23feat%2Fnod-home-assistant) y confirma **Añadir** en Home Assistant. También puedes pegar `https://github.com/sergey08/homeassistant-addons#feat/nod-home-assistant` en **Configuración → Aplicaciones → Instalar aplicación → ⋮ → Repositorios**.
2. **Instala Nod Server.** En la tienda de aplicaciones, busca **Nod** para ver Server, Browser y Workspace. Abre **Nod Server** y pulsa **Instalar**. Para el chat basta con Server.
3. **Abre el chat.** En **Nod Server → Configuración**, activa `ingress_chat`, deja sin asignar el puerto HTTPS privado opcional y guarda. En **Información**, pulsa **Iniciar → Abrir interfaz web**. Allí también puedes activar **Mostrar en la barra lateral** e **Iniciar en el arranque**.
4. **Instala y configura la integración Nod.** Añade el repositorio en Marketplace o HACS e instala **Nod**. Reinicia Home Assistant si te lo solicita. Ve a **Configuración → Dispositivos y servicios → Añadir integración → Nod** y selecciona el servidor instalado. La integración muestra las versiones de las aplicaciones. Si ya tienes una entrada de Nod para ese servidor, al actualizar la integración se conservan la entrada y sus sensores.

### Browser y Workspace opcionales

Instala **Nod Browser** para que Nod navegue por la web y haga capturas. Instala **Nod Workspace** para ejecutar código y generar archivos. Puedes activar cada aplicación por separado.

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
