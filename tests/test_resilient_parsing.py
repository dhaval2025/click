"""Regression tests for resilient parsing mode (e.g. shell completion).

See issue #2614: callable defaults should not be evaluated during
resilient parsing because they may be expensive and have side effects.
"""
from __future__ import annotations

import click
from click.testing import CliRunner


def test_callable_default_not_evaluated_under_resilient_parsing() -> None:
    """A callable default is NOT invoked when ctx.resilient_parsing is True."""
    calls: list[int] = []

    def expensive_default() -> str:
        calls.append(1)
        return "computed"

    @click.command()
    @click.option("--value", default=expensive_default)
    def cmd(value: str) -> None:  # pragma: no cover - body never runs
        click.echo(value)

    ctx = click.Context(cmd, resilient_parsing=True)
    param = next(p for p in cmd.params if p.name == "value")

    # When resilient_parsing is on, get_default must NOT invoke the callable.
    result = param.get_default(ctx)
    assert result is None
    assert calls == [], "expensive_default was unexpectedly invoked"


def test_callable_default_evaluated_when_not_resilient() -> None:
    """A callable default IS invoked when resilient_parsing is off (baseline)."""
    calls: list[int] = []

    def cheap_default() -> str:
        calls.append(1)
        return "computed"

    @click.command()
    @click.option("--value", default=cheap_default)
    def cmd(value: str) -> None:  # pragma: no cover
        click.echo(value)

    ctx = click.Context(cmd, resilient_parsing=False)
    param = next(p for p in cmd.params if p.name == "value")

    result = param.get_default(ctx)
    assert result == "computed"
    assert calls == [1]


def test_non_callable_default_returned_under_resilient_parsing() -> None:
    """A non-callable default is unaffected by resilient_parsing."""

    @click.command()
    @click.option("--value", default="static")
    def cmd(value: str) -> None:  # pragma: no cover
        click.echo(value)

    ctx = click.Context(cmd, resilient_parsing=True)
    param = next(p for p in cmd.params if p.name == "value")

    # Static defaults should still be returned as-is.
    assert param.get_default(ctx) == "static"


def test_shell_completion_does_not_invoke_callable_default() -> None:
    """End-to-end: shell-completion entry path should not invoke the callable.

    Shell completion sets resilient_parsing=True on the context (see
    src/click/shell_completion.py). The fix in #2614 ensures Parameter.get_default
    respects that flag.
    """
    calls: list[int] = []

    def expensive_default() -> str:
        calls.append(1)
        return "computed"

    @click.command()
    @click.option("--value", default=expensive_default)
    def cmd(value: str) -> None:  # pragma: no cover
        click.echo(value)

    # Manually walk the same path shell completion uses.
    ctx = click.Context(cmd, info_name="cmd", resilient_parsing=True)
    for param in cmd.params:
        param.get_default(ctx)

    assert calls == [], "callable default was invoked during resilient parsing"
