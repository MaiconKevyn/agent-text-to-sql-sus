"""Medições por pergunta, sem armazenar mensagens, SQL ou credenciais."""

from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
from time import perf_counter

_events = ContextVar("events", default=None)
_local = ContextVar("local_stage", default=False)


@contextmanager
def collect():
    """Abra no worker que executa a pergunta. Cada escopo tem sua própria lista."""
    events = []
    token = _events.set(events)
    try:
        yield events
    finally:
        _events.reset(token)


def collecting():
    return _events.get() is not None


def timed(stage):
    """Tempo inclusivo. Consultas internas ao vínculo já contam no vínculo."""

    def decorate(func):
        @wraps(func)
        def call(*args, **kwargs):
            events = _events.get()
            if events is None or _local.get():
                return func(*args, **kwargs)
            token = _local.set(True)
            start = perf_counter()
            try:
                return func(*args, **kwargs)
            finally:
                _local.reset(token)
                events.append(
                    dict(stage=stage, elapsed_s=perf_counter() - start, cost_usd=0)
                )

        return call

    return decorate


def cost(model, tier, inputs, outputs, cached, writes, long_writes=0):
    """GPT-6 Luna Standard, USD por milhão. developers.openai.com/api/docs/pricing"""
    if model != "gpt-6-luna" or tier not in ("default", "standard"):
        return None
    if None in (inputs, outputs, cached, writes, long_writes):
        return None
    if (
        min(
            inputs - cached - writes, cached, outputs, writes - long_writes, long_writes
        )
        < 0
    ):
        return None
    regular, read, write, write12, output = (
        (0.10, 0.01, 0.125, 0.25, 0.50)
        if inputs <= 272_000
        else (0.20, 0.02, 0.25, 0.50, 0.75)
    )
    return (
        (inputs - cached - writes) * regular
        + cached * read
        + (writes - long_writes) * write
        + long_writes * write12
        + outputs * output
    ) / 1_000_000


def record(kwargs, response, start):
    events = _events.get()
    if events is None:
        return
    schema = kwargs.get("response_format", {}).get("json_schema", {}).get("name")
    stage = {"geracao_sql": "geracao", "correcao_sql": "reparo"}.get(
        schema, schema or "sintese"
    )
    usage = getattr(response, "usage", None)
    details = getattr(usage, "prompt_tokens_details", None)
    retention = getattr(details, "cache_write_tokens_details", None)
    inputs = getattr(usage, "prompt_tokens", None)
    outputs = getattr(usage, "completion_tokens", None)
    cached = getattr(details, "cached_tokens", None)
    writes = getattr(details, "cache_write_tokens", 0) if details else None
    long_writes = getattr(retention, "ttl_12h_tokens", 0)
    model = getattr(response, "model", None) or kwargs["model"]
    tier = getattr(response, "service_tier", None)
    events.append(
        dict(
            stage=stage,
            reasoning_effort=kwargs.get("reasoning_effort"),
            elapsed_s=perf_counter() - start,
            model=model,
            tier=tier,
            input_tokens=inputs,
            output_tokens=outputs,
            cached_tokens=cached,
            cache_write_tokens=writes,
            write_12h_tokens=long_writes,
            reasoning_tokens=getattr(
                getattr(usage, "completion_tokens_details", None),
                "reasoning_tokens",
                None,
            ),
            cost_usd=cost(model, tier, inputs, outputs, cached, writes, long_writes),
        )
    )


def measured_create(create, **kwargs):
    if not collecting():
        return create(**kwargs)
    start = perf_counter()
    response = None
    try:
        response = create(**kwargs)
        return response
    finally:
        record(kwargs, response, start)


def record_decision(data, start, choice, confidence):
    """Decisions usa input_tokens e não cobra pela saída. Não registrar o pedido."""
    events = _events.get()
    if events is None:
        return
    data = data if isinstance(data, dict) else {}
    usage = data.get("usage") or {}
    details = usage.get("input_tokens_details") or {}
    inputs = usage.get("input_tokens")
    cached = details.get("cached_tokens")
    writes = details.get("cache_write_tokens", 0)
    long_writes = (details.get("cache_write_tokens_details") or {}).get(
        "ttl_12h_tokens", 0
    )
    model = data.get("model", "gpt-6-luna")
    tier = data.get("service_tier") or "default"
    events.append(
        dict(
            stage="decisions",
            elapsed_s=perf_counter() - start,
            model=model,
            tier=tier,
            choice=choice,
            confidence=confidence,
            input_tokens=inputs,
            output_tokens=usage.get("output_tokens"),
            cached_tokens=cached,
            cache_write_tokens=writes,
            write_12h_tokens=long_writes,
            cost_usd=cost(model, tier, inputs, 0, cached, writes, long_writes),
        )
    )
