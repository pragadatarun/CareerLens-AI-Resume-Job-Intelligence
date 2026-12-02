"""Lightweight stage-by-stage timing profiler for CPU performance measurement."""

from __future__ import annotations

import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Iterator


@dataclass
class StageTiming:
    """Duration and metadata for a single processing stage."""

    stage: str
    duration_ms: float
    detail: str = ""


@dataclass
class PipelineProfiler:
    """Collects per-stage timings and cache hit statistics across a pipeline run."""

    timings: list[StageTiming] = field(default_factory=list)
    cache_hits: int = 0
    cache_misses: int = 0

    @contextmanager
    def measure(self, stage: str, detail: str = "") -> Iterator[None]:
        """Measure elapsed wall-clock milliseconds for a named pipeline stage."""
        start = time.perf_counter()
        try:
            yield
        finally:
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            self.timings.append(
                StageTiming(stage=stage, duration_ms=round(elapsed_ms, 2), detail=detail)
            )

    @property
    def total_ms(self) -> float:
        return round(sum(t.duration_ms for t in self.timings), 2)

    def as_dict(self) -> dict[str, float]:
        """Return a mapping of stage name -> duration_ms plus total_ms."""
        out: dict[str, float] = {}
        for item in self.timings:
            out[item.stage] = round(out.get(item.stage, 0.0) + item.duration_ms, 2)
        out["total_ms"] = self.total_ms
        return out

    def bottleneck(self) -> StageTiming | None:
        """Return the slowest individual stage, or None if no stages were measured."""
        if not self.timings:
            return None
        return max(self.timings, key=lambda t: t.duration_ms)
