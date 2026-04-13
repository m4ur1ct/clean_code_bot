"""Template-based prompt assembly for chain-of-thought refactoring."""

from __future__ import annotations

from pathlib import Path
from string import Template
from typing import Any, Mapping

import yaml


class PromptManager:
    """
    Loads YAML prompt templates and renders them with structured variables.

    Templates use ``$variable`` (string.Template) syntax so that curly braces
    inside user-supplied source code never cause rendering errors.
    """

    def __init__(self, templates_dir: Path | None = None) -> None:
        base = templates_dir or Path(__file__).resolve().parent.parent / "prompts"
        self._templates_dir = base

    def load_template(self, name: str) -> Mapping[str, Any]:
        """Load a YAML template by file stem (e.g. ``cot_refactor``)."""
        path = self._templates_dir / f"{name}.yaml"
        if not path.is_file():
            raise FileNotFoundError(f"Prompt template not found: {path}")
        with path.open(encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        if not isinstance(data, dict):
            raise ValueError(f"Template {name} must be a YAML mapping")
        return data

    def render_cot_refactor(
        self,
        *,
        source_code: str,
        language: str = "python",
        extra_context: Mapping[str, str] | None = None,
    ) -> tuple[str, str]:
        """
        Build system and user messages for CoT refactoring.

        Returns:
            Tuple of (system_prompt, user_prompt).
        """
        tpl = self.load_template("cot_refactor")
        system_tpl = Template(str(tpl.get("system", "")).strip())
        user_tpl = Template(str(tpl.get("user", "")).strip())

        ctx: dict[str, str] = {
            "language": language,
            "source_code": source_code,
        }
        if extra_context:
            ctx.update({k: str(v) for k, v in extra_context.items()})

        system_prompt = system_tpl.safe_substitute(ctx)
        user_prompt = user_tpl.safe_substitute(ctx)
        return system_prompt, user_prompt
