"""Question utilities. Install with the `ask` extra: `pip install 'nclutils[ask]'`."""

MISSING_EXTRA_MESSAGE = (
    "nclutils.ask requires the optional 'questionary' package, which is not installed. "
    "Install it with the 'ask' extra: `pip install 'nclutils[ask]'` or `uv add 'nclutils[ask]'`."
)

try:
    from .ask import choose_multiple_from_list, choose_one_from_list
except ModuleNotFoundError as error:
    if error.name != "questionary":
        raise
    raise ModuleNotFoundError(MISSING_EXTRA_MESSAGE, name=error.name) from error

__all__ = ["choose_multiple_from_list", "choose_one_from_list"]
