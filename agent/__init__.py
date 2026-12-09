"""MOON-AI agent package.

Core engine, LLM adapters, memory and the tool registry live in
:mod:`agent.engine`.  This module makes ``agent`` a regular (importable)
package so it resolves to the checkout instead of any same-named third-party
or host package on ``sys.path``.
"""

__all__ = ["engine"]