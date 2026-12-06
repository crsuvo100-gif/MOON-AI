"""Regression guard: the tool dispatcher must use module-level implementations.

AgentEngine used to carry its own copies of the advanced tool handlers
(_tool_log_reader, _tool_http_request, _tool_git_ops, ...). Those copies are
dead: the registry is populated from module-level functions at import time and
``_execute_tool_call`` dispatches through ``self._tool_handlers`` only. They
also diverged from the live implementations (different parameter names,
different default actions, different return keys), so keeping them was a
behavioural trap rather than a convenience.
"""

from __future__ import annotations

import inspect
import types

import agent.engine as engine_module


def test_engine_class_has_no_tool_copies() -> None:
    leftovers = sorted(
        name for name in vars(engine_module.AgentEngine) if name.startswith("_tool_")
    )
    assert leftovers == [], f"dead/duplicated tool handlers on AgentEngine: {leftovers}"


def test_registered_handlers_are_module_level_functions() -> None:
    # The registry is populated on the shared default_engine at import time
    # (agent/engine.py: register_tool(...) calls); a bare AgentEngine() starts
    # empty by design, so assert against the instance the app actually uses.
    engine = engine_module.default_engine
    assert len(engine._tool_handlers) > 40
    for name, handler in engine._tool_handlers.items():
        assert not inspect.ismethod(handler), f"{name} resolved to a bound method"
        assert isinstance(handler, types.FunctionType), f"{name} is not a plain function"
        assert handler is getattr(engine_module, handler.__name__), (
            f"{name} handler {handler.__name__} is not the module-level function"
        )
        assert inspect.getsourcefile(handler) == engine_module.__file__, (
            f"{name} handler lives outside agent/engine.py"
        )


def test_registry_covers_every_module_tool() -> None:
    module_tools = {
        name
        for name in dir(engine_module)
        if name.startswith("_tool_") and inspect.isfunction(getattr(engine_module, name))
    }
    assert module_tools, "no _tool_* handlers found in agent.engine"
    assert set(engine_module.default_engine._tool_handlers) == {
        name[len("_tool_"):] for name in module_tools
    }