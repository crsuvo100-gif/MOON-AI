"""Per-call observability: spans, token/cost estimates, and simple metrics."""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field
from typing import Any, Callable

from .redaction import redact_mapping, redact_text


def estimate_tokens(text: str | None) -> int:
    """Cheap tokenizer estimate (4 chars/token, with a floor)."""
    if not text:
        return 0
    if isinstance(text, str):
        return max(1, (len(text) + 3) // 4)
    try:
        payload = json.dumps(text, ensure_ascii=False, default=str)
    except Exception:  # noqa: BLE001
        payload = str(text)
    return max(1, (len(payload) + 3) // 4)


def estimate_input_tokens(arguments: dict[str, Any]) -> int:
    return estimate_tokens(json.dumps(arguments, ensure_ascii=False, default=str))


def estimate_cost_usd(
    input_tokens: int,
    output_tokens: int,
    *,
    input_price_per_million: float = 0.0,
    output_price_per_million: float = 0.0,
) -> float:
    return round(
        input_tokens * input_price_per_million / 1_000_000
        + output_tokens * output_price_per_million / 1_000_000,
        10,
    )


@dataclass
class Span:
    trace_id: str
    span_id: str
    server: str
    tool: str
    name: str = "tool.call"
    phase: str = "call"
    status: str = "ok"
    started_at: float = field(default_factory=time.perf_counter)
    duration_ms: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    retries: int = 0
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def finish(self, *, status: str = "ok", error: str | None = None, **updates: Any) -> None:
        self.duration_ms = round((time.perf_counter() - self.started_at) * 1000, 3)
        self.status = status
        self.error = error
        for key, value in updates.items():
            setattr(self, key, value)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["error"] = redact_text(payload.get("error"))
        payload["metadata"] = redact_mapping(payload.get("metadata"))
        return payload


class Trace:
    """A lightweight trace with spans and an optional observer."""

    def __init__(
        self,
        trace_id: str | None = None,
        *,
        observer: Callable[[Span], None] | None = None,
    ) -> None:
        import uuid

        self.trace_id = trace_id or uuid.uuid4().hex[:16]
        self.observer = observer
        self.spans: list[Span] = []
        self.started_at = time.perf_counter()

    def start_span(
        self,
        *,
        server: str,
        tool: str,
        name: str = "tool.call",
        metadata: dict[str, Any] | None = None,
        trace_id: str | None = None,
    ) -> Span:
        import uuid

        span = Span(
            trace_id=trace_id or self.trace_id,
            span_id=uuid.uuid4().hex[:12],
            server=server,
            tool=tool,
            name=name,
            metadata=dict(metadata or {}),
        )
        self.spans.append(span)
        return span

    def record(self, span: Span) -> None:
        self.spans.append(span)
        if self.observer is not None:
            try:
                self.observer(span)
            except Exception:  # noqa: BLE001 - observability must not break tools
                pass

    def to_dict(self) -> dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "started_at": round(self.started_at, 3),
            "duration_ms": round((time.perf_counter() - self.started_at) * 1000, 3),
            "spans": [span.to_dict() for span in self.spans],
            "summary": summary_from_spans(self.spans),
        }


def summary_from_spans(spans: list[Span]) -> dict[str, Any]:
    errors = [span for span in spans if span.status != "ok"]
    return {
        "span_count": len(spans),
        "ok_count": len(spans) - len(errors),
        "error_count": len(errors),
        "total_ms": round(sum(span.duration_ms for span in spans), 3),
        "total_cost_usd": round(sum(span.cost_usd for span in spans), 10),
        "total_retries": sum(span.retries for span in spans),
        "tools": sorted({f"{span.server}__{span.tool}" for span in spans}),
    }


class Metrics:
    """Counter/histogram/bucket-free metrics with a Prometheus text exporter."""

    def __init__(self) -> None:
        self._counters: dict[str, float] = {}
        self._histograms: dict[str, list[float]] = {}

    def inc(self, name: str, value: float = 1.0, **labels: str) -> None:
        key = self._key(name, labels)
        self._counters[key] = self._counters.get(key, 0.0) + value

    def observe(self, name: str, value: float, **labels: str) -> None:
        key = self._key(name, labels)
        self._histograms.setdefault(key, []).append(float(value))

    def _key(self, name: str, labels: dict[str, str]) -> str:
        if not labels:
            return name
        rendered = ",".join(
            f'{key}="{str(labels[key]).replace(chr(34), chr(34) * 2)}"' for key in sorted(labels)
        )
        return f"{name}{{{rendered}}}"

    def counter(self, name: str, **labels: str) -> float:
        return self._counters.get(self._key(name, labels), 0.0)

    def histogram(self, name: str, **labels: str) -> list[float]:
        return list(self._histograms.get(self._key(name, labels), []))

    def snapshot(self) -> dict[str, Any]:
        return {
            "counters": dict(self._counters),
            "histograms": {name: values for name, values in self._histograms.items()},
        }

    def prometheus(self) -> str:
        lines: list[str] = []
        for name, value in sorted(self._counters.items()):
            lines.append(f"# TYPE {name} counter")
            lines.append(f"{name} {value:g}")
        for name, values in sorted(self._histograms.items()):
            lines.append(f"# TYPE {name} histogram")
            lines.append(f"{name}_count {len(values)}")
            lines.append(f"{name}_sum {sum(values):g}")
            for index, value in enumerate(values, start=1):
                lines.append(f'{name}_bucket{{{name}_index="{index}"}} {value:g}')
        return "\n".join(lines)


class Tracer:
    """Thin façade that owns a trace and metrics and records tool spans."""

    def __init__(
        self,
        *,
        metrics: Metrics | None = None,
        observer: Callable[[Span], None] | None = None,
        input_price_per_million: float = 0.0,
        output_price_per_million: float = 0.0,
    ) -> None:
        self.metrics = metrics or Metrics()
        self.observer = observer
        self.input_price_per_million = input_price_per_million
        self.output_price_per_million = output_price_per_million

    def trace(self, trace_id: str | None = None) -> Trace:
        return Trace(trace_id, observer=self.observer)

    def record_span(
        self,
        span: Span,
        *,
        input_tokens: int = 0,
        output_tokens: int = 0,
    ) -> None:
        span.input_tokens = input_tokens
        span.output_tokens = output_tokens
        span.cost_usd = estimate_cost_usd(
            input_tokens,
            output_tokens,
            input_price_per_million=self.input_price_per_million,
            output_price_per_million=self.output_price_per_million,
        )
        span.duration_ms = round(span.duration_ms, 3)
        self.metrics.inc("tool_calls_total", server=span.server, tool=span.tool, status=span.status)
        if span.status == "error":
            self.metrics.inc(
                "tool_errors_total", server=span.server, tool=span.tool, phase=span.phase
            )
        self.metrics.observe(
            "tool_latency_ms", span.duration_ms, server=span.server, tool=span.tool
        )
        self.metrics.inc(
            "tool_tokens_in_total", span.input_tokens, server=span.server, tool=span.tool
        )
        self.metrics.inc(
            "tool_tokens_out_total", span.output_tokens, server=span.server, tool=span.tool
        )
        self.metrics.inc("tool_cost_usd_total", span.cost_usd, server=span.server, tool=span.tool)
        self.metrics.inc("tool_retries_total", span.retries, server=span.server, tool=span.tool)
        if self.observer is not None:
            self.observer(span)
