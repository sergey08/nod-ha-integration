# Changelog

## 1.1.2-beta.1

### English

- Legacy Browser/Workspace migration is no longer recovered in the background: detection only raises a repair issue, and app options, pairing keys and restarts happen only after you confirm the repair flow. A pending migration is kept until you confirm.
- Drop the private hassio fallback and use only the public Supervisor passthrough accessor, so Home Assistant 2026.12 or later is now required.

### Español

- La migración antigua de Browser/Workspace ya no se recupera en segundo plano: la detección solo crea un aviso de reparación, y las opciones de las aplicaciones, las claves de emparejamiento y los reinicios ocurren solo tras confirmar el flujo de reparación. Una migración pendiente se conserva hasta que confirmes.
- Se elimina el fallback privado de hassio y se usa solo el accesor público de Supervisor, por lo que ahora se requiere Home Assistant 2026.12 o posterior.

## 1.1.1

### English

- Simplify new-user setup instructions and remove obsolete Ingress configuration references.
- Refresh the bilingual setup guide for AMD64 and ARM64 app support in Nod 1.4.0. No runtime or permission changes.

### Español

- Simplifica las instrucciones de alta y elimina referencias obsoletas de configuración de Ingress.
- Actualiza la guía bilingüe para las aplicaciones Nod 1.4.0 en AMD64 y ARM64. Sin cambios de ejecución ni permisos.

## 1.1.0

### English

- Align the integration version with Nod Server, Browser and Workspace 1.1.0.
- Detect optional workers and configure independent private keys when activated from Nod settings.
- Support Home Assistant 2026.12 Supervisor transport and recovery after interrupted pairing.
- Legacy worker pairings are recovered automatically where the previous settings remain available. Direct upgrades from 1.0.0 have been tested with simulated Supervisor data; if recovery fails, activate each worker again from Nod settings.

### Español

- Unifica la versión de la integración con Nod Server, Browser y Workspace 1.1.0.
- Detecta los componentes opcionales y configura claves privadas independientes al activarlos desde los ajustes de Nod.
- Admite el transporte de Supervisor de Home Assistant 2026.12 y la recuperación ante un emparejamiento interrumpido.
- Los emparejamientos antiguos se recuperan automáticamente cuando se conservan los ajustes anteriores. La actualización directa desde 1.0.0 se ha probado con datos de Supervisor simulados; si falla la recuperación, activa cada componente de nuevo desde los ajustes de Nod.

## 1.0.3-beta.3

### English

- Fix confirmation of private Browser and Workspace pairing on Home Assistant 2026.11.3. Existing Nod Server pairing options remain available during migration.

### Español

- Corrige la confirmación del emparejamiento privado de Browser y Workspace en Home Assistant 2026.11.3. Las opciones de Nod Server se conservan durante la migración.

## 1.0.3-beta.1

### English

- Detect installed Browser and Workspace apps and configure either component when an administrator confirms activation in Nod settings.
- Store independent credentials and restore the previous settings if Supervisor cannot apply the configuration.

### Español

- Detecta Browser y Workspace instalados y configura cada componente cuando un administrador confirma la activación en los ajustes de Nod.
- Conserva claves independientes y recupera los ajustes previos cuando Supervisor no puede aplicar la configuración.

## 1.0.2

### English

- Use the unified Home Assistant app catalog for installation. App versions remain 1.0.0.

### Español

- Utiliza el catálogo unificado de aplicaciones de Home Assistant para la instalación. Las aplicaciones mantienen la versión 1.0.0.

## 1.0.1

### English

- Adopt an installed Nod Server and report app versions. Manage installation, pairing, startup, backups and updates directly in Home Assistant.
- Keep Browser and Workspace features opt-in in the app settings. The app release stays at `1.0.0`.

### Español

- Adopta un Nod Server instalado y muestra las versiones de las aplicaciones. Gestiona la instalación, el emparejamiento, el arranque, las copias y las actualizaciones desde Home Assistant.
- Browser y Workspace se activan de forma opcional desde las aplicaciones. La versión de las aplicaciones sigue siendo `1.0.0`.

## 1.0.0

### English

Release 1.0.0 of the Home Assistant integration works with Nod upstream 0.10.3. The verified app set is Server `0.1.0-dev.35`, Browser `0.1.0-dev.7` and Workspace `0.1.0-dev.7`.

- Guided setup or adoption of an existing server, with access through Home Assistant Ingress.
- Coordinated app updates with a verified local backup, exact version checks and recovery after an interruption.
- The maintainer confirmed installation and automatic startup on VMware and Lenovo. The isolated Lenovo setup also verified ChatGPT Plus sign-in and Google Docs document creation.

### Español

La versión 1.0.0 de la integración de Home Assistant funciona con Nod upstream 0.10.3. Las versiones verificadas de las aplicaciones son Server `0.1.0-dev.35`, Browser `0.1.0-dev.7` y Workspace `0.1.0-dev.7`.

- Instalación guiada o adopción de un servidor existente, con acceso mediante Ingress de Home Assistant.
- Actualización coordinada de las aplicaciones con copia local verificada, comprobación de versiones exactas y reanudación tras una interrupción.
- El mantenedor confirmó la instalación y el arranque automático en VMware y Lenovo. En el entorno aislado del Lenovo también se verificó el inicio de sesión con ChatGPT Plus y la creación de un documento en Google Docs.
