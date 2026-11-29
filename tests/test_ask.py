"""Tests for the ask module."""

import pkgutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest
import questionary
from pytest_mock import MockerFixture

import nclutils
from nclutils.ask import MISSING_EXTRA_MESSAGE, choose_multiple_from_list, choose_one_from_list


def test_choose_from_list_path(mocker: MockerFixture) -> None:
    """Test the choose_from_list function with a list of paths."""
    # Given: A list of path choices
    choices = [
        Path("test"),
        Path("test2"),
        Path("test3"),
    ]

    # When: Mocking questionary.select and selecting "test2"
    mock_select = mocker.patch("questionary.select")
    mock_select.return_value.ask.return_value = Path("test2")
    result = choose_one_from_list(choices, "Choose a path")

    # Then: The selected path is returned
    assert result == Path("test2")


def test_choose_from_list_tuple(mocker: MockerFixture) -> None:
    """Test the choose_from_list function with a list of tuples."""

    @dataclass
    class Something:
        name: str
        number: int

    # Given: A list of tuple choices
    choices = [
        ("test", Something(name="test", number=1)),
        ("test2", Something(name="test2", number=2)),
        ("test3", Something(name="test3", number=3)),
    ]

    # When: Mocking questionary.select and selecting "test2"
    mock_select = mocker.patch("questionary.select")
    mock_select.return_value.ask.return_value = Something(name="test2", number=2)
    result = choose_one_from_list(choices, "Choose a path")

    # Then: The selected path is returned
    assert result == Something(name="test2", number=2)


def test_choose_from_list_dict(mocker: MockerFixture) -> None:
    """Test the choose_from_list function with a list of dictionaries."""

    @dataclass
    class Something:
        name: str
        number: int

    # Given: A list of tuple choices
    choices = [
        {"test": Something(name="test", number=1)},
        {"test2": Something(name="test2", number=2)},
        {"test3": Something(name="test3", number=3)},
    ]

    # When: Mocking questionary.select and selecting "test2"
    mock_select = mocker.patch("questionary.select")
    mock_select.return_value.ask.return_value = Something(name="test2", number=2)
    result = choose_one_from_list(choices, "Choose a path")

    # Then: The selected path is returned
    assert result == Something(name="test2", number=2)


def test_choose_from_list_path_multiple(mocker: MockerFixture) -> None:
    """Test the choose_from_list function with a list of paths."""
    # Given: A list of path choices
    choices = [
        Path("test"),
        Path("test2"),
        Path("test3"),
    ]

    # When: Mocking questionary.checkbox and selecting multiple paths
    mock_select = mocker.patch("questionary.checkbox")
    mock_select.return_value.ask.return_value = [Path("test"), Path("test2")]
    result = choose_multiple_from_list(choices, "Choose a path")

    # Then: The selected paths are returned as a list
    assert result == [Path("test"), Path("test2")]


def test_choose_from_list_tuple_multiple(mocker: MockerFixture) -> None:
    """Test the choose_from_list function with a list of tuples."""

    @dataclass
    class Something:
        name: str
        number: int

    # Given: A list of tuple choices
    choices = [
        ("test", Something(name="test", number=1)),
        ("test2", Something(name="test2", number=2)),
        ("test3", Something(name="test3", number=3)),
    ]

    # When: Mocking questionary.select and selecting "test2"
    mock_select = mocker.patch("questionary.checkbox")
    mock_select.return_value.ask.return_value = [
        Something(name="test2", number=2),
        Something(name="test3", number=3),
    ]
    result = choose_multiple_from_list(choices, "Choose a path")

    # Then: The selected path is returned
    assert result == [
        Something(name="test2", number=2),
        Something(name="test3", number=3),
    ]


def test_choose_from_list_dict_multiple(mocker: MockerFixture) -> None:
    """Test the choose_from_list function with a list of dictionaries."""

    @dataclass
    class Something:
        name: str
        number: int

    # Given: A list of tuple choices
    choices = [
        {"test": Something(name="test", number=1)},
        {"test2": Something(name="test2", number=2)},
        {"test3": Something(name="test3", number=3)},
    ]

    # When: Mocking questionary.select and selecting "test2"
    mock_select = mocker.patch("questionary.checkbox")
    mock_select.return_value.ask.return_value = [
        Something(name="test2", number=2),
        Something(name="test3", number=3),
    ]
    result = choose_multiple_from_list(choices, "Choose a path")

    # Then: The selected path is returned
    assert result == [
        Something(name="test2", number=2),
        Something(name="test3", number=3),
    ]


def test_choose_from_list_string(mocker: MockerFixture) -> None:
    """Test the choose_from_list function with a list of strings."""
    # Given: A list of string choices
    choices = [
        "test",
        "test2",
        "test3",
    ]

    # When: Mocking questionary.select and selecting "test2"
    mock_select = mocker.patch("questionary.select")
    mock_select.return_value.ask.return_value = "test2"
    result = choose_one_from_list(choices, "Choose a string")

    # Then: The selected string is returned
    assert result == "test2"


