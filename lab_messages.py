"""Spanish and English copy for the Save Lab command line."""

import re
from gettext import gettext

DEFAULT_LANGUAGE = 'es'
LANGUAGES = ('es', 'en')

MESSAGES = {
    'help_description': ('Examina y edita una copia local del modo historia de GTA VI.',
                         'Inspect and edit a local copy of a GTA VI story save.'),
    'help_language': ('idioma de la interfaz (español por defecto)', 'interface language (Spanish by default)'),
    'help_help': ('muestra esta ayuda y sale', 'show this help message and exit'),
    'help_usage': ('uso: ', 'usage: '),
    'help_positionals': ('argumentos posicionales', 'positional arguments'),
    'help_options': ('opciones', 'options'),
    'help_engine': ('carpeta del código oficial de Save Garage v{version}',
                    'official Save Garage v{version} source directory'),
    'help_inspect': ('lee la copia y muestra sus valores y SHA-256', 'read the save and show its values and SHA-256'),
    'help_source': ('archivo JSAV descifrado', 'decrypted JSAV file'),
    'help_list_cheats': ('muestra nombres, identificadores y condiciones', 'show cheat names, IDs and requirements'),
    'help_edit': ('aplica cambios y crea un archivo JSAV nuevo', 'apply changes and create a new JSAV file'),
    'help_output': ('ruta para un archivo nuevo', 'path for a new file'),
    'help_config': ('archivo JSON de opciones', 'JSON options file'),
    'help_unlock_cheats': ('desbloquea los 61 trucos compatibles', 'unlock all 61 supported cheats'),
    'help_cheat': ('desbloquea un truco por nombre o identificador, repetible',
                   'unlock a cheat by name or ID, repeatable'),
    'help_full_armour': ('llena y equipa chalecos que ya pertenezcan a cada personaje',
                         'refill armour and equip any vest each character already owns'),
    'help_before_ending': ('activa la bandera anterior al final', 'enable post-story features before the ending'),
    'help_max_attributes': ('maximiza capacidades, niveles y habilidades', 'max out capacities, levels and skills'),
    'help_lucia_profile': ('puntuación del perfil criminal de Lucía', 'Lucía’s criminal profile score'),
    'help_jason_profile': ('puntuación del perfil criminal de Jason', 'Jason’s criminal profile score'),
    'help_health': ('salud actual de quien protagoniza el guardado', 'current health of the active character'),
    'local_file': ('Indica la ruta de un archivo local.', 'Provide the path to a local file.'),
    'file_size': ('El archivo supera el tamaño admitido.', 'The file exceeds the size limit.'),
    'jsav_required': ('Se requiere un archivo JSAV descifrado del modo historia.',
                      'A decrypted story-mode JSAV file is required.'),
    'invalid_sections': ('La tabla de secciones JSAV no es válida.', 'The JSAV section table is invalid.'),
    'section_overlaps': ('Una sección JSAV solapa otra o excede el archivo.',
                         'A JSAV section overlaps another section or extends beyond the file.'),
    'duplicate_section': ('El archivo repite una sección del modo historia.',
                          'The file contains a duplicate story-mode section.'),
    'unlock_lengths': ('Las listas de desbloqueos tienen longitudes distintas.',
                       'The unlock arrays have different lengths.'),
    'missing_sections': ('El archivo no contiene las secciones esperadas de GTA VI modo historia.',
                         'The file is missing the expected GTA VI story-mode sections.'),
    'unlock_structure': ('La estructura de desbloqueos no es compatible.', 'The unlock structure is unsupported.'),
    'unlock_range': ('Hay datos de desbloqueo fuera del rango esperado.', 'Some unlock data is outside the expected range.'),
    'engine_process': ('El motor no pudo procesar la copia ({error}).', 'The engine could not process the copy ({error}).'),
    'cheat_structure': ('La estructura de trucos de este guardado de historia no es compatible.',
                        'The cheat structure in this story save is unsupported.'),
    'duplicate_cheats': ('Los identificadores de trucos de este guardado están repetidos.',
                         'This save contains duplicate cheat IDs.'),
    'unknown_config': ('La configuración contiene opciones desconocidas.', 'The config file contains unknown options.'),
    'boolean_option': ('La opción {name} debe ser true o false.', 'The {name} option must be true or false.'),
    'range_option': ('La opción {name} debe ser un número de {low:g} a {high:g}.',
                     'The {name} option must be a number from {low:g} to {high:g}.'),
    'cheat_count': ('Indica entre 1 y 61 nombres o identificadores en cheat.', 'Provide 1 to 61 names or IDs in cheat.'),
    'cheat_conflict': ('Elige --unlock-cheats o una selección con --cheat.',
                       'Choose --unlock-cheats or select individual cheats with --cheat.'),
    'before_ending_requires_cheats': ('--allow-before-ending requiere seleccionar trucos.',
                                      '--allow-before-ending requires at least one selected cheat.'),
    'no_edits': ('Indica al menos un cambio para editar la copia.', 'Specify at least one change to edit the copy.'),
    'profile_mismatch': ('El perfil de {who} no coincide con el valor solicitado.',
                         'The profile for {who} does not match the requested value.'),
    'incomplete_meter': ('El medidor especial de {who} no está lleno.', 'The special meter for {who} is not full.'),
    'missing_vest': ('El chaleco de {who} no quedó equipado.', 'The vest for {who} was not equipped.'),
    'skill_mismatch': ('Las habilidades de {who} no alcanzan el valor solicitado.',
                       'The skills for {who} do not reach the requested value.'),
    'attribute_verification': ('No se pudieron verificar los valores de {name}.', 'Could not verify the {name} values.'),
    'attribute_mismatch': ('El valor {key} de {who} no coincide con el valor solicitado.',
                           'The {key} value for {who} does not match the requested value.'),
    'health_mismatch': ('La salud no coincide con el valor solicitado.', 'Health does not match the requested value.'),
    'incomplete_armour': ('El blindaje no está lleno.', 'Armour is not full.'),
    'unknown_cheat': ('Truco desconocido: {pick}. Usa inspect --list-cheats.',
                      'Unknown cheat: {pick}. Use inspect --list-cheats.'),
    'character_changed_unlocks': ('Los cambios del personaje alteraron datos de desbloqueo.',
                                   'Character changes altered unlock data.'),
    'unexpected_unlocks': ('El motor produjo cambios inesperados en las listas de desbloqueos.',
                           'The engine made unexpected changes to the unlock arrays.'),
    'unlock_verification': ('No se pudo verificar un desbloqueo seleccionado.', 'Could not verify a selected unlock.'),
    'unselected_cheat_changed': ('Cambió un truco que no estaba seleccionado.', 'An unselected cheat changed.'),
    'output_exists': ('La ruta de salida ya existe. Indica un archivo nuevo.',
                      'The output path already exists. Choose a new file.'),
    'output_filesystem': ('La carpeta de salida requiere un disco local compatible con enlaces físicos.',
                          'The output directory needs a local drive that supports hard links.'),
    'missing_engine_module': ('Falta {module}.py en el motor. Usa el código oficial v{version}.',
                              '{module}.py is missing from the engine. Use the official v{version} source.'),
    'engine_hash_mismatch': ('La huella de {module}.py no coincide con Save Garage v{version}.',
                            'The hash of {module}.py does not match Save Garage v{version}.'),
    'engine_module_loaded': ('El módulo {module} ya está cargado. Ejecuta el comando en un proceso nuevo.',
                             'The {module} module is already loaded. Run this command in a new process.'),
}


