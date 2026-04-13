#!/usr/bin/env python3
"""
The Clean Code Bot — CLI entry point for automated refactoring and documentation.

Uses template-based CoT prompts, input sanitization, and a pluggable LLM backend.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import click

from utils.llm_client import ProviderName, create_llm_client
from utils.prompt_manager import PromptManager
from utils.security_sanitizer import SecuritySanitizer


def _project_root() -> Path:
    return Path(__file__).resolve().parent


def _read_source(path: Path) -> str:
    return path.read_text(encoding="utf-8")


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(version="0.1.0", prog_name="The Clean Code Bot")
def cli() -> None:
    """Automate refactoring and documentation with chain-of-thought LLM prompts."""


@cli.command("refactor")
@click.argument(
    "file_path",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
)
@click.option(
    "--provider",
    type=click.Choice(["openai", "groq"], case_sensitive=False),
    default="openai",
    help="LLM provider (uses OPENAI_API_KEY or GROQ_API_KEY).",
)
@click.option(
    "--model",
    "model",
    type=str,
    default=None,
    help="Override model name (otherwise env defaults).",
)
@click.option(
    "--language",
    type=str,
    default=None,
    help="Language label for prompts (default: from file extension).",
)
@click.option(
    "-o",
    "--output",
    type=click.Path(dir_okay=False, path_type=Path),
    default=None,
    help="Write model output to this file instead of stdout.",
)
def refactor_command(
    file_path: Path,
    provider: ProviderName,
    model: Optional[str],
    language: Optional[str],
    output: Optional[Path],
) -> None:
    """Read FILE_PATH, sanitize, send to the LLM, print or save the result."""
    root = _project_root()
    source = _read_source(file_path)
    ext = file_path.suffix.lstrip(".") or "text"
    lang = language or ext

    sanitizer = SecuritySanitizer()
    result = sanitizer.sanitize(source, language_hint=lang)
    if not result.ok:
        for issue in result.issues:
            click.echo(click.style(f"[sanitize] {issue}", fg="red"), err=True)
        click.echo(
            click.style("Sanitization failed; not sending to API.", fg="red"),
            err=True,
        )
        raise SystemExit(1)
    for issue in result.issues:
        click.echo(click.style(f"[sanitize] {issue}", fg="yellow"), err=True)

    prompt_manager = PromptManager(root / "prompts")
    system_prompt, user_prompt = prompt_manager.render_cot_refactor(
        source_code=result.text,
        language=lang,
    )

    try:
        client = create_llm_client(provider, model=model)
    except ValueError as exc:
        click.echo(click.style(str(exc), fg="red"), err=True)
        raise SystemExit(2) from exc

    click.echo(click.style("Calling LLM…", fg="cyan"), err=True)
    text = client.complete(system_prompt, user_prompt)

    if output:
        output.write_text(text, encoding="utf-8")
        click.echo(click.style(f"Wrote {output}", fg="green"), err=True)
    else:
        click.echo(text)


def main() -> None:
    """Console script entry."""
    cli()


if __name__ == "__main__":
    main()
