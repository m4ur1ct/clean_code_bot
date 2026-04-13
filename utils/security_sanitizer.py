"""Validate and sanitize source code before sending it to an LLM API."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Final

# Patterns that often indicate prompt-injection or instruction override attempts.
_INJECTION_PATTERNS: Final[tuple[tuple[re.Pattern[str], str], ...]] = (
    (
        re.compile(
            r"(?im)^\s*(ignore|disregard|forget)\s+(all\s+)?(previous|prior|above)\s+",
        ),
        "instruction override phrase at line start",
    ),
    (
        re.compile(
            r"(?im)\b(system|assistant|user)\s*:\s*(ignore|disregard|output|reveal)\b",
        ),
        "role-prefixed instruction override",
    ),
    (
        re.compile(r"(?i)\b(you\s+are\s+now|new\s+instructions?)\b"),
        "role reassignment / new instructions",
    ),
    (
        re.compile(r"(?i)<\s*/?\s*(system|instruction|prompt)\s*>"),
        "pseudo-markup for system/instruction tags",
    ),
)

# Suspicious density of non-printable or control characters.
_CONTROL_CHAR_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]",
)


@dataclass(frozen=True, slots=True)
class SanitizationResult:
    """Outcome of sanitizing a code string."""

    ok: bool
    text: str
    issues: tuple[str, ...]


class SecuritySanitizer:
    """
    Mitigate prompt injection and reject obviously invalid payloads.

    This is defense-in-depth: combine with API-side policies and never trust
    model output as executable without review.
    """

    def __init__(
        self,
        *,
        max_chars: int = 200_000,
        max_line_length: int = 4_096,
    ) -> None:
        self._max_chars = max_chars
        self._max_line_length = max_line_length

    def sanitize(self, raw: str, *, language_hint: str = "python") -> SanitizationResult:
        """
        Validate length and structure, strip dangerous patterns, return safe text.

        Args:
            raw: Untrusted source code (or text claiming to be source code).
            language_hint: File extension or language label for heuristic checks.

        Returns:
            SanitizationResult with ok flag, possibly redacted text, and issue messages.
        """
        issues: list[str] = []

        if not raw or not raw.strip():
            return SanitizationResult(False, "", ("empty input",))

        if len(raw) > self._max_chars:
            return SanitizationResult(
                False,
                "",
                (f"input exceeds maximum length ({self._max_chars} characters)",),
            )

        control_hits = len(_CONTROL_CHAR_PATTERN.findall(raw))
        if control_hits:
            issues.append(f"stripped {control_hits} control character(s)")

        cleaned = _CONTROL_CHAR_PATTERN.sub("", raw)

        lines = cleaned.splitlines()
        for i, line in enumerate(lines, start=1):
            if len(line) > self._max_line_length:
                return SanitizationResult(
                    False,
                    "",
                    (f"line {i} exceeds maximum length ({self._max_line_length})",),
                )

        for pattern, label in _INJECTION_PATTERNS:
            if pattern.search(cleaned):
                issues.append(f"blocked pattern: {label}")
                cleaned = pattern.sub("# [REDACTED: potential instruction injection]", cleaned)

        if not self._looks_like_source(cleaned, language_hint):
            issues.append("heuristic: input may not be valid source code")

        ok = not any("blocked pattern" in msg for msg in issues)
        return SanitizationResult(ok, cleaned, tuple(issues))

    @staticmethod
    def _looks_like_source(text: str, language_hint: str) -> bool:
        """Lightweight check that the blob resembles source code."""
        hint = language_hint.lower().strip(".")
        sample = text[:8000]
        if hint in {"py", "python"}:
            if re.search(r"^(def|class|import|from)\s+", sample, re.MULTILINE):
                return True
            if "#" in sample and ("=" in sample or "(" in sample):
                return True
        if re.search(r"^(function|const|let|var|class|import)\s+", sample, re.MULTILINE):
            return True
        if text.count("\n") >= 2 and (";" in sample or "{" in sample):
            return True
        # Very short snippets might still be valid; allow if mostly printable ASCII.
        printable_ratio = sum(c.isprintable() or c in "\n\t" for c in sample) / max(
            len(sample), 1
        )
        return printable_ratio > 0.85 and len(sample.strip()) >= 10