def translate(language, message_id, **values):
    spanish, english = MESSAGES[message_id]
    return (english if language == 'en' else spanish).format(**values)


ARGPARSE_ERRORS = {
    'the following arguments are required: %s': 'Los siguientes argumentos son obligatorios: {value}',
    'unrecognized arguments: %s': 'Argumentos no reconocidos: {value}',
    'ambiguous option: %(option)s could match %(matches)s': 'Opción ambigua: {option} podría coincidir con {matches}',
    'invalid choice: %(value)r (choose from %(choices)s)': 'Opción no válida: {value} (elige entre {choices})',
    'invalid %(type)s value: %(value)r': 'Valor de tipo {type} no válido: {value}',
    'ignored explicit argument %r': 'Argumento explícito ignorado: {value}',
    'expected one argument': 'Se esperaba un argumento',
}
ARGPARSE_ARGUMENT = 'argument %(argument_name)s: %(message)s'
ARGPARSE_FIELD = re.compile(r'%(?:\((\w+)\))?[rs]')


def _argument_fields(template, message):
    # argparse's standard diagnostics may already be translated by the OS.
    parts = ARGPARSE_FIELD.split(gettext(template))
    pattern = re.escape(parts[0])
    for name, literal in zip(parts[1::2], parts[2::2]):
        pattern += f'(?P<{name or "value"}>.*?)' + re.escape(literal)
    match = re.fullmatch(pattern, message, re.DOTALL)
    return match.groupdict() if match else None


def localize_argument_error(language, message):
    argument = _argument_fields(ARGPARSE_ARGUMENT, message)
    detail = argument['message'] if argument else message
    for english, spanish in ARGPARSE_ERRORS.items():
        fields = _argument_fields(english, detail)
        if fields is not None:
            template = spanish if language == 'es' else ARGPARSE_FIELD.sub(
                lambda field: '{' + (field[1] or 'value') + '}', english,
            )
            detail = template.format(**fields)
            break
    if argument:
        prefix = 'argumento' if language == 'es' else 'argument'
        return f"{prefix} {argument['argument_name']}: {detail}"
    return detail


class LabError(Exception):
    """A recoverable local failure translated at the CLI boundary."""

    def __init__(self, message_id, **values):
        self.message_id = message_id
        self.values = values
        super().__init__(self.localized(DEFAULT_LANGUAGE))

    def localized(self, language):
        return translate(language, self.message_id, **self.values)
