"""The one exception type Save Lab raises for recoverable local failures, and the engine call that raises it."""

from savelab.i18n import DEFAULT_LANGUAGE, translate


class LabError(Exception):
    """A recoverable local failure translated at the CLI boundary."""

    def __init__(self, message_id, **values):
        self.message_id = message_id
        self.values = values
        super().__init__(self.localized(DEFAULT_LANGUAGE))

    def localized(self, language):
        return translate(language, self.message_id, **self.values)


def call_engine(function, *args):
    """Call a Save Garage engine function; any failure inside the engine becomes LabError('engine_process')."""
    try:
        return function(*args)
    except Exception as error:
        raise LabError('engine_process', error=error) from error


DETAIL_LIMIT = 200


def type_and_message(error):
    return f'{type(error).__name__}: {error}'


def short_cause(error):
    """One line, at most DETAIL_LIMIT characters, saying why a section couldn't be read: a LabError's message id
    (followed by the engine's own exception for engine_process), otherwise the exception's type and message."""
    if not isinstance(error, LabError):
        text = type_and_message(error)
    elif error.message_id == 'engine_process' and error.__cause__ is not None:
        text = f'{error.message_id}: {type_and_message(error.__cause__)}'
    else:
        text = error.message_id
    return ' '.join(text.split())[:DETAIL_LIMIT]
