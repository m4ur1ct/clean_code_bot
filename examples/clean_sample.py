"""Example of cleaner structure: typed helpers, no globals, focused functions."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable


@dataclass
class ScoreTracker:
    """Keeps a simple in-memory score for demo purposes (prefer DI in real apps)."""

    value: int = 0

    def bump(self, delta: int) -> None:
        """Increase the tracked score by ``delta``."""
        self.value += delta


@dataclass
class ItemProcessor:
    """Encapsulates transformation rules for numeric items."""

    use_high_branch: bool
    skip_negative_when_other: bool
    cache: dict[str, int] = field(default_factory=dict)
    tracker: ScoreTracker = field(default_factory=ScoreTracker)

    def process_payload(self, payload: dict[str, Any]) -> int | None:
        """
        Compute a total from ``payload`` items, with simple caching by ``id``.

        Returns:
            Aggregated total, or ``None`` if the payload has no usable ``id``.
        """
        if not payload:
            return None
        key = str(payload.get("id", ""))
        if not key:
            return None
        if key in self.cache:
            self.tracker.bump(1)
            return self.cache[key]

        items: Iterable[int] = payload.get("items", [])
        transformed = [self._transform_one(x) for x in items]
        total = sum(transformed)

        extra = payload.get("extra")
        if extra is not None:
            total += int(extra)

        self.cache[key] = total
        self.tracker.bump(5)
        return total

    def _transform_one(self, item: int) -> int:
        """Apply branch-specific rules to a single item."""
        if self.use_high_branch:
            return item * 2 if item > 10 else item + 1
        if self.skip_negative_when_other and item < 0:
            return 0
        return item


def main() -> None:
    """Run a small demonstration."""
    processor = ItemProcessor(use_high_branch=True, skip_negative_when_other=False)
    sample = {"id": "a", "items": [1, 2, 15]}
    print(processor.process_payload(sample))
    print(processor.process_payload(sample))


if __name__ == "__main__":
    main()
