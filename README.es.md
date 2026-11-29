# GTA VI Save Lab

Editor local de guardados **descifrados** del modo historia de GTA VI. Inspecciona los atributos de Jason y Lucía, ajusta el perfil criminal de cada uno y desbloquea uno o los 61 trucos conocidos. Guarda los cambios en un archivo nuevo y verifica los valores escritos.

Compatible con **Windows, Linux y macOS** con Python 3.10 o posterior. El mismo paquete de código y ejemplos sirve en los tres sistemas. Licencia GPL-3.0.

Para organizar, verificar y exportar copias de PS5, visita [HTransferPS5](https://github.com/htsecurity/HTransferPS5). Si te resulta útil, puedes darle una estrella en GitHub.

## Preparación

1. Descarga este proyecto desde [Releases](https://github.com/htsecurity/GTA-VI-Save-Lab/releases) o usa **Code → Download ZIP**.
2. Descarga y descomprime el **código fuente** de [Save Garage v1.36.2](https://github.com/NotHGM/save-garage/releases/tag/v1.36.2). Necesitas la carpeta que contiene `engine/`. El editor comprueba las huellas SHA-256 de los módulos que ejecuta.
3. Conserva el respaldo de tu partida y obtén una copia descifrada de la ranura manual que quieres editar. Para un guardado de PS5, la documentación de [GarlicTransfer](https://github.com/earthonion/GarlicTransfer) explica la descarga y el descifrado. El archivo interno de historia suele llamarse `SARC0004` o similar y empieza por `JSAV`. El contenedor `sdimg_…` se usa para la transferencia en la consola.
4. Abre una terminal en la carpeta del editor. En **Windows**, usa `py -3` donde aparezca `python3`. En **macOS y Linux**, usa `python3`.

En los ejemplos, sustituye `"./save-garage-1.36.2"` por la ruta real del motor. Si la ruta o el nombre contienen espacios, mantén las comillas.

## Examinar una partida

```sh
python3 save_lab.py --engine "./save-garage-1.36.2" inspect "./SARC0004" --list-cheats
```

El informe JSON muestra salud actual, capacidades, niveles, puntuaciones de perfil criminal, huella del archivo y los trucos. `--list-cheats` añade nombres, identificadores y requisitos. El informe puede contener una huella de tu archivo. Guárdalo donde guardas tus respaldos.

## Desbloquear trucos

Para todos los trucos conocidos de una historia completada:

```sh
python3 save_lab.py --engine "./save-garage-1.36.2" edit "./SARC0004" --output "./SARC0004-trucos" --unlock-cheats
```

Para seleccionar algunos, repite `--cheat` con el nombre que muestra el informe o con su identificador:

```sh
python3 save_lab.py --engine "./save-garage-1.36.2" edit "./SARC0004" --output "./SARC0004-seleccion" --cheat "Body Armor" --cheat "Infinite Ammo"
```

El editor completa el registro de cada truco elegido y activa su marca en las listas de desbloqueo del guardado. En una historia completada basta con esa edición. Para probar trucos antes de acabar la historia, `--allow-before-ending` también cambia la marca que habilita funciones de final de historia. Esta opción puede hacer visibles otros menús anticipadamente. [Implementación de la lista y los registros en Save Garage](https://github.com/NotHGM/save-garage/commit/bf085451fc18fe4a1ddf85bbf7cb302ebdc52baf)

El motor reconoce 61 trucos. Su catálogo actual carece del identificador de desbloqueo de **Super Jump**. Al cargar la ranura, verifica **Progreso → Trucos**. Usar un truco puede desactivar guardados y trofeos durante esa sesión. [Notas de Save Garage](https://github.com/NotHGM/save-garage/releases/tag/v1.36.0)

## Atributos y perfil criminal

```sh
python3 save_lab.py --engine "./save-garage-1.36.2" edit "./SARC0004" --output "./SARC0004-atributos" --max-attributes --full-armour --health 250 --jason-profile 0 --lucia-profile 0
```

| Opción | Cambio |
| --- | --- |
| `--max-attributes` | Las cuatro capacidades al 100, fuerza al nivel 5, cardio y concentración al 4, medidor especial lleno y habilidades editables al 99 en ambos. |
| `--health 250` | Salud actual del personaje activo al cargar esa ranura. |
| `--full-armour` | Rellena el blindaje y equipa un chaleco disponible en el inventario de cada personaje. |
| `--jason-profile` / `--lucia-profile` | Puntuación individual del perfil criminal, entre `-100` y `0.25` en el motor. |

### Profesional, curtido, violento y otros estados

`0` es el valor limpio y el punto de partida para buscar **Profesional**. Las puntuaciones más negativas elevan el perfil. La correspondencia exacta entre valores y las etiquetas **Profesional**, **Curtido**, **Violento**, **Psicópata** e **Irredimible** sigue sin estar confirmada en el motor. La traducción puede variar según el idioma del juego. [Documentación del motor](https://github.com/NotHGM/save-garage) · [Referencia del editor NinjaSaves](https://ninjasaves.com/cheats/grand-theft-auto-vi-ppsa38500)

Para replicar, por ejemplo, **Violento**, comprueba esa etiqueta para el personaje en **Jason y Lucía** en otra copia tuya. Descifra esa ranura, ejecuta `inspect` y anota `players.jason.profile` o `players.lucia.profile`. Usa ese valor con la opción del mismo personaje en una copia de prueba y confirma la etiqueta después de cargarla. Este flujo también sirve para comparar estados en distintas partidas.

### Configuración reutilizable

Copia [el ejemplo de atributos](examples/max-attributes.json) o [el de un truco](examples/one-cheat.json). Puedes quitar las claves de los cambios que no quieres aplicar. Los argumentos de la consola prevalecen sobre el JSON cuando indicas ambos.

```sh
python3 save_lab.py --engine "./save-garage-1.36.2" edit "./SARC0004" --output "./SARC0004-nuevo" --config "./examples/max-attributes.json"
```

## Cargar la copia en PS5

Conserva tus archivos de transferencia y el contenedor original. En el editor de la herramienta de transferencia, abre una copia de la misma ranura, reemplaza solo el archivo interno JSAV y vuelve a cifrarla para la cuenta de destino. Luego sigue la guía de envío de [HTransferPS5](https://github.com/htsecurity/HTransferPS5) o del [GarlicTransfer original](https://github.com/earthonion/GarlicTransfer). En el juego elige **Cargar partida** y selecciona manualmente la ranura editada. Así puedes comprobar los atributos y el menú de trucos.

Si el editor rechaza una entrada, revisa que sea un JSAV de modo historia de la versión admitida. El archivo de salida debe tener un nombre nuevo en una carpeta local con enlaces físicos, como APFS, NTFS o ext4. Si falla la validación, conserva el original y prueba con otra copia recién descifrada.

## Desarrollo

```sh
python3 -m unittest discover -s tests -v
```

Las pruebas públicas usan datos sintéticos. El repositorio distribuye código, documentación y ejemplos JSON. El motor de edición es [Save Garage](https://github.com/NotHGM/save-garage), con la tabla de 61 trucos acreditada a EizoVoid por su proyecto. Consulta [LICENSE](LICENSE).

<details>
<summary>English quick start</summary>

Install Python 3.10 or later and extract the source archive of Save Garage v1.36.2. Pass its checkout as `--engine` and point `inspect` or `edit` at a decrypted GTA VI story save. Windows users can run the same commands with `py -3`. The output path must be new. To unlock every supported cheat, use `--unlock-cheats`. Use `--cheat` repeatedly for named selections and `--max-attributes` for both characters. For transfer management and backups, see [HTransferPS5](https://github.com/htsecurity/HTransferPS5).

</details>
