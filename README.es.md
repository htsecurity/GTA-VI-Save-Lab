# GTA VI Save Lab

**Español** · [English](README.md)

![GTA VI Save Lab: editor gratuito de partidas de historia de GTA VI, con una partida de demostración inventada](docs/images/banner-es.png)

[![Última versión](https://img.shields.io/github/v/release/htsecurity/GTA-VI-Save-Lab?label=versi%C3%B3n)](https://github.com/htsecurity/GTA-VI-Save-Lab/releases/latest)
[![Licencia: GPL-3.0](https://img.shields.io/badge/licencia-GPL--3.0-blue)](LICENSE)

GTA VI Save Lab es una aplicación de escritorio gratuita que edita en tu ordenador partidas **descifradas** del modo historia de GTA VI. Sube el dinero hasta lo que el juego te deja gastar, completa partes de la lista del 100 %, desbloquea trucos, ajusta a Jason y a Lucía y consulta todas las estadísticas. Nunca cambia el archivo que abres: cada edición va a un archivo nuevo, y los valores escritos se vuelven a leer y se comprueban. No hay que instalar nada más: la aplicación lleva su propio Python y el motor de edición de Save Garage 1.36.2.

> [!NOTE]
> **En qué punto está.** Durante el desarrollo, partidas editadas por la misma IA que ha creado Save Lab, con el motor de Save Garage (el que lleva Save Lab dentro, en una versión anterior), se cargaron en nuestra PS5 y funcionaron: el dinero y las partes del 100 %. Los trucos marcados así no aparecieron en el juego, y por eso siguen siendo experimentales. Save Lab 1.0.0 se ha probado de principio a fin con la copia de una partida real en un Mac (abrir, editar, guardar la copia y volver a leerla), pero todavía no se ha cargado en una PS5 una copia guardada por Save Lab 1.0. Debería funcionar igual; aun así, guarda una copia de seguridad de tu partida.

> [!TIP]
> **Apoya el proyecto ⭐** Si GTA VI Save Lab recibe suficiente apoyo (estrellas, compartidos, comentarios), grabaré yo mismo todo el proceso de verdad en mi PS5, paso a paso: descargar la partida, editarla y volver a cargarla para que funcione. Dale una estrella al repositorio y compártelo si quieres ese vídeo.
> 
> **¿Necesitas ayuda?** Si algo no queda claro, pregúntalo en los comentarios del vídeo o [abre una incidencia](https://github.com/htsecurity/GTA-VI-Save-Lab/issues) (nunca adjuntes tu archivo de guardado): intentaré ayudar a todos.

## Vídeos tutoriales

[![Mira el tutorial completo en YouTube: dinero al máximo en GTA VI de PS5 sin jailbreak](https://img.youtube.com/vi/0BGYkJ6Bp5w/maxresdefault.jpg)](https://www.youtube.com/watch?v=0BGYkJ6Bp5w)

- ▶ **Tutorial completo (3,5 min):** [Dinero al MÁXIMO en GTA VI de PS5 sin jailbreak + todos los trucos (experimental)](https://www.youtube.com/watch?v=0BGYkJ6Bp5w)
- ▶ **Short: haz copia de tus partidas de PS5:** [youtube.com/shorts/H-ozB-mRduM](https://youtube.com/shorts/H-ozB-mRduM)
- ▶ **Short: edita una partida de GTA VI:** [youtube.com/shorts/bsTnilVS3yI](https://youtube.com/shorts/bsTnilVS3yI)
- ▶ **Short: carga la partida editada en tu PS5:** [youtube.com/shorts/eB7ZJYU8tnM](https://youtube.com/shorts/eB7ZJYU8tnM)
- ▶ **Resumen de 1 minuto (en inglés):** [GTA VI Save Lab: free editor for GTA VI story saves](https://www.youtube.com/watch?v=5ML4EJAwyK4)

In English: [full tutorial](https://www.youtube.com/watch?v=D-oJakhgjRg). La narración es una voz de IA generada en local; puedes preguntar en los comentarios de los vídeos. Todos los vídeos: [htsecurity en YouTube](https://www.youtube.com/@htsecuritygithub).

## Cómo funciona

![Cómo funciona: descarga la partida con GarlicTransfer, edítala con Save Lab y devuélvela con GarlicTransfer](docs/images/how-it-works-es.png)

1. **Descarga** tu partida de la PS5 a tu ordenador con [GarlicTransfer](https://github.com/earthonion/GarlicTransfer). Mira [Obtener una partida descifrada](#obtener-una-partida-descifrada).
2. **Edítala** en tu ordenador con Save Lab, que escribe una copia nueva ya editada. Mira [Edita tu partida](#edita-tu-partida).
3. **Devuélvela** a la PS5 con GarlicTransfer y carga la ranura en el juego. Mira [Carga la partida editada en tu PS5](#carga-la-partida-editada-en-tu-ps5-paso-a-paso).

GarlicTransfer mueve la partida; Save Lab solo edita el archivo. Save Lab no se conecta a una PS5 ni a ningún servicio de partidas.

## Descarga

Descarga el archivo para tu ordenador desde la [última versión](https://github.com/htsecurity/GTA-VI-Save-Lab/releases/latest).

| Ordenador | Archivo | Estado |
| --- | --- | --- |
| macOS, Apple Silicon | `…-mac-arm64.dmg` | ✅ Compatible |
| macOS, Intel | `…-mac-x64.dmg` | Beta |
| Windows, 64 bits | `…-win-x64-setup.exe` (instalador) o `…-win-x64-portable.exe` (sin instalar) | Beta |
| Linux, 64 bits | `….AppImage` | Beta |
| Línea de comandos, cualquier sistema con Python 3.10+ | `GTA-VI-Save-Lab-cli-portable.zip` | Ver [Línea de comandos](#línea-de-comandos) |

- **Compatible** significa probado a mano en un Mac con Apple Silicon.
- Las versiones **beta** se compilan automáticamente en CI para cada sistema, donde las aplicaciones de Windows y Linux sin empaquetar pasan además una prueba de arranque automática. Los instaladores descargables y el AppImage no se arrancan allí, y nadie ha probado aún a mano ninguna versión beta. [Avísanos de cualquier problema](https://github.com/htsecurity/GTA-VI-Save-Lab/issues).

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

<details>
<summary>El AppImage no se abre («AppImages require FUSE to run»)</summary>

El AppImage necesita FUSE 2 (`libfuse.so.2`), que Ubuntu 22.04 y posteriores no instalan por defecto. Instálalo una vez:

- Ubuntu 24.04 y posteriores: `sudo apt install libfuse2t64`
- Ubuntu 22.04: `sudo apt install libfuse2`

Instala `libfuse2`, no el paquete `fuse`, que entra en conflicto con fuse3. Para ejecutarlo sin instalar nada, descomprímelo con `./GTA-VI-Save-Lab-*.AppImage --appimage-extract` y arranca `./squashfs-root/AppRun`.

Donde los espacios de nombres de usuario sin privilegios están restringidos (Ubuntu 24.04 y posteriores los restringen mediante AppArmor), el AppImage arranca con el aislamiento (sandbox) de Chromium desactivado.

Son limitaciones conocidas de la beta; [avísanos de cualquier problema en Issues](https://github.com/htsecurity/GTA-VI-Save-Lab/issues).

</details>

## Obtener una partida descifrada

Save Lab abre un archivo de historia descifrado. No se conecta a una PS5 ni a ningún servicio de partidas. Para conseguir ese archivo, usa [GarlicTransfer](https://github.com/earthonion/GarlicTransfer), de earthonion. Su README lo resume así: «Upload and Download PS5 saves to a latest firmware console. Without a jailbreak.» (sube y descarga partidas de PS5 a una consola con el último firmware, sin jailbreak). Mueve las partidas con la propia Transferencia de datos de la PS5. Necesita una cuenta de GarlicSaves, y sus funciones Decrypt y Encrypt suben la partida a equipos voluntarios de GarlicSaves.

¿Es tu primera vez con GarlicTransfer? Abre antes de los tres pasos la guía de primera vez que hay justo debajo: explica cómo instalarlo, iniciar sesión, emparejar y descargar.

<details>
<summary><b>Primera vez con GarlicTransfer: instalar, iniciar sesión, emparejar y descargar</b></summary>

**Primero, instala Python (macOS y Linux).** GarlicTransfer usa tu propio Python 3.10 o posterior con los paquetes de su `requirements.txt` (`cryptography` y `psutil`), y su aplicación para macOS no los incluye. Instala antes Python 3.10 o posterior y esos paquetes (mira [el README de GarlicTransfer](https://github.com/earthonion/GarlicTransfer)). Según su configuración de compilación, la versión para Windows lleva su propio Python; no lo hemos probado.

**Instalar GarlicTransfer.** En un Mac, instálalo con [HTransferPS5](https://github.com/htsecurity/HTransferPS5) 0.3.1 o posterior (nuestra aplicación complementaria, explicada más abajo): **Transferencia → Instalar GarlicTransfer** (versión 0.4.5). GarlicTransfer necesita el acceso a la red local de macOS para encontrar la PS5; la descarga oficial para macOS no lo pide, y el instalador de HTransferPS5 añade esa petición a su copia. Cuando macOS pregunte si GarlicTransfer puede buscar dispositivos en redes locales, elige **Permitir**. En Windows y Linux, descarga GarlicTransfer desde [sus versiones](https://github.com/earthonion/GarlicTransfer/releases).

**Crea una cuenta de GarlicSaves** en [garlicsaves.com/register](https://garlicsaves.com/register), la dirección que da el README de GarlicTransfer.

**Iniciar sesión en GarlicSaves** (antes de emparejar). Abre **Settings**, deja marcado **Use remote oracle (no jailbroken console needed)** y pulsa **Authorize this installation**. El navegador abre GarlicSaves: comprueba que el código coincide y apruébalo con tu cuenta de GarlicSaves.

**Emparejar con la PS5.**

1. **Locate PS5** → **Find PlayStations**, y elige tu PS5 como **OFW**.
2. Pulsa **Pair this PS5**.
3. En la PS5: **Ajustes → Sistema → Software del sistema → Transferencia de datos**, y elige **GarlicTransfer Pairing**. Es normal que diga que no se pueden transferir datos; espera a que GarlicTransfer muestre «Paired!».

GarlicTransfer 0.4.5 olvida el emparejamiento al reiniciarse, así que vuelve a emparejar cada vez que lo abras. Desde la versión 0.4.11 lo recuerda.

**Descargar tus partidas.**

1. **PS5 to PC** → **Browse Console Saves**. La PS5 se queda en la pantalla de inicio.
2. Si GarlicTransfer lo pide, mantén pulsado el botón de encendido de la PS5 hasta que pite y suéltalo.
3. Marca **todas** las partidas de GTA VI, no solo la ranura que vas a editar, y pulsa **Download selected**.
4. Al terminar: **Finish and reboot console** → **Continue**.

Los archivos se guardan en `Documents/GarlicTransfer/` (Documentos), en una carpeta para tu consola.

**Haz la copia de la descarga con HTransferPS5.** **Crear copia** → **Elegir carpeta y guardar**, elige la carpeta de tu consola (la que tiene `Saves` y `Transfer-Metadata`) y luego **Verificar** («Integridad verificada»).

Edita una ranura manual, no el guardado automático.

</details>

1. **Descarga** todas las partidas de GTA VI con GarlicTransfer (**PS5 to PC**), no solo la ranura que vas a editar. Copia esta descarga a un lugar seguro, o impórtala en HTransferPS5, antes de cambiar nada.
2. **Descifra:** **Local files** → el contenedor de la **ranura manual** que quieres editar (`sdimg_SAVEDATASARC000N`) → **Decrypt & edit**.
3. **Exporta el archivo de historia:** selecciónalo → **More ▾** → **Export file**. Suele llamarse `SARC0004` o similar y empieza por `JSAV`. Abre ese archivo en Save Lab. El paso de GarlicTransfer a Save Lab aún no se ha grabado de principio a fin; si Save Lab rechaza el archivo, mira [Si algo sale mal](#si-algo-sale-mal).

El contenedor `sdimg_…` se usa para la transferencia en la consola; Save Lab edita el archivo de historia que va dentro.

[HTransferPS5](https://github.com/htsecurity/HTransferPS5) ([versiones](https://github.com/htsecurity/HTransferPS5/releases)) es nuestra aplicación complementaria (estas funciones necesitan la 0.3.1 o posterior). Guarda una biblioteca local de tus partidas de PS5: importa una descarga de GarlicTransfer, la verifica con SHA-256 y exporta copias. Además instala GarlicTransfer 0.4.5 en macOS, y trae guías paso a paso para recibir y enviar, un pequeño editor de historia de GTA VI (necesita Python 3.10+) y Buscar guardados. Está probada a mano en macOS; las versiones de Windows y Linux se compilan en CI. Si te resulta útil, puedes darle una estrella en GitHub.

## Edita tu partida

![Qué puedes editar: dinero, partes del progreso al 100 %, Jason y Lucía, estadísticas y desbloqueo de trucos, cada uno con su etiqueta Probado o Experimental](docs/images/what-you-can-edit-es.png)

1. **Abre.** Pulsa **Abrir partida** (o arrastra el archivo a la pantalla de apertura) y elige el **archivo JSAV de historia descifrado**. Los contenedores `sdimg_…` cifrados, los archivos ASAV sin descodificar y cualquier otro archivo se rechazan con «Esto no es una partida de historia de GTA VI descifrada», y no se ofrece nada que editar. ¿Aún no tienes el archivo? Mira [Obtener una partida descifrada](#obtener-una-partida-descifrada), más arriba.
2. **Elige los cambios** en las pestañas. Todavía no se escribe nada.
3. **Guardar copia editada.** Elige un nombre de archivo **nuevo** (la propuesta es `<tu archivo>-edited`). Save Lab rechaza un nombre que ya existe, el archivo que abriste o una carpeta en la que no puede escribir, y en esos casos no escribe nada. Al terminar te dice «Tu partida original no ha cambiado».

> [!NOTE]
> **Probado** significa visto funcionando en el juego, o confirmado en las notas de Save Garage 1.36.2.
> **Experimental** significa aún sin confirmar en el juego. Ten a mano tu copia de seguridad.

| Dinero | Progreso |
| --- | --- |
| ![Pestaña Dinero con cuatro saldos y su máximo gastable](docs/screenshots/es-money.png) | ![Pestaña Progreso con las partes probadas elegidas](docs/screenshots/completion.png) |
| **Trucos** | **Personajes** |
| ![Pestaña Trucos con tres de 61 trucos desbloqueados](docs/screenshots/cheats.png) | ![Pestaña Personajes con las barras de capacidad y los niveles de Lucía y Jason](docs/screenshots/characters.png) |

Las capturas usan datos inventados; salvo la de Dinero, muestran la interfaz en inglés. La partida se abre en la pestaña Resumen ([captura](docs/screenshots/overview.png)). La aplicación también sigue el tema oscuro del sistema ([captura](docs/screenshots/overview-dark.png)). La interfaz está en inglés y en español: sigue el idioma del sistema (inglés para cualquier otro idioma), y el menú de idioma de arriba a la derecha recuerda tu elección.

Si el motor no puede leer una parte de la partida, algo habitual al principio de la historia, solo esa sección muestra «No disponible para esta partida»; todo lo demás sigue funcionando.

<details>
<summary><b>Qué hace cada pestaña y su etiqueta</b></summary>

| Pestaña | Qué hace | Etiqueta |
| --- | --- | --- |
| **Resumen** | Trucos desbloqueados, progreso, saldos encontrados, salud, tamaño del archivo, SHA-256 y versión del motor. Solo lectura. | — |
| **Dinero** | La cuenta del banco, los ahorros familiares y el efectivo de cada personaje. Escribe un valor o pulsa **Al máximo** / **Todo al máximo**; el máximo es lo que el juego te deja gastar. Un saldo de 0 no se guarda en la partida, así que no aparece: consigue algo de dinero en el juego, guarda y vuelve a abrir la partida. | Probado |
| | **Permitir montones extra por encima del límite gastable**: deja que el banco supere el máximo gastable con los montones de dinero extra de Save Garage. Desactivado por defecto. | Experimental |
| **Trucos** | Desbloquea los 61 trucos que conoce el motor o marca los que quieras. Cada uno queda marcado como desbloqueado en la lista de desbloqueos de la partida y con su reto completado (el cambio de Save Garage 1.36, que EizoVoid dice haber probado en una PS5). El juego muestra los trucos tras el final de la historia; **Usar trucos antes de terminar la historia** activa la marca que los permite antes y puede mostrar otros menús de después del final. Super Jump aún no se puede desbloquear. Usar un truco en el juego desactiva el guardado y los trofeos durante esa sesión. | Experimental: aún sin confirmar en el juego |
| **Personajes** | Barras de capacidad, niveles, habilidad más baja y perfil criminal de Jason y Lucía. Ediciones: **Maximizar atributos de los dos** (llena las cuatro barras de capacidad y sube niveles, habilidades y el medidor especial), perfil criminal (de −100 a 0,25; Limpio es 0), salud del personaje activo y **Llenar blindaje** (rellena el blindaje y pone el chaleco que cada personaje ya tenga). | Experimental. Las cuatro barras de capacidad por separado están probadas, pero el interruptor también sube niveles y habilidades. |
| **Progreso** | El porcentaje del 100 % ahora y después de lo que elijas, calculado sobre una copia en memoria. Marca las partes que quieras completar; **Elegir las partes probadas** marca solo las probadas. Completa partes de la lista del 100 %, no el 100 % entero. | Probado: Gimnasios, Descubrimientos, Actividades (meditación) y Perista. Experimental: Compendio, Desafíos, Atracos, Otras actividades, Canastas, Vehículos y Coleccionables. |
| **Estadísticas** | Busca y consulta todas las estadísticas de la partida. Para editar valores hay que activar **Avanzado: editar estadísticas en bruto**. Las notas de Save Garage confirman en una PS5 las estadísticas con nombre, salvo las distancias y los porcentajes de historia y estilos. | Experimental (edición en bruto) |
| **Acerca de** | Créditos, licencia y los avisos de abajo. | — |

</details>

<details>
<summary><b>De dónde salen las etiquetas Probado</b></summary>

- **Probado**: visto funcionando en el juego, o confirmado en las notas de Save Garage 1.36.2: la columna Status de [What you can change](https://github.com/NotHGM/save-garage/blob/v1.36.2/README.md#what-you-can-change) en su README y las notas que la siguen. Según ellas, el dinero (sin los montones extra), las estadísticas con nombre (salvo las distancias y los porcentajes de historia y estilos) y las cuatro barras de capacidad se probaron en una PS5, y las membresías de gimnasio, los descubrimientos del mapa, la meditación y el perista se confirmaron en el juego.
- **Experimental**: aún sin confirmar en el juego. Ten a mano tu copia de seguridad.

Un control que cambia varias cosas lleva la etiqueta de su parte más arriesgada. Por ejemplo, **Maximizar atributos de los dos** es Experimental porque también sube niveles y habilidades, aunque las barras de capacidad que llena están probadas por separado.

</details>

## Carga la partida editada en tu PS5, paso a paso

![Devuelve la partida editada a la PS5: pasos en GarlicTransfer, en la PS5 y en el juego](docs/images/load-on-ps5-es.png)

> [!WARNING]
> **Antes de nada, haz una copia de seguridad.** Antes de cambiar nada, guarda en un lugar seguro la partida sin tocar que descargaste con GarlicTransfer (sus archivos `sdimg_…` originales). [HTransferPS5](https://github.com/htsecurity/HTransferPS5) puede guardarla en una biblioteca y comprobarla con SHA-256.
>
> Estos pasos aún no se han hecho con una copia de Save Lab. Son los pasos de GarlicTransfer, hechos con GarlicTransfer 0.4.2 y un archivo de historia de otra partida. Solo modo historia: no uses nunca partidas editadas en línea.

**Necesitas:** GarlicTransfer con la sesión iniciada y emparejado con tu PS5, la descarga de todas las partidas de GTA VI de esa PS5 y tu copia editada con Save Lab. Si aún no lo tienes, mira [Obtener una partida descifrada](#obtener-una-partida-descifrada).

Tu descarga de GarlicTransfer tiene que ser más reciente que tu último guardado en la PS5. Si has jugado y guardado después de descargar, vuelve a descargar y repite el descifrado, la exportación y la edición antes del paso 1.

GarlicTransfer no está en español: sus botones aparecen en inglés, tal cual.

**En GarlicTransfer, en tu ordenador**

1. Ve a **Local files**. Elige tu consola y tu usuario, luego el juego y luego el contenedor de **la misma ranura manual** que editaste (con un nombre como `sdimg_SAVEDATASARC000N`). Pulsa **Decrypt & edit**. Si sigue abierto el espacio de trabajo de la exportación, pasa directamente al paso 2.
2. Selecciona el archivo de historia `SARC000N` y luego **More ▾** → **Replace file…**, y elige tu copia de Save Lab (Save Lab la llama `SARC000N-edited` por defecto). El archivo conserva su nombre `SARC000N`.
3. Deja marcado **Use current ID**. Viene marcado por defecto y mantiene la partida en su propia cuenta.
4. Pulsa **Save & encrypt**. Ante «Replace … with your edited save? A backup will be created first.», pulsa **Continue**.
5. En la PS5, borra **todas** las partidas de ese juego: sus datos guardados, no el juego. La subida de GarlicTransfer pide borrar antes las partidas originales. Esto elimina **todas** las partidas de ese juego de la consola, y la subida devuelve solo lo que hay en tu descarga. Por eso descargas todas las partidas de GTA VI, y por eso la descarga tiene que ser más reciente que tu último guardado (mira **Necesitas**).
6. De vuelta en GarlicTransfer: **PC to PS5** → **Prepare Upload**. Elige el usuario de destino, marca el juego y pulsa **Upload**.

**En la PS5**

7. Ve a **Ajustes → Sistema → Software del sistema → Transferencia de datos** → **Continuar**, elige **GarlicTransfer** y sigue las indicaciones (el README de GarlicTransfer menciona iniciar la transferencia, «Start transfer»). No pulses el botón de encendido de la PS5 durante la subida. Al terminar, pulsa **Cancel** en GarlicTransfer.

**En el juego**

8. Elige **Cargar partida** y selecciona la ranura que editaste. La ranura conserva su nombre antiguo, pero carga el progreso editado. Para los trucos, revisa **Progreso → Trucos**.

> [!NOTE]
> Los nombres de los botones son los de GarlicTransfer 0.4.5 con su diseño por defecto. Es la versión que instala HTransferPS5 en macOS, y estos botones se llaman igual en la 0.4.2 y en la 0.4.15 (la más reciente el 30 de noviembre de 2026). Decrypt y Encrypt suben la partida a equipos voluntarios de GarlicSaves.

### Si algo sale mal

- **La ranura no carga o algo se ve mal:** deja de jugar en ella y vuelve a tu copia de seguridad. Nadie ha tenido que restaurar una todavía, así que no hay un procedimiento probado. Tus originales están a salvo en dos sitios: la descarga sin tocar que guardaste (por ejemplo, en HTransferPS5) y el contenedor que sustituyó GarlicTransfer, que este guarda en `Other Needed Data/Backups/`. Lo previsible es volver a poner el contenedor original en GarlicTransfer, borrar las partidas de ese juego en la PS5 y subirlo igual (pasos 5 a 7).
- **Save Lab se niega a guardar:** elige un nombre nuevo en una carpeta local de un sistema de archivos con enlaces físicos, como APFS, NTFS o ext4.
- **Falla la validación:** conserva el original y prueba con otra copia recién descifrada.
- **«Esto no es una partida de historia de GTA VI descifrada»:** abriste el contenedor `sdimg_…` cifrado o un archivo que no es un JSAV descifrado. Exporta el archivo de historia de la partida descifrada (mira [Obtener una partida descifrada](#obtener-una-partida-descifrada)). Una ranura también puede volver sin descodificar (ASAV), y Save Lab no puede editar esos archivos.

## Preguntas frecuentes

<details>
<summary><b>¿Necesito jailbreak?</b></summary>

No. El README de GarlicTransfer dice: «Upload and Download PS5 saves to a latest firmware console. Without a jailbreak.» Usa la propia Transferencia de datos de la PS5, y los equipos voluntarios de GarlicSaves se encargan de las claves, del descifrado y del cifrado, así que necesitas una cuenta de GarlicSaves. Hasta ahora estos pasos se han hecho en una sola PS5.

</details>

<details>
<summary><b>¿Es gratis?</b></summary>

Save Lab es gratuito y de código abierto, con licencia GPL-3.0. GarlicTransfer y GarlicSaves son proyectos aparte con sus propias condiciones; GarlicTransfer necesita una cuenta de GarlicSaves.

</details>

<details>
<summary><b>¿Es seguro para mi partida?</b></summary>

Save Lab nunca cambia el archivo que abres: cada edición va a un archivo nuevo, y los valores escritos se vuelven a leer y se comprueban. Aun así, una partida editada puede comportarse de forma inesperada en el juego, sobre todo tras ediciones experimentales, y nadie ha cargado todavía una copia de Save Lab en una PS5. Haz una copia de seguridad antes de editar y empieza por las ediciones probadas.

</details>

<details>
<summary><b>¿Funciona en Windows o Linux?</b></summary>

En beta. Las versiones de Windows, Linux y Mac con Intel se compilan automáticamente en CI, pero nadie las ha probado aún a mano. Solo macOS con Apple Silicon es compatible. El editor de línea de comandos funciona en cualquier sistema con Python 3.10 o posterior. [Avísanos de cualquier problema](https://github.com/htsecurity/GTA-VI-Save-Lab/issues).

</details>

<details>
<summary><b>¿Funcionan los trucos?</b></summary>

Los trucos son experimentales: Save Lab los marca como desbloqueados en la copia, pero aún no los hemos visto en el juego, así que conserva tu copia de seguridad. Super Jump no se puede desbloquear. El juego muestra los trucos tras el final de la historia, salvo que uses **Usar trucos antes de terminar la historia**. Usar un truco desactiva el guardado y los trofeos durante esa sesión.

</details>

<details>
<summary><b>¿Me da el 100 %?</b></summary>

No. Completa partes de la lista del 100 %, no el 100 % entero. La pestaña Progreso muestra el porcentaje antes y después de lo que elijas.

</details>

<details>
<summary><b>¿Me pueden banear? ¿Puedo jugar en línea?</b></summary>

Save Lab es solo para el modo historia. No uses nunca partidas editadas en línea.

</details>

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

<details>
<summary><b>Inspeccionar una partida</b></summary>

```sh
python3 save_lab.py --lang es inspect "./SARC0004" --list-cheats
```

El informe JSON tiene estas secciones: `sha256` y `bytes` (la huella y el tamaño del archivo), `players` (la puntuación de perfil criminal y las habilidades de cada personaje), `capacities` (capacidades), `levels` (niveles), `world` (la hora del día, la salud actual y el blindaje), `cheats` (trucos), `money` (los saldos y sus máximos), `completion` (el porcentaje del 100 %, las líneas de la lista y qué partes se pueden completar) y `stats` (cuántas estadísticas se pueden editar). Una sección que el motor no puede leer en esa partida muestra `"available": false`, y el resto del informe sigue funcionando. `--list-cheats` añade nombres, identificadores y requisitos. Si el informe contiene la huella de tu partida, guárdalo junto a tus copias.

</details>

<details>
<summary><b>Desbloquear trucos</b></summary>

```sh
python3 save_lab.py --lang es edit "./SARC0004" --output "./SARC0004-trucos" --unlock-cheats
python3 save_lab.py --lang es edit "./SARC0004" --output "./SARC0004-elegidos" --cheat "Body Armor" --cheat "Infinite Ammo"
```

Para cada truco elegido, el editor completa su reto y activa su marca en las listas de desbloqueo de la partida. Según las notas de Save Garage, con eso basta tras el final de la historia; aún no lo hemos confirmado en el juego. Para probar trucos antes del final, `--allow-before-ending` activa también la marca que habilita las funciones posteriores a la historia. Puede que otros menús aparezcan antes de tiempo. [Implementación de listas y contadores en Save Garage](https://github.com/NotHGM/save-garage/commit/bf085451fc18fe4a1ddf85bbf7cb302ebdc52baf)

El motor reconoce 61 trucos. Su catálogo actual no tiene identificador de desbloqueo para **Super Jump**. Tras cargar la ranura, revisa **Progreso → Trucos**. Usar un truco en el juego desactiva el guardado y los trofeos durante esa sesión. [Notas de versión de Save Garage](https://github.com/NotHGM/save-garage/releases/tag/v1.36.0)

</details>

<details>
<summary><b>Atributos y perfiles criminales</b></summary>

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

</details>

<details>
<summary><b>Configuración reutilizable</b></summary>

Copia el [ejemplo de atributos](examples/max-attributes.json) o el [ejemplo de un truco](examples/one-cheat.json) y quita las claves de los cambios que no quieras. El ejemplo de atributos también lleva `"unlock_cheats": true`, que desbloquea los 61 trucos (Experimental); quita esa línea si solo quieres los atributos, el blindaje, la salud y los perfiles criminales. Las opciones de la línea de comandos tienen prioridad sobre los ajustes del JSON.

```sh
python3 save_lab.py --lang es edit "./SARC0004" --output "./SARC0004-nuevo" --config "./examples/max-attributes.json"
```

Mantén las comillas si una ruta tiene espacios. La salida debe ser un nombre de archivo nuevo: el editor nunca sobrescribe un archivo.

</details>

## Desarrollo

Consulta [RUN.md](RUN.md) para ejecutar la aplicación desde el código y [CONTRIBUTING.md](CONTRIBUTING.md) para las pruebas y las normas (ambos en inglés). Los cambios de cada versión están en [CHANGELOG.md](CHANGELOG.md). Las pruebas públicas solo usan datos inventados.

## Créditos y licencia

Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)

GTA VI Save Lab es una versión modificada de Save Garage, no la oficial, y NotHGM no la hace, revisa, mantiene ni respalda. El motor de edición es Save Garage v1.36.2, incluido sin cambios junto con su [NOTICE](vendor/save-garage/NOTICE), sus [créditos](vendor/save-garage/CREDITS.md) y su [procedencia](vendor/save-garage/UPSTREAM.md). Save Garage parte de gta6-save-editor de CoreyLyu76 (el editor de dinero), y su lista de 61 trucos procede de GTA-VI-61-CheatCodes-Unlocker de EizoVoid.

Mover partidas a la PS5 y desde ella depende de [GarlicTransfer](https://github.com/earthonion/GarlicTransfer), de earthonion, y de los voluntarios de GarlicSaves que mantienen sus equipos.

Licencia GNU GPL v3 con los términos adicionales de Save Garage; consulta [LICENSE](LICENSE) y [NOTICE](vendor/save-garage/NOTICE).

### Avisos

- GTA VI Save Lab no está afiliado a Sony Interactive Entertainment, Rockstar Games, GarlicTransfer, GarlicSaves ni Save Garage.
- Solo modo historia. No uses nunca partidas editadas en línea.
- Haz una copia de seguridad de tus partidas antes de editar. Save Lab nunca sobrescribe un archivo, pero una partida editada puede comportarse de forma inesperada en el juego, sobre todo tras ediciones experimentales.
- Software libre bajo la GPL-3.0, sin ninguna garantía.

## Privacidad

- Save Lab funciona en tu ordenador. No se conecta a una PS5 ni a ningún servicio de partidas.
- GarlicTransfer es distinto: sus funciones Decrypt y Encrypt suben tu partida a equipos voluntarios de GarlicSaves.
- El informe `inspect` de la línea de comandos contiene la huella de tu partida; guárdalo junto a tus copias.
- Cuando [nos avises de un problema](https://github.com/htsecurity/GTA-VI-Save-Lab/issues), no adjuntes nunca una partida y quita las rutas, huellas o nombres que prefieras no compartir.
- Las capturas, las imágenes y las pruebas públicas solo usan datos inventados.