def test_choose_from_list_string_multiple(mocker: MockerFixture) -> None:
    """Test the choose_from_list function with a list of strings."""
    # Given: A list of string choices
    choices = [
        "test",
        "test2",
        "test3",
    ]

    # When: Mocking questionary.checkbox and selecting multiple strings
    mock_select = mocker.patch("questionary.checkbox")
    mock_select.return_value.ask.return_value = ["test", "test2"]
    result = choose_multiple_from_list(choices, "Choose a string")

    # Then: The selected strings are returned as a list
    assert result == ["test", "test2"]


def test_choose_from_list_choice(mocker: MockerFixture) -> None:
    """Test the choose_from_list function with a list of choices."""
    # Given: A list of questionary Choice objects
    choices = [
        questionary.Choice(title="test", value="test"),
        questionary.Choice(title="test2", value="test2"),
        questionary.Choice(title="test3", value="test3"),
    ]

    # When: Mocking questionary.select and selecting "test"
    mock_select = mocker.patch("questionary.select")
    mock_select.return_value.ask.return_value = "test"
    result = choose_one_from_list(choices, "Choose a string")

    # Then: The selected choice value is returned
    assert result == "test"


def test_choose_from_list_no_choices(mocker: MockerFixture) -> None:
    """Test the choose_from_list function with no choices."""
    # Given: An empty list of choices
    choices = []

    # When: Calling choose_from_list with empty choices
    result = choose_one_from_list(choices, "Choose a string")

    # Then: None is returned
    assert result is None


def test_choose_from_list_no_choices_multiple(mocker: MockerFixture) -> None:
    """Test the choose_from_list function with no choices."""
    # Given: An empty list of choices
    choices = []

    # When: Calling choose_from_list with empty choices
    result = choose_multiple_from_list(choices, "Choose a string")

    # Then: None is returned
    assert result is None


def test_choose_from_list_no_selection(mocker: MockerFixture) -> None:
    """Test the choose_from_list function with no selection."""
    # Given: A list of string choices
    choices = [
        "test",
        "test2",
        "test3",
    ]

    # When: Mocking questionary.select and returning None (no selection)
    mock_select = mocker.patch("questionary.select")
    mock_select.return_value.ask.return_value = None
    result = choose_one_from_list(choices, "Choose a string")

    # Then: None is returned
    assert result is None


def test_choose_from_list_no_selection_multiple(mocker: MockerFixture) -> None:
    """Test the choose_from_list function with no selection."""
    # Given: A list of string choices
    choices = [
        "test",
        "test2",
        "test3",
    ]

    # When: Mocking questionary.checkbox and returning None (no selection)
    mock_select = mocker.patch("questionary.checkbox")
    mock_select.return_value.ask.return_value = None
    result = choose_multiple_from_list(choices, "Choose a string")

    # Then: None is returned
    assert result is None


@pytest.mark.parametrize("falsy_value", [0, False, ""])
def test_choose_from_list_returns_falsy_selection(
    mocker: MockerFixture, falsy_value: object
) -> None:
    """Verify a selected choice whose value is falsy is returned, not treated as a cancel."""
    # Given: Choices whose values include a falsy value
    choices = [("zero", falsy_value), ("one", 1)]
    mock_select = mocker.patch("questionary.select", autospec=True)
    mock_select.return_value.ask.return_value = falsy_value

    # When: The user selects the falsy choice
    result = choose_one_from_list(choices, "Choose a value")

    # Then: The falsy value comes back
    assert result == falsy_value
    assert result is not None


def _import_without_questionary(modules: list[str]) -> subprocess.CompletedProcess[str]:
    """Import modules in a fresh interpreter where questionary cannot be imported."""
    code = "import sys; sys.modules['questionary'] = None\n" + "".join(
        f"import {module}\n" for module in modules
    )
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False)


def test_ask_without_extra_names_the_extra() -> None:
    """Verify importing nclutils.ask without questionary tells the user which extra to install."""
    # Given
    modules = ["nclutils.ask"]

    # When
    result = _import_without_questionary(modules)

    # Then
    assert result.returncode != 0
    assert "ModuleNotFoundError" in result.stderr
    assert MISSING_EXTRA_MESSAGE in result.stderr


def test_other_modules_import_without_questionary() -> None:
    """Verify every module except ask imports when the ask extra is not installed."""
    # Given
    modules = [
        f"nclutils.{info.name}"
        for info in pkgutil.iter_modules(nclutils.__path__)
        if info.name != "ask"
    ]

    # When
    result = _import_without_questionary(modules)

    # Then
    assert result.returncode == 0, result.stderr
