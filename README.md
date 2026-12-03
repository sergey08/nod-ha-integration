# Nod for Home Assistant

<img src="custom_components/nod/brand/logo@2x.png" alt="Nod for Home Assistant" width="180">

**Nod for Home Assistant** brings the [original Nod project by n8n](https://nod.n8n.io/) into Home Assistant. Open Nod through Ingress to chat, schedule tasks and connect model providers and MCP tools.

The integration shows the versions of your installed Nod apps. The apps are based on Nod 0.10.3. Nod Server 1.1.0 starts with Ingress enabled by default.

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

1. **Add the app catalog.** Open the [Nod app catalog](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fsergey08%2Fhomeassistant-addons) and confirm **Add** in Home Assistant. You can also paste `https://github.com/sergey08/homeassistant-addons` in **Settings → Apps → Install app → ⋮ → Repositories**.
2. **Install Nod Server.** In the app store, search for **Nod** to see Server, Browser and Workspace. Open **Nod Server** and select **Install**. Server is enough for chat.
3. **Open the chat.** In **Nod Server → Info**, select **Start → Open Web UI**. With Server 1.0.0, enable `ingress_chat` in **Configuration** first. You can also enable **Show in sidebar** and **Start on boot** there.
4. **Install and configure the Nod integration.** Add the repository in Marketplace or HACS and install **Nod**. Restart Home Assistant if prompted. Go to **Settings → Devices & services → Add integration → Nod** and select the installed server. The integration shows app versions. If the integration already has an entry for this server, updating the integration preserves that entry and its sensors.

### Optional Browser and Workspace

Install **Nod Browser** to browse the web and capture screenshots. Install **Nod Workspace** to run code and generate files. Each app can be enabled separately.

After installing the apps you want, open **Settings → Devices & services → Nod → Configure**. Choose **Activate Nod Browser** or **Activate Nod Workspace** and confirm. Nod detects apps from the same catalog as Server, assigns and stores a separate private key for each worker, starts the component and applies the server configuration. Activation can briefly interrupt the chat and running tasks.

When upgrading from Server 1.0.0 without a saved pairing snapshot, chat starts with your existing data and optional components may need to be restored. When upgrading a worker directly to a version with no visible settings, its old pairing may need to be restored: select that worker again under **Nod → Configure**. The integration can reuse the previous key when Supervisor still retains it. Keep the existing app installed; do not uninstall it as part of this update.

If activation fails, check the message in Home Assistant and retry the relevant activation from **Nod → Configure**. Nod stores a separate pairing key for each worker and reuses it when retrying. If Home Assistant reports a credential conflict or cannot confirm recovery, check the logs and the release notes before changing credentials. Enable **Start on boot** individually on the apps you use.

### Updates and backup

Update the integration through Marketplace or HACS. Manage the apps from **Settings → Apps**. Before updating the apps, check the release notes for the supported version set and create a backup through **Settings → System → Backups**. Keep the original repository and Supervisor app identities when updating an existing installation. If you previously interrupted a coordinated update in integration 1.0.0, check the three app versions and use the backup from that attempt if you need to recover.

### Support and licensing

Report integration issues in the [issue tracker](https://github.com/sergey08/nod-ha-integration/issues). This independent Home Assistant integration is distributed under the [MIT License](LICENSE). [Nod upstream](https://nod.n8n.io/) is a separate project by n8n and retains its [Apache 2.0 license](https://github.com/n8n-io/nod/blob/nod-v0.10.3/LICENSE).

## Español

**Nod para Home Assistant** integra el [proyecto original Nod de n8n](https://nod.n8n.io/) en Home Assistant. Desde Ingress puedes conversar con Nod, programar tareas y conectar proveedores de modelos y herramientas MCP.

La integración muestra las versiones de las aplicaciones Nod instaladas. Las aplicaciones se basan en Nod 0.10.3. Nod Server 1.1.0 arranca con Ingress activado de forma predeterminada.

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

1. **Añade el catálogo de aplicaciones.** Abre el [catálogo de Nod](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fsergey08%2Fhomeassistant-addons) y confirma **Añadir** en Home Assistant. También puedes pegar `https://github.com/sergey08/homeassistant-addons` en **Configuración → Aplicaciones → Instalar aplicación → ⋮ → Repositorios**.
2. **Instala Nod Server.** En la tienda de aplicaciones, busca **Nod** para ver Server, Browser y Workspace. Abre **Nod Server** y pulsa **Instalar**. Para el chat basta con Server.
3. **Abre el chat.** En **Nod Server → Información**, pulsa **Iniciar → Abrir interfaz web**. Si usas Server 1.0.0, activa primero `ingress_chat` en **Configuración**. Allí también puedes activar **Mostrar en la barra lateral** e **Iniciar en el arranque**.
4. **Instala y configura la integración Nod.** Añade el repositorio en Marketplace o HACS e instala **Nod**. Reinicia Home Assistant si te lo solicita. Ve a **Configuración → Dispositivos y servicios → Añadir integración → Nod** y selecciona el servidor instalado. La integración muestra las versiones de las aplicaciones. Si ya tienes una entrada de Nod para ese servidor, al actualizar la integración se conservan la entrada y sus sensores.

### Browser y Workspace opcionales

Instala **Nod Browser** para que Nod navegue por la web y haga capturas. Instala **Nod Workspace** para ejecutar código y generar archivos. Puedes activar cada aplicación por separado.

Después de instalar las aplicaciones que quieras usar, abre **Configuración → Dispositivos y servicios → Nod → Configurar**. Elige **Activar Nod Browser** o **Activar Nod Workspace** y confirma. Nod detecta las aplicaciones del mismo catálogo que Server, asigna y conserva una clave privada distinta para cada componente, arranca el componente y aplica la configuración del servidor. La activación puede interrumpir brevemente el chat y las tareas activas.

Al actualizar Server desde 1.0.0 sin una instantánea de emparejamiento, el chat arranca con los datos existentes y puede ser necesario recuperar los componentes opcionales. Si actualizas directamente un componente a una versión sin opciones visibles, puede ser necesario recuperar el emparejamiento: selecciónalo de nuevo en **Nod → Configurar**. La integración puede reutilizar la clave anterior si Supervisor aún la conserva. Mantén instalada la aplicación existente; no la desinstales durante la actualización.

Si falla la activación, consulta el mensaje de Home Assistant y vuelve a intentar la activación correspondiente desde **Nod → Configurar**. Nod guarda una clave de emparejamiento independiente para cada componente y la reutiliza al reintentar. Si Home Assistant informa de un conflicto de credenciales o no puede confirmar la recuperación, revisa los registros y las notas de la versión antes de modificar las credenciales. Activa **Iniciar en el arranque** en cada aplicación que uses.

### Actualizaciones y copias de seguridad

Actualiza la integración desde Marketplace o HACS. Gestiona las aplicaciones desde **Configuración → Aplicaciones**. Antes de actualizarlas, consulta las notas de la versión para identificar el conjunto compatible y haz una copia en **Configuración → Sistema → Copias de seguridad**. Conserva el repositorio original y las aplicaciones instaladas en Supervisor al actualizar. Si quedó interrumpida una actualización coordinada de la integración 1.0.0, comprueba la versión de las tres aplicaciones y usa la copia de aquel intento si necesitas recuperar la instalación.

### Soporte y licencias

Comunica los problemas de la integración en el [registro de incidencias](https://github.com/sergey08/nod-ha-integration/issues). Esta integración independiente para Home Assistant se distribuye bajo la [licencia MIT](LICENSE). [El proyecto original Nod](https://nod.n8n.io/) es un proyecto independiente de n8n y conserva su [licencia Apache 2.0](https://github.com/n8n-io/nod/blob/nod-v0.10.3/LICENSE).
