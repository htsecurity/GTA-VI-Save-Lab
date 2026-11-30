# GTA VI Save Lab

**Español** · [English](README.md)

Editor de escritorio gratuito para guardados **descifrados** del modo historia de GTA VI. Abre la partida y sube el dinero hasta lo que el juego te deja gastar, completa partes de la lista del 100 %, desbloquea trucos, ajusta a Jason y a Lucía y consulta todas las estadísticas. Save Lab funciona en tu ordenador y nunca cambia el archivo que abres: cada edición va a un archivo nuevo, y los valores escritos se vuelven a leer y se comprueban. No hay que instalar nada más: la aplicación lleva su propio Python y el motor de edición de Save Garage 1.36.2. Licencia GPL-3.0.

![GTA VI Save Lab con una partida abierta en la pestaña Resumen](docs/screenshots/overview.png)

Para organizar, verificar y exportar copias de PS5, visita [HTransferPS5](https://github.com/htsecurity/HTransferPS5). Si te resulta útil, puedes darle una estrella en GitHub.

## Descarga

Descarga el archivo para tu ordenador desde la [última versión](https://github.com/htsecurity/GTA-VI-Save-Lab/releases/latest).

| Ordenador | Archivo | Estado |
| --- | --- | --- |
| macOS, Apple Silicon | `…-mac-arm64.dmg` | Compatible |
| macOS, Intel | `…-mac-x64.dmg` | Beta |
| Windows, 64 bits | `…-win-x64-setup.exe` (instalador) o `…-win-x64-portable.exe` (sin instalar) | Beta |
| Linux, 64 bits | `….AppImage` | Beta |
| Línea de comandos, cualquier sistema con Python 3.10+ | `GTA-VI-Save-Lab-cli-portable.zip` | Ver [Línea de comandos](#línea-de-comandos) |

**Compatible** significa probado a mano en un Mac con Apple Silicon. Las versiones **beta** se compilan automáticamente en CI para cada sistema, donde las aplicaciones de Windows y Linux sin empaquetar pasan además una prueba de arranque automática; los instaladores descargables y el AppImage no se arrancan allí, y nadie ha probado aún a mano ninguna versión beta. [Avísanos de cualquier problema](https://github.com/htsecurity/GTA-VI-Save-Lab/issues).

Las versiones no llevan firma de pago (la aplicación de macOS tiene firma ad hoc y no está notarizada; los archivos de Windows no están firmados), así que el sistema te avisará la primera vez que las abras.

### Primera apertura

**macOS**

1. Abre el `.dmg` y arrastra **GTA VI Save Lab** a **Aplicaciones**.
2. Ábrela desde Aplicaciones. macOS bloquea la primera apertura porque la aplicación no está notarizada. Cierra el aviso.
3. Ve a **Ajustes del Sistema → Privacidad y seguridad**, baja hasta el mensaje sobre GTA VI Save Lab, pulsa **Abrir igualmente** y confirma. A partir de ahí se abre con normalidad.

Desde macOS 15, clic derecho → **Abrir** ya no sirve para saltarse este control; usa **Abrir igualmente**.

**Windows**

Ejecuta el instalador (`-setup.exe`) o el `.exe` portable. Si SmartScreen muestra «Windows protegió su PC», pulsa **Más información → Ejecutar de todas formas**.

**Linux**

```sh
chmod +x GTA-VI-Save-Lab-*.AppImage
./GTA-VI-Save-Lab-*.AppImage
```

El AppImage necesita FUSE 2 (`libfuse.so.2`), que Ubuntu 22.04 y posteriores no instalan por defecto. Si no se abre y dice «AppImages require FUSE to run», instálalo una vez con `sudo apt install libfuse2t64` en Ubuntu 24.04 y posteriores, o `sudo apt install libfuse2` en Ubuntu 22.04. Instala `libfuse2`, no el paquete `fuse`, que entra en conflicto con fuse3. Para ejecutarlo sin instalar nada, descomprímelo con `./GTA-VI-Save-Lab-*.AppImage --appimage-extract` y arranca `./squashfs-root/AppRun`.

Donde los espacios de nombres de usuario sin privilegios están restringidos (Ubuntu 24.04 y posteriores los restringen mediante AppArmor), el AppImage arranca con el aislamiento (sandbox) de Chromium desactivado. Son limitaciones conocidas de la beta; [avísanos de cualquier problema en Issues](https://github.com/htsecurity/GTA-VI-Save-Lab/issues).

## Uso de la aplicación

1. Pulsa **Abrir partida** (o arrastra el archivo a la pantalla de apertura) y elige el **archivo JSAV de historia descifrado**. Los contenedores `sdimg_…` cifrados, los archivos ASAV sin descodificar y cualquier otro archivo se rechazan con «Esto no es una partida de historia de GTA VI descifrada», y no se ofrece nada que editar.
2. Prepara tus cambios en las pestañas que se describen abajo. Todavía no se escribe nada.
3. Pulsa **Guardar copia editada** y elige un nombre de archivo **nuevo**. Save Lab rechaza un nombre que ya existe, el archivo que abriste o una carpeta en la que no puede escribir, y en esos casos no escribe nada.

La interfaz está en inglés y en español. Sigue el idioma del sistema (inglés para cualquier otro idioma), y el menú de idioma de arriba a la derecha recuerda tu elección.

Si el motor no puede leer una parte de la partida, algo habitual al principio de la historia, solo esa sección muestra «No disponible para esta partida»; todo lo demás sigue funcionando.

### Probado y Experimental

Cada edición lleva una etiqueta:

- **Probado**: visto funcionando en el juego, o confirmado en las notas de Save Garage 1.36.2: la columna Status de [What you can change](https://github.com/NotHGM/save-garage/blob/v1.36.2/README.md#what-you-can-change) en su README y las notas que la siguen. Según ellas, el dinero (sin los montones extra), las estadísticas con nombre (salvo las distancias y los porcentajes de historia y estilos) y las cuatro barras de capacidad se probaron en una PS5, y las membresías de gimnasio, los descubrimientos del mapa, la meditación y el perista se confirmaron en el juego.
- **Experimental**: aún sin confirmar en el juego. Ten a mano tu copia de seguridad.

Un control que cambia varias cosas lleva la etiqueta de su parte más arriesgada. Por ejemplo, **Maximizar atributos de los dos** es Experimental porque también sube niveles y habilidades, aunque las barras de capacidad que llena están probadas por separado.

### Las pestañas

| Pestaña | Qué hace | Etiqueta |
| --- | --- | --- |
| **Resumen** | Trucos desbloqueados, progreso, saldos encontrados, salud, tamaño del archivo, SHA-256 y versión del motor. Solo lectura. | — |
| **Dinero** | La cuenta del banco, los ahorros familiares y el efectivo de cada personaje. Escribe un valor o pulsa **Al máximo** / **Todo al máximo**; el máximo es lo que el juego te deja gastar. Un saldo de 0 no se guarda en la partida, así que no aparece: consigue algo de dinero en el juego, guarda y vuelve a abrir la partida. | Probado |
| | **Permitir montones extra por encima del límite gastable**: deja que el banco supere el máximo gastable con los montones de dinero extra de Save Garage. Desactivado por defecto. | Experimental |
| **Trucos** | Desbloquea los 61 trucos que conoce el motor o marca los que quieras. **Usar trucos antes de terminar la historia** activa la marca que el juego pone normalmente tras el final. Usar un truco en el juego desactiva el guardado y los trofeos durante esa sesión. Super Jump aún no tiene identificador de desbloqueo. | Experimental hasta confirmarlo en el juego |
| **Personajes** | Barras de capacidad, niveles, habilidad más baja y perfil criminal de Jason y Lucía. Ediciones: **Maximizar atributos de los dos** (llena las cuatro barras de capacidad y sube niveles, habilidades y el medidor especial), perfil criminal (de −100 a 0,25; Limpio es 0), salud del personaje activo y **Llenar blindaje** (rellena el blindaje y pone el chaleco que cada personaje ya tenga). | Experimental. Las cuatro barras de capacidad por separado están probadas, pero el interruptor también sube niveles y habilidades. |
| **Progreso** | El porcentaje del 100 % ahora y después de lo que elijas, calculado sobre una copia en memoria. Marca las partes que quieras completar; **Elegir las partes probadas** marca solo las probadas. | Probado: Gimnasios, Descubrimientos, Actividades (meditación) y Perista. Experimental: Compendio, Desafíos, Atracos, Otras actividades, Canastas, Vehículos y Coleccionables. |
| **Estadísticas** | Busca y consulta todas las estadísticas de la partida. Para editar valores hay que activar **Avanzado: editar estadísticas en bruto**. Las notas de Save Garage confirman en una PS5 las estadísticas con nombre, salvo las distancias y los porcentajes de historia y estilos. | Experimental (edición en bruto) |
| **Acerca de** | Créditos, licencia y los avisos de abajo. | — |

| Dinero | Progreso |
| --- | --- |
| ![Pestaña Dinero con cuatro saldos y su máximo gastable](docs/screenshots/es-money.png) | ![Pestaña Progreso con las partes probadas elegidas](docs/screenshots/completion.png) |
| **Trucos** | **Personajes** |
| ![Pestaña Trucos con tres de 61 trucos desbloqueados](docs/screenshots/cheats.png) | ![Pestaña Personajes con las barras de capacidad y los niveles de Lucía y Jason](docs/screenshots/characters.png) |

Las capturas usan datos inventados; salvo la de Dinero, muestran la interfaz en inglés. La aplicación también sigue el tema oscuro del sistema ([captura](docs/screenshots/overview-dark.png)).

## Obtener una partida descifrada

Save Lab abre un archivo de historia descifrado. No se conecta a una PS5 ni a ningún servicio de partidas.

Conserva el respaldo de tu partida y obtén una copia descifrada de la ranura manual que quieres editar. La documentación de [GarlicTransfer](https://github.com/earthonion/GarlicTransfer) explica la descarga y el descifrado de guardados de PS5, y [HTransferPS5](https://github.com/htsecurity/HTransferPS5) te ayuda a organizarlos, verificarlos y exportarlos. El archivo interno de historia suele llamarse `SARC0004` o similar y empieza por `JSAV`. El contenedor `sdimg_…` se usa para la transferencia en la consola.

## Cargar la copia en PS5

Conserva tus archivos de transferencia y el contenedor original. En el editor de la herramienta de transferencia, abre una copia de la misma ranura, reemplaza solo el archivo interno JSAV y vuelve a cifrarla para la cuenta de destino. Luego sigue la guía de envío de [HTransferPS5](https://github.com/htsecurity/HTransferPS5) o del [GarlicTransfer original](https://github.com/earthonion/GarlicTransfer). En el juego elige **Cargar partida** y selecciona manualmente la ranura editada para comprobar los cambios.

Si Save Lab se niega a guardar, elige un nombre nuevo en una carpeta local de un sistema de archivos con enlaces físicos, como APFS, NTFS o ext4. Si falla la validación, conserva el original y prueba con otra copia recién descifrada.

## Línea de comandos

El editor portable de línea de comandos (`GTA-VI-Save-Lab-cli-portable.zip` en cada versión) funciona en Windows, Linux y macOS con Python 3.10 o posterior. Incluye el motor de Save Garage 1.36.2, así que no hay que descargar nada más. Cubre trucos, atributos, perfiles criminales, salud y blindaje; el dinero, el progreso y las estadísticas están en la aplicación de escritorio.

Abre una terminal en la carpeta descomprimida. En **Windows**, usa `py -3` donde aparezca `python3`.

```sh
python3 save_lab.py --help
python3 save_lab.py edit --help
```

La ayuda y los mensajes salen en inglés por defecto. Añade `--lang es` para verlos en español; la opción funciona antes o después de `inspect` o `edit`. Las opciones y las claves JSON son las mismas en los dos idiomas. Los nombres de trucos, los requisitos y los detalles de error del motor, de Python o del sistema operativo conservan su redacción original.

```sh
python3 save_lab.py --lang es --help
```

### Inspeccionar una partida

```sh
python3 save_lab.py --lang es inspect "./SARC0004" --list-cheats
```

El informe JSON tiene estas secciones: `sha256` y `bytes` (la huella y el tamaño del archivo), `players` (la puntuación de perfil criminal y las habilidades de cada personaje), `capacities` (capacidades), `levels` (niveles), `world` (la hora del día, la salud actual y el blindaje), `cheats` (trucos), `money` (los saldos y sus máximos), `completion` (el porcentaje del 100 %, las líneas de la lista y qué partes se pueden completar) y `stats` (cuántas estadísticas se pueden editar). Una sección que el motor no puede leer en esa partida muestra `"available": false`, y el resto del informe sigue funcionando. `--list-cheats` añade nombres, identificadores y requisitos. Si el informe contiene la huella de tu partida, guárdalo junto a tus copias.

### Desbloquear trucos

```sh
python3 save_lab.py --lang es edit "./SARC0004" --output "./SARC0004-trucos" --unlock-cheats
python3 save_lab.py --lang es edit "./SARC0004" --output "./SARC0004-elegidos" --cheat "Body Armor" --cheat "Infinite Ammo"
```

Para cada truco elegido, el editor completa su reto y activa su marca en las listas de desbloqueo de la partida. Según las notas de Save Garage, con eso basta tras el final de la historia; aún no lo hemos confirmado en el juego. Para probar trucos antes del final, `--allow-before-ending` activa también la marca que habilita las funciones posteriores a la historia. Puede que otros menús aparezcan antes de tiempo. [Implementación de listas y contadores en Save Garage](https://github.com/NotHGM/save-garage/commit/bf085451fc18fe4a1ddf85bbf7cb302ebdc52baf)

El motor reconoce 61 trucos. Su catálogo actual no tiene identificador de desbloqueo para **Super Jump**. Tras cargar la ranura, revisa **Progreso → Trucos**. Usar un truco en el juego desactiva el guardado y los trofeos durante esa sesión. [Notas de versión de Save Garage](https://github.com/NotHGM/save-garage/releases/tag/v1.36.0)

### Atributos y perfiles criminales

```sh
python3 save_lab.py --lang es edit "./SARC0004" --output "./SARC0004-atributos" --max-attributes --full-armour --health 250 --jason-profile 0 --lucia-profile 0
```

| Opción | Efecto |
| --- | --- |
| `--max-attributes` | Pone las cuatro capacidades a 100, la fuerza al nivel 5, el cardio y la concentración al nivel 4, el medidor especial al máximo y las habilidades editables a 99 para los dos personajes. La aplicación y el informe JSON cuentan los niveles desde 0, así que aparecen como 4/4 y 3/3. |
| `--health 250` | Fija la salud actual del personaje activo al cargar la ranura. |
| `--full-armour` | Rellena el blindaje y equipa un chaleco disponible del inventario de cada personaje. |
| `--jason-profile` / `--lucia-profile` | Fija la puntuación de perfil criminal de cada personaje. El motor acepta valores de `-100` a `0.25`. |

`0` es la puntuación limpia y un punto de partida para comprobar la valoración **Profesional** (Professional). Cuanto más negativa es la puntuación, más sube el perfil criminal. El motor aún no ha confirmado los umbrales exactos de **Profesional** (Professional), **Curtido** (Hardened), **Violento** (Violent), **Psicópata** (Psycho) e **Irredimible** (Irredeemable), y las etiquetas pueden variar según el idioma del juego. Para reproducir una valoración como **Violento** (Violent), ejecuta `inspect` sobre otra partida tuya con esa valoración, anota `players.jason.profile` o `players.lucia.profile`, aplica la puntuación al mismo personaje en una copia de prueba y comprueba la valoración en el juego. [Documentación de Save Garage](https://github.com/NotHGM/save-garage) · [Referencia del editor de NinjaSaves](https://ninjasaves.com/cheats/grand-theft-auto-vi-ppsa38500)

### Configuración reutilizable

Copia el [ejemplo de atributos](examples/max-attributes.json) o el [ejemplo de un truco](examples/one-cheat.json) y quita las claves de los cambios que no quieras. El ejemplo de atributos también lleva `"unlock_cheats": true`, que desbloquea los 61 trucos (Experimental); quita esa línea si solo quieres los atributos, el blindaje, la salud y los perfiles criminales. Las opciones de la línea de comandos tienen prioridad sobre los ajustes del JSON.

```sh
python3 save_lab.py --lang es edit "./SARC0004" --output "./SARC0004-nuevo" --config "./examples/max-attributes.json"
```

Mantén las comillas si una ruta tiene espacios. La salida debe ser un nombre de archivo nuevo: el editor nunca sobrescribe un archivo.

## Desarrollo

Consulta [RUN.md](RUN.md) para ejecutar la aplicación desde el código y [CONTRIBUTING.md](CONTRIBUTING.md) para las pruebas y las normas (ambos en inglés). Los cambios de cada versión están en [CHANGELOG.md](CHANGELOG.md). Las pruebas públicas solo usan datos inventados.

## Créditos

Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)

GTA VI Save Lab es una versión modificada de Save Garage, no la oficial, y NotHGM no la hace, revisa, mantiene ni respalda. El motor de edición es Save Garage v1.36.2, incluido sin cambios junto con su [NOTICE](vendor/save-garage/NOTICE), sus [créditos](vendor/save-garage/CREDITS.md) y su [procedencia](vendor/save-garage/UPSTREAM.md). Save Garage parte de gta6-save-editor de CoreyLyu76 (el editor de dinero), y su lista de 61 trucos procede de GTA-VI-61-CheatCodes-Unlocker de EizoVoid.

Licencia GNU GPL v3 con los términos adicionales de Save Garage; consulta [LICENSE](LICENSE) y [NOTICE](vendor/save-garage/NOTICE).

## Avisos

- GTA VI Save Lab no está afiliado a Sony Interactive Entertainment, Rockstar Games, GarlicTransfer ni Save Garage.
- Solo modo historia. No uses nunca partidas editadas en línea.
- Haz una copia de seguridad de tus partidas antes de editar. Save Lab nunca sobrescribe un archivo, pero una partida editada puede comportarse de forma inesperada en el juego, sobre todo tras ediciones experimentales.
- Software libre bajo la GPL-3.0, sin ninguna garantía.
