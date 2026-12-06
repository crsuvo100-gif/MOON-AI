# MOON-AI Program Reference

This document is generated from the Python AST by `scripts/generate_program_inventory.py`. The complete searchable function/class index is in `reports/moon_ai_function_inventory.json`.

**Scope:** 501 Python modules, 934 classes, 4812 functions/methods.

## Runtime databases

The two first-run warnings came from `main._cmd_doctor` checking for SQLite files without creating them. The doctor now initializes them through the real component constructors before reporting:

- `data/agents/agent_factory.db` → `app.agent_factory.store.AgentStore` → `_ensure_schema()`
- `data/executions.db` → `app.execution.ExecutionManager` → `_init_db()`

Both files are runtime state and stay ignored by git. They must not be committed; they are recreated automatically on any machine by `moon doctor` (which `scripts/setup_repo.py` already runs).

## Entry points

| Entry | Purpose |
| --- | --- |
| `main.py` | CLI dispatcher: `doctor`, `serve`, `terminal`, `agents`, `build`, `backup`, `verify` |
| `cli.py` | Legacy/companion CLI surface |
| `moon_terminal.py` | Interactive agent terminal |
| `moon_twin.py` | Digital-twin utilities |
| `app/main.py` | FastAPI HTTP application |
| `scripts/setup_repo.py` | Cross-platform GitHub bootstrap |
| `moon/build.py` | Release/build pipeline |

## By area

| Area | Classes + functions |
| --- | ---: |
| `agent` | 160 |
| `app` | 3863 |
| `apps` | 0 |
| `moon` | 31 |
| `plugins` | 3 |
| `root` | 84 |
| `scaffold` | 2 |
| `scripts` | 170 |
| `terminal` | 17 |
| `tests` | 1414 |
| `verify` | 2 |

## Module index

| Module | Area | Classes | Functions | Summary |
| --- | --- | ---: | ---: | --- |
| `.deep_check` | root | 0 | 1 | — |
| `.deep_probe_script` | root | 0 | 1 | — |
| `.probe_deep` | root | 0 | 1 | — |
| `.probe_pipeline` | root | 0 | 1 | — |
| `.probe_system_info` | root | 0 | 1 | — |
| `.verify_probe` | root | 0 | 1 | — |
| `agent/api` | agent | 1 | 29 | MOON Agent API — standalone API server for /api/moon-agent integration. Exposes: - POST /api/moon-agent — Proc |
| `agent/engine` | agent | 3 | 96 | MOON Agent — standalone agent engine with persona injection, per-prompt agent selection (agent: prefix), inten |
| `agent/llm` | agent | 1 | 10 | MOON LLM Client — Ollama-backed (OpenAI-compatible) LLM integration. Provides: - OllamaClient: wraps openai.As |
| `agent/memory` | agent | 1 | 19 | MOON Memory — SQLite-backed session memory store for MOON. Replicates Hermes state.py pattern: persistent sess |
| `app` | app | 0 | 0 | MOON-AI -- self-hosted autonomous AI agent with its own brain. |
| `app/agent_factory` | app | 0 | 0 | MOON-AI Agent Factory -- additive autonomous agent-generation subsystem. This package adds the *agent generati |
| `app/agent_factory/architect` | app | 2 | 3 | Agent Factory: Architect (design a new agent's spec before building). Produces a deterministic AgentSpec (id,  |
| `app/agent_factory/builder` | app | 3 | 3 | Agent Factory: Builder + Dependency Resolver (spec 15, 16). Builder: turns an AgentSpec into a real agent modu |
| `app/agent_factory/capability_analyzer` | app | 2 | 3 | Agent Factory: Capability Analyzer (spec 13 + MOON-AI Factory design). Analyzes a capability request, checks t |
| `app/agent_factory/dependency_resolver` | app | 0 | 0 | Agent Factory: Dependency Resolver component (spec 16 / agent_factory/dependency_resolver.py). Re-exports the  |
| `app/agent_factory/evaluator` | app | 2 | 1 | Agent Factory: Performance Evaluator (spec 28 + MOON-AI Factory design). Scores a generated agent with the wei |
| `app/agent_factory/factory` | app | 1 | 16 | MOON-AI Agent Factory pipeline (spec sections 13-15, 25, 43, 45, 57). Reuses existing, working MOON-AI compone |
| `app/agent_factory/generator` | app | 0 | 4 | Agent code generator (spec sections 13, 15, 43). Generates REAL, working agent code + a real pytest test from  |
| `app/agent_factory/lifecycle` | app | 2 | 6 | Agent lifecycle management (spec sections 14, 45, 57). Enable / disable / rollback generated agents. Rollback  |
| `app/agent_factory/models` | app | 8 | 6 | Agent Factory data models (spec sections 7, 8, 34, 39). Pure, dependency-light dataclasses so every generated  |
| `app/agent_factory/registrar` | app | 3 | 2 | Agent Factory: Registrar + Rollback (spec 14, 44, 45 + MOON-AI Factory). Registrar: writes the generated agent |
| `app/agent_factory/repair` | app | 0 | 0 | Agent Factory: Repair component (spec 29 / agent_factory/repair.py). Re-exports the RepairAgent implemented in |
| `app/agent_factory/reviewer` | app | 3 | 2 | Agent Factory: Security Reviewer + Repair Agent (spec 18, 29 + MOON-AI Factory). Security Reviewer: static che |
| `app/agent_factory/rollback` | app | 1 | 1 | Agent Factory: internal Rollback component (spec 45 + MOON-AI Factory). Thin wrapper over AgentLifecycle.rollb |
| `app/agent_factory/store` | app | 1 | 23 | Agent Factory SQLite store (spec section 39, subset). Initial low-resource deployment uses SQLite; the interfa |
| `app/agent_factory/tester` | app | 2 | 2 | Agent Factory: Tester (spec 43 + MOON-AI Factory design). Runs the generated agent's real pytest inside the sa |
| `app/agents` | app | 0 | 0 | Agent implementations. Public surface for MOON-AI's agent layer. Two complementary contracts live here, delibe |
| `app/agents/advanced` | app | 0 | 0 | Advanced agent system — professional-grade agent infrastructure. Provides multi-stage pipeline, blackboard coo |
| `app/agents/advanced/blackboard` | app | 2 | 15 | blackboard.py — shared blackboard architecture for multi-agent coordination. Professional multi-agent systems  |
| `app/agents/advanced/causal_reasoning` | app | 9 | 23 | causal_reasoning.py — causal inference and root cause analysis. Professional AI agents reason about cause and  |
| `app/agents/advanced/context_reasoning` | app | 8 | 23 | context_reasoning.py — situational awareness and contextual reasoning. Professional AI agents understand and r |
| `app/agents/advanced/context_sharing` | app | 2 | 12 | context_sharing.py — inter-agent context sharing and memory. Professional AI assistants share context between  |
| `app/agents/advanced/coordination` | app | 5 | 16 | coordination.py — multi-agent coordination protocols. Professional AI assistants coordinate multiple agents wo |
| `app/agents/advanced/creative_thinking` | app | 6 | 16 | creative_thinking.py — creative ideation and divergent thinking. Professional AI agents generate novel ideas,  |
| `app/agents/advanced/debate` | app | 6 | 13 | debate.py — multi-agent debate system for adversarial reasoning. Professional AI agents use debate to stress-t |
| `app/agents/advanced/decision_making` | app | 9 | 18 | decision_making.py — structured decision analysis and optimization. Professional AI agents make complex decisi |
| `app/agents/advanced/error_recovery` | app | 5 | 11 | error_recovery.py — agent error detection and recovery. Professional AI assistants handle errors gracefully wi |
| `app/agents/advanced/evolution` | app | 6 | 17 | evolution.py — agent self-evolution and strategy optimization. Professional AI agents evolve over time by anal |
| `app/agents/advanced/learning` | app | 3 | 11 | learning.py — agent self-learning from outcomes. Professional AI assistants learn from their successes and fai |
| `app/agents/advanced/lifecycle` | app | 4 | 14 | lifecycle.py — agent lifecycle management with state machine. Professional AI agents have well-defined lifecyc |
| `app/agents/advanced/memory_reasoning` | app | 7 | 18 | memory_reasoning.py — memory-based reasoning and experience learning. Professional AI agents leverage past exp |
| `app/agents/advanced/negotiation` | app | 7 | 16 | negotiation.py — multi-agent negotiation and consensus building. Professional AI agents negotiate to resolve c |
| `app/agents/advanced/orchestrator` | app | 1 | 26 | orchestrator.py — advanced agent system orchestrator. Ties together all advanced agent modules (pipeline, blac |
| `app/agents/advanced/performance` | app | 3 | 8 | performance.py — agent performance tracking and scoring. Professional AI assistants track agent performance ac |
| `app/agents/advanced/pipeline` | app | 3 | 6 | pipeline.py — multi-stage agent pipeline with stage chaining. Professional AI assistants process tasks through |
| `app/agents/advanced/skill_reasoning` | app | 9 | 21 | skill_reasoning.py — skill discovery, selection, and composition. Professional AI agents reason about their ca |
| `app/agents/advanced/state_manager` | app | 2 | 14 | state_manager.py — agent state persistence and recovery. Professional AI assistants maintain persistent state  |
| `app/agents/advanced/supervision` | app | 5 | 29 | Multi-agent execution modes, task graph, and supervision (spec 29, 30, 31). MOON-AI must run multi-agent work  |
| `app/agents/advanced/tool_optimizer` | app | 3 | 13 | tool_optimizer.py — agent tool usage optimization. Professional AI assistants optimize which tools they use an |
| `app/agents/advanced/workflow` | app | 2 | 7 | Professional agent workflow — integrates all advanced agent modules into a cohesive multi-stage execution pipe |
| `app/agents/base` | app | 1 | 8 | Base agent: wraps an AgentBrain with a run loop. |
| `app/agents/base_runtime` | app | 3 | 19 | Base Agent runtime (spec section 7: common agent interface). This is the REAL base class every MOON-AI agent c |
| `app/agents/communication_protocol` | app | 3 | 13 | Agent Communication Protocol (spec 24, 25). Formal message types for agent-to-agent and agent-to-Main-Brain co |
| `app/agents/health_monitor` | app | 3 | 21 | Agent Health Monitor (spec 19). Per-agent health tracking: availability, latency, error state, resource usage. |
| `app/agents/memory_agent` | app | 1 | 2 | Memory agent: specializes in indexing + recalling knowledge. |
| `app/agents/professional` | app | 0 | 0 | Professional Agent System — advanced agent capabilities. Provides professional-grade agent features: - Communi |
| `app/agents/professional/adaptive_prompts` | app | 5 | 10 | Adaptive Prompts — dynamic prompt engineering. Automatically adjusts system prompts, temperature, and token bu |
| `app/agents/professional/communication_bus` | app | 4 | 12 | Agent Communication Bus — event-driven inter-agent communication. Provides a publish/subscribe system for agen |
| `app/agents/professional/execution_analytics` | app | 5 | 9 | Execution Analytics — real-time performance monitoring. Tracks agent execution metrics, identifies bottlenecks |
| `app/agents/professional/knowledge_graph` | app | 6 | 12 | Knowledge Graph — integrated knowledge representation. Maintains a lightweight knowledge graph of entities, re |
| `app/agents/professional/multi_model_consensus` | app | 5 | 12 | Multi-Model Consensus — critical decision validation. For important decisions, queries multiple LLM backends a |
| `app/agents/professional/proactive_suggestions` | app | 5 | 13 | Proactive Suggestions — anticipates user needs. Analyzes conversation context, user behavior patterns, and tas |
| `app/agents/professional/professional_orchestrator` | app | 1 | 13 | Professional Agent Orchestrator — ties all professional systems together. Coordinates communication, task sche |
| `app/agents/professional/quality_gate` | app | 5 | 11 | Output Quality Gate — multi-stage output validation. Validates agent output through multiple quality stages be |
| `app/agents/professional/self_healing` | app | 6 | 15 | Self-Healing System — proactive fault detection and recovery. Monitors agent health, detects failures, and aut |
| `app/agents/professional/session_continuity` | app | 4 | 10 | Session Continuity — cross-session context management. Maintains context across multiple conversation sessions |
| `app/agents/professional/task_queue` | app | 4 | 16 | Professional Task Queue — priority-based task scheduling. Provides a priority queue for agent tasks with sched |
| `app/agents/registry` | app | 2 | 15 | Structured Agent Registry (spec sections 7, 8, 12, 39 + MOON-AI 40-agent spec). This is ADDITIVE: it does NOT  |
| `app/agents/spec_agents` | app | 0 | 2 | MOON-AI 40-Agent spec roster (additive). Registers the 40 functional agent roles from the MOON-AI Multi-Agent  |
| `app/agents/specialist` | app | 0 | 0 | Specialist Agent Modules — dedicated domain-specific agents. Each specialist agent extends BaseAgent with doma |
| `app/agents/specialist/github_agent` | app | 8 | 15 | GitHub Agent — dedicated GitHub repository management and workflow. Extends BaseAgent with domain-specific cap |
| `app/agents/specialist/security_agent` | app | 7 | 13 | Security Agent — dedicated security assessment and pentest coordination. Extends BaseAgent with domain-specifi |
| `app/agents/specialist/web_agent` | app | 4 | 12 | Web Agent — dedicated web browsing, scraping, and API interaction. Extends BaseAgent with domain-specific capa |
| `app/agents/supervision_dashboard` | app | 4 | 14 | Agent Supervision Dashboard (spec 41). Terminal integration for multi-agent supervision. Displays: MOON-AI STA |
| `app/api` | app | 0 | 0 | HTTP + WebSocket API. |
| `app/api/gateway` | app | 0 | 18 | Gateway API surface -- REST + WebSocket gateway for MOON-AI's connection layer. Everything the agent-facing :c |
| `app/api/interface` | app | 0 | 12 | MOON Application Runtime Interface. Stable Application Interface between the terminal layer (CYCLONE) and the  |
| `app/api/terminal` | app | 0 | 19 | Terminal control surface (MOON Application Interface for the terminal). Stable command surface that CYCLONE's  |
| `app/brain` | app | 0 | 0 | The agent's cognition core (the "brain"). |
| `app/brain/advanced` | app | 0 | 0 | Advanced brain system — professional-grade agent cognition. Provides ReAct reasoning, DAG planning, working me |
| `app/brain/advanced/brain_orchestrator` | app | 2 | 8 | Unified brain orchestrator — ties all advanced brain modules together. Coordinates ReAct reasoning, DAG planni |
| `app/brain/advanced/cognitive_loop` | app | 2 | 11 | Professional cognitive loop — integrates ReAct reasoning, working memory, context compression, and tool compos |
| `app/brain/advanced/context_compressor` | app | 2 | 7 | Context window compression and summarization for agent cognition. Compresses long conversation histories, tool |
| `app/brain/advanced/dag_planner` | app | 4 | 8 | DAG-based task planning with dependency resolution. Builds a directed acyclic graph of subtasks, resolves depe |
| `app/brain/advanced/goal_tracker` | app | 3 | 14 | Goal tracking and progress monitoring for agent cognition. Tracks hierarchical goals (long-term → short-term → |
| `app/brain/advanced/metacognition` | app | 4 | 11 | Metacognitive monitoring and control for agent cognition. Tracks the agent's own cognitive state: confidence,  |
| `app/brain/advanced/react` | app | 4 | 8 | ReAct (Reasoning + Acting) loop for professional agent cognition. Implements the classic ReAct pattern: Though |
| `app/brain/advanced/reflection` | app | 3 | 9 | Deep reflection and self-critique for agent cognition. Implements multi-level reflection: task-level (did I so |
| `app/brain/advanced/tool_composer` | app | 4 | 7 | Tool composition and chaining for agent cognition. Enables the agent to compose multiple tools into chains, wh |
| `app/brain/advanced/uncertainty` | app | 3 | 9 | Uncertainty estimation and confidence calibration for agent cognition. Estimates uncertainty in agent outputs  |
| `app/brain/advanced/working_memory` | app | 2 | 13 | Working memory with attention and decay for agent cognition. Implements a bounded working memory that tracks i |
| `app/brain/advanced_conflict` | app | 6 | 12 | Advanced Conflict Resolution — LLM-based verification and semantic conflict detection. Extends the basic Confl |
| `app/brain/agent_brain` | app | 2 | 14 | agent_brain.py -- each agent's OWN brain, connected to MOON-AI's main brain. Every agent gets an isolated Work |
| `app/brain/agent_model_manager` | app | 1 | 12 | agent_model_manager.py -- every agent runs on its OWN AI model. Per the system spec, each MOON-AI agent should |
| `app/brain/agent_registry` | app | 0 | 5 | agent_registry.py -- MOON-AI's expanded advanced agent roster. Each agent has a role, a tool scope, and a spec |
| `app/brain/agents` | app | 0 | 0 | Per-agent brain wiring helpers. |
| `app/brain/aggregator` | app | 7 | 14 | Result aggregation + conflict resolution (spec sections 26, 27, 28, 39). MOON-AI's orchestrator collects resul |
| `app/brain/build_all` | app | 2 | 39 | build_all.py -- MOON's comprehensive subsystem builder. build_all() is the single entry point that: 1. DISCOVE |
| `app/brain/context_budget` | app | 2 | 11 | Context Budget Enforcer (spec 49). Every Agent Brain must have context limits. Before inference, calculate: SY |
| `app/brain/context_builder` | app | 1 | 3 | ContextBuilder -- assembles the message list for a task. |
| `app/brain/distributed_execution` | app | 7 | 19 | Distributed Execution — parallel agent execution with resource awareness. Provides: - AgentPool: manages a poo |
| `app/brain/e2e_verification` | app | 4 | 7 | End-to-End Multi-Agent Verification (spec 56). Verifies that the full multi-agent pipeline works: USER -> MAIN |
| `app/brain/error_recovery` | app | 1 | 2 | ErrorRecovery -- bounded retry policy for failures. |
| `app/brain/intent_detector` | app | 0 | 2 | intent_detector.py -- classify a user prompt into one of MOON-AI's intents. This powers intent detection / rou |
| `app/brain/knowledge_consolidator` | app | 1 | 9 | knowledge_consolidator.py -- MOON-AI's autonomous self-learning loop. After every interaction MOON-AI consolid |
| `app/brain/lock` | app | 1 | 4 | SessionLock -- MOON-AI Security Lock Mode (starts unlocked). |
| `app/brain/memory_manager` | app | 1 | 18 | memory_manager.py -- coordinates short/long-term memory and knowledge base. Enhanced with unified search, memo |
| `app/brain/orchestrator` | app | 1 | 45 | orchestrator.py -- the agent's "brain" coordinator. Wires together every cognitive module, the model service,  |
| `app/brain/output_formatter` | app | 1 | 2 | OutputFormatter -- normalizes final answers and synthesizes multi-agent results. Two responsibilities: * :meth |
| `app/brain/pipeline` | app | 1 | 3 | Pipeline -- sequential stage runner for a task. |
| `app/brain/planner` | app | 1 | 2 | planner.py -- decomposes a goal into an ordered plan of sub-steps. Real LLM-driven planning with a safe offlin |
| `app/brain/prompt_manager` | app | 1 | 3 | PromptManager -- loads system/role prompts. |
| `app/brain/prompt_tuner` | app | 0 | 3 | prompt_tuner.py -- MOON-AI's self-improvement loop for agent personas. Lessons extracted from interactions (co |
| `app/brain/reasoning` | app | 1 | 2 | reasoning.py -- structured chain-of-thought reasoning over the LLM. Provides a real reasoning pass (analysis - |
| `app/brain/recovery_policy` | app | 4 | 4 | Failure recovery decision policy (spec 36). When Agent A fails, the Main Brain must CHOOSE what to do rather t |
| `app/brain/safety_validator` | app | 1 | 2 | SafetyValidator -- gates dangerous operations. |
| `app/brain/self_reflection` | app | 2 | 2 | self_reflection.py -- reviews an answer and suggests concrete improvements. Real LLM-driven reflection: judges |
| `app/brain/synthesis` | app | 3 | 10 | Result Synthesis Pipeline (spec 39). After agents finish: RAW RESULTS -> RESULT NORMALIZATION -> EVIDENCE EXTR |
| `app/brain/tool_manager` | app | 2 | 5 | ToolManager -- registry-backed tool dispatch with safety gating. |
| `app/brain/validator` | app | 2 | 2 | Validator -- checks a final answer for basic sanity. |
| `app/capability` | app | 0 | 0 | Capability system -- MOON-AI's autonomous capability-management subsystem. ADDITIVE: this package never replac |
| `app/capability/dependency_analyzer` | app | 1 | 4 | DependencyAnalyzer -- inspect a repo / manifest and resolve requirements. Reads common manifest files (package |
| `app/capability/github_retriever` | app | 2 | 7 | GitHubRetriever -- search, inspect, and trust-evaluate repositories. REUSES existing MOON-AI GitHub integratio |
| `app/capability/installer` | app | 2 | 9 | InstallationManager -- safe, supported-package-manager installs. Acquisition priority (per spec): 1. existing  |
| `app/capability/manager` | app | 2 | 11 | CapabilityManager -- orchestrates MOON-AI's autonomous acquisition loop. Wires together the registry, permissi |
| `app/capability/marketplace` | app | 2 | 11 | Capability Marketplace (V13 section 38) -- additive capability catalog. The marketplace is a *catalog and appr |
| `app/capability/permission_manager` | app | 2 | 5 | PermissionManager -- minimal default permissions + policy/approval levels. Capability permissions are granular |
| `app/capability/registry` | app | 2 | 14 | CapabilityRegistry -- persistent, session-surviving capability store. Layout (under <repo>/capabilities/): cap |
| `app/capability/sandbox` | app | 2 | 14 | SandboxExecutor -- run installs/tests with isolation best-effort. Uses the best available isolation runtime wi |
| `app/capability/self_repair` | app | 2 | 4 | SelfRepairEngine -- bounded recovery for recoverable acquisition errors. Flow: ERROR -> DIAGNOSE -> KNOWN/MISS |
| `app/capability/tool` | app | 1 | 4 | CapabilityManagerTool -- exposes the Capability Manager to MOON-AI's tool layer. This is the agent-facing tool |
| `app/capability/verification` | app | 2 | 3 | VerificationEngine -- prove an acquired capability actually works. Runs a non-destructive health test appropri |
| `app/config` | app | 0 | 0 | Application configuration package. |
| `app/config/constants` | app | 1 | 0 | Shared constants and enums for MOON-AI. |
| `app/config/env_guard` | app | 0 | 1 | env_guard.py -- decontaminate the process environment at launch. When MOON-AI is launched from a shell that ha |
| `app/config/logging` | app | 0 | 2 | Centralised logging configuration for MOON-AI. |
| `app/config/model_config` | app | 2 | 2 | Model/embedding configuration derived from :class:`Settings`. |
| `app/config/settings` | app | 1 | 3 | settings.py -- application settings via pydantic-settings. Loads configuration from environment variables and/ |
| `app/connector` | app | 0 | 0 | Global Connector -- MOON-AI can connect to anything, with permission. ADDITIVE: MOON-AI can now reach OUT to t |
| `app/connector/acp` | app | 3 | 14 | Optional, permission-gated Agent Client Protocol subprocess connector. |
| `app/connector/connectors` | app | 5 | 26 | Concrete connector clients -- real, working network bridges. Each connector performs an ACTUAL outbound call ( |
| `app/connector/cyclone_router` | app | 9 | 34 | CYCLONE-compatible /api router. Mounts a native CYCLONE-compatible frontend API surface on top of real MOON co |
| `app/connector/gateway` | app | 3 | 28 | ConnectionGateway -- MOON-AI's persistent, permission-gated connection registry. Lets MOON-AI remember and reu |
| `app/connector/hub` | app | 2 | 14 | IntegrationHub -- MOON-AI's integration catalog + lifecycle owner (spec sections 4, 6, 14, 15, 18, 24). OWNERS |
| `app/connector/manifest` | app | 1 | 5 | Validation for declarative, non-authoritative connected-agent manifests. |
| `app/connector/permission` | app | 2 | 3 | Connector permission manager -- least-privilege egress control. Reuses the Capability system's PermissionManag |
| `app/connector/tool` | app | 1 | 12 | GlobalConnectorTool -- MOON-AI's agent-facing global-connection tool. ADDITIVE: exposes the ConnectionGateway  |
| `app/connector/universal_agent_connector` | app | 18 | 81 | Universal Agent Connector + HERMES Integration. Additive, non-destructive Phase 1 implementation for MOON V13. |
| `app/context` | app | 0 | 0 | Context retrieval facade. |
| `app/context/advanced` | app | 0 | 0 | Advanced context self-function system for MOON-AI. Every agent, brain, and tool can use this package to manage |
| `app/context/advanced/context_analytics` | app | 2 | 14 | ContextAnalytics — analytics and insights for context usage. Every professional AI assistant needs to understa |
| `app/context/advanced/context_awareness` | app | 3 | 6 | ContextAwareness — self-monitoring and context state awareness. Every professional AI assistant needs to be aw |
| `app/context/advanced/context_compressor` | app | 3 | 10 | ContextCompressor — compresses context when the window is full. Every professional AI assistant needs to compr |
| `app/context/advanced/context_injector` | app | 3 | 17 | ContextInjector — injects context into LLM prompts with formatting control. Every professional AI assistant ne |
| `app/context/advanced/context_lifecycle` | app | 3 | 12 | ContextLifecycle — manages the lifecycle of context items. Every professional AI assistant needs to manage con |
| `app/context/advanced/context_orchestrator` | app | 2 | 18 | ContextOrchestrator — unified context self-function orchestrator. This is the central orchestrator that ties t |
| `app/context/advanced/context_retriever` | app | 2 | 4 | ContextRetriever — intelligent context retrieval with semantic search. Every professional AI assistant needs t |
| `app/context/advanced/context_window` | app | 3 | 18 | ContextWindow — manages a token-budgeted context window. Every professional AI assistant needs to manage its c |
| `app/context/retriever` | app | 1 | 2 | ContextRetriever -- unifies history, semantic search, and galaxy retrieval. |
| `app/core` | app | 0 | 0 | MOON-AI Core package (spec section 6: core/). Compatibility layer surfacing the real brain/config/runtime at t |
| `app/core/brain` | app | 0 | 0 | Brain (spec 6: core/brain.py). The real brain is the Orchestrator. |
| `app/core/config` | app | 0 | 0 | Config (spec 6: core/config.py). |
| `app/core/lifecycle` | app | 0 | 0 | Lifecycle (spec 6: core/lifecycle.py). Re-exports the Agent Factory lifecycle (additive; the real generated-ag |
| `app/core/runtime` | app | 0 | 0 | Runtime (spec 6: core/runtime.py). Re-exports the runtime integration spine. |
| `app/cyclone` | app | 0 | 6 | Real Cyclone bridge for MOON-AI. Reuse the existing apps/cyclone/ source tree instead of shipping a fabricated |
| `app/evaluation` | app | 0 | 0 | MOON-AI Evaluation package (spec section 6: evaluation/, section 28). Compatibility layer re-exporting the rea |
| `app/evaluation/benchmarks` | app | 0 | 0 | Benchmarks (spec 6: evaluation/benchmarks.py). Reuses EvaluationEngine history. |
| `app/evaluation/evaluator` | app | 0 | 0 | Evaluator (spec 6: evaluation/evaluator.py). |
| `app/evaluation/regression` | app | 0 | 0 | Regression (spec 6: evaluation/regression.py). Reuses EvaluationEngine history. |
| `app/evaluation/scoring` | app | 0 | 0 | Scoring (spec 6: evaluation/scoring.py). Reuses EvaluationEngine weighted score. |
| `app/execution` | app | 4 | 10 | Execution subsystem (spec sections 31, 32). An asynchronous job system with persistence so the runtime can rec |
| `app/improvement` | app | 5 | 18 | Self-improvement subsystem (spec sections 23, 26, 29, 51 PHASE 5). MOON-AI must NOT silently rewrite itself (s |
| `app/knowledge` | app | 0 | 0 | Knowledge subsystem (galaxy). |
| `app/knowledge/galaxy` | app | 2 | 4 | knowledge/galaxy.py -- a lightweight knowledge graph ("galaxy"). Nodes are concepts/tools; edges are relations |
| `app/knowledge/skills_library` | app | 0 | 1 | skills_library.py -- index the bundled Hermes skill corpus into MOON-AI's KB. The corpus under skills/ (copied |
| `app/learning` | app | 4 | 10 | Learning subsystem (spec sections 20, 23, 25, 26). Implements the learning flow (spec 23): goal -> curriculum  |
| `app/mcp_servers` | app | 0 | 0 | — |
| `app/mcp_servers/github_mcp` | app | 0 | 9 | github_mcp.py -- MOON-AI's GitHub-sourced MCP stdio server. A stdio MCP program that MOON connects to (via MCP |
| `app/memory` | app | 0 | 0 | Memory subsystem: short/long-term, episodic, semantic, working memory. Includes layer registry, local and clou |
| `app/memory/advanced` | app | 0 | 0 | Advanced memory system -- unified search, consolidation, proactive surfacing, reasoning, conflict resolution,  |
| `app/memory/advanced/analytics` | app | 2 | 12 | Memory analytics -- track and report memory system health. Professional AI assistants monitor their memory sys |
| `app/memory/advanced/association_engine` | app | 3 | 12 | Association engine -- build semantic associations between memories. Professional AI assistants don't just stor |
| `app/memory/advanced/clustering` | app | 2 | 16 | Memory clustering -- group related memories into clusters. Professional AI assistants organize memories into m |
| `app/memory/advanced/compaction` | app | 2 | 9 | Memory compaction -- compress older memories to free context space. Professional AI assistants manage limited  |
| `app/memory/advanced/conflict_resolver` | app | 3 | 23 | Memory conflict resolver -- detect and resolve contradictions. Professional AI assistants encounter conflictin |
| `app/memory/advanced/consolidation` | app | 1 | 8 | Memory consolidation pipeline -- moves important memories across subsystems. Professional AI assistants don't  |
| `app/memory/advanced/deduplication` | app | 4 | 10 | Deduplication -- find and merge duplicate memories. Professional AI assistants accumulate duplicate memories o |
| `app/memory/advanced/forgetting_curve` | app | 3 | 18 | Forgetting curve -- Ebbinghaus-based memory decay modeling. Professional AI assistants model human memory deca |
| `app/memory/advanced/importance_scorer` | app | 2 | 15 | Memory importance scorer -- multi-signal importance scoring. Professional AI assistants don't treat all memori |
| `app/memory/advanced/lifecycle` | app | 3 | 12 | Memory lifecycle manager -- promotion, decay, archival, and deletion. Professional AI assistants manage memory |
| `app/memory/advanced/memory_exporter` | app | 2 | 9 | Memory exporter -- export memories to various formats. Professional AI assistants need to export their memorie |
| `app/memory/advanced/memory_validator` | app | 3 | 15 | Memory validator -- validate memory consistency and quality. Professional AI assistants need to ensure their m |
| `app/memory/advanced/orchestrator` | app | 1 | 10 | Advanced Memory Orchestrator -- ties all advanced memory features together. This is the main entry point for t |
| `app/memory/advanced/proactive_memory` | app | 2 | 7 | Proactive memory surfacing -- automatically surface relevant memories. Professional AI assistants don't wait t |
| `app/memory/advanced/query_planner` | app | 4 | 13 | Query planner -- plan complex multi-step memory queries. Professional AI assistants often need to answer quest |
| `app/memory/advanced/reasoning` | app | 3 | 14 | Memory reasoning engine -- deductive, inductive, and abductive reasoning. Professional AI assistants don't jus |
| `app/memory/advanced/recommendation` | app | 2 | 15 | Memory recommendation engine -- proactive memory suggestions. Professional AI assistants don't just retrieve m |
| `app/memory/advanced/session_continuity` | app | 2 | 12 | Cross-session continuity -- maintain memory across restarts. Professional AI assistants remember what happened |
| `app/memory/advanced/summarization` | app | 2 | 15 | Memory summarization -- generate concise summaries of memory content. Professional AI assistants need to summa |
| `app/memory/advanced/temporal_reasoning` | app | 3 | 18 | Temporal reasoning -- reason about memory over time. Professional AI assistants understand that knowledge chan |
| `app/memory/advanced/unified_search` | app | 2 | 4 | Unified search across ALL memory types with combined relevance ranking. Professional AI assistants search acro |
| `app/memory/api` | app | 0 | 18 | Memory API router (spec 29, 30, 45, 51). Mounts the cognitive memory surface on MOON-AI's EXISTING FastAPI app |
| `app/memory/backup` | app | 1 | 13 | Memory backup / export / import (spec 46, 47, 48, 49). Rules enforced here: * spec 48: secrets are NEVER expor |
| `app/memory/candidate` | app | 3 | 11 | Memory candidate pipeline (spec 11, 13, 42, 69). "Do not save everything." Every potential memory passes throu |
| `app/memory/cloud_store` | app | 1 | 26 | Cloud memory store backed by PostgreSQL via asyncpg. Replaces the in-memory stub with a real, persistent, asyn |
| `app/memory/cognitive` | app | 1 | 18 | Cognitive MemoryManager -- the single controlled interface (spec 28, 61, 62). Spec 61: agents must NOT touch d |
| `app/memory/commands` | app | 0 | 2 | Explicit natural-language memory commands (spec 12). "Remember this...", "Save this...", "Forget this...", "De |
| `app/memory/compression` | app | 0 | 8 | Compression utilities for long transcripts and memory content. Intelligent compression with multiple strategie |
| `app/memory/context_engine` | app | 4 | 14 | Context Engine (spec 24, 25, 67, 77). Spec 89 is the governing constraint: MEMORY MUST SUPPORT THE BRAIN. THE  |
| `app/memory/conversation_history` | app | 2 | 24 | Conversation history (rolling transcript for a session). Enhanced with token tracking, session persistence, se |
| `app/memory/enhanced_long_term` | app | 2 | 22 | enhanced_long_term.py -- Long-term memory with semantic search, importance scoring, recency decay, and access- |
| `app/memory/enhanced_short_term` | app | 2 | 11 | enhanced_short_term.py -- Short-term memory with automatic promotion to LTM. Professional AI assistants don't  |
| `app/memory/episodic_memory` | app | 2 | 13 | episodic_memory.py -- Episodic Memory (past task trajectories). Enhanced implementation with episode consolida |
| `app/memory/factory` | app | 0 | 1 | Factory for selecting the appropriate memory store backend. Environment variable ``MOON-AI_MEMORY_BACKEND`` de |
| `app/memory/health` | app | 2 | 12 | Memory health + terminal status (spec 50, 51, 59). Spec 59 asks the terminal to be able to show: MOON-AI MEMOR |
| `app/memory/knowledge_base` | app | 1 | 9 | knowledge_base.py -- curated, indexed knowledge store (RAG). Enhanced implementation with document chunking, m |
| `app/memory/layers` | app | 1 | 0 | Memory layer definitions and retention policies. This module formalises the cognitive memory layers described  |
| `app/memory/long_term` | app | 1 | 9 | long_term.py -- persistent long-term memory (disk-backed JSONL). Long-term memory persists facts/documents acr |
| `app/memory/memory_cache` | app | 1 | 9 | Simple TTL cache for repeated retrievals. Enhanced implementation with LRU+TTL hybrid eviction, prefetching, a |
| `app/memory/memory_graph` | app | 3 | 21 | memory_graph.py -- Associative memory graph for linking related memories. Professional AI assistants build ass |
| `app/memory/memory_maintenance` | app | 1 | 11 | memory_maintenance.py -- Periodic memory maintenance tasks. Professional AI assistants regularly maintain thei |
| `app/memory/memory_stats` | app | 2 | 9 | memory_stats.py -- Memory system statistics and analytics. Professional AI assistants track memory health: how |
| `app/memory/policy` | app | 2 | 6 | MemoryPolicyEngine – enforces read/write/delete permissions based on scope, ownership, and trust. The engine i |
| `app/memory/record` | app | 6 | 4 | Cognitive memory record model (spec 7, 5, 6, 8, 9, 10). The existing ``MemoryEntry`` (app/models/memory.py) is |
| `app/memory/retrieval` | app | 3 | 17 | Hybrid memory retrieval (spec 19, 20, 21, 22, 54). Spec 20 is explicit: do NOT rely on vector similarity alone |
| `app/memory/security` | app | 1 | 6 | Secret detection + separation (spec 43, 44, 45, 76). Spec 43 is explicit: passwords, API keys, SSH private key |
| `app/memory/semantic_search` | app | 1 | 5 | Semantic search facade over the knowledge base + history. Enhanced implementation with embedding-based search, |
| `app/memory/short_term` | app | 2 | 16 | Short-term (recent-context) memory. Enhanced implementation with semantic clustering, importance scoring, rece |
| `app/memory/store` | app | 2 | 44 | Local-first SQLite memory store (spec 26, 28, 52, 71). Supports per‑memory‑type database files. Each logical m |
| `app/memory/sync` | app | 9 | 27 | Sync engine + conflict resolution + change log (spec 31-39, 57, 58). Local-first: MOON-AI must keep working wi |
| `app/memory/task_ledger` | app | 1 | 11 | task_ledger.py -- local task ledger (spec 61/62/63 extended). Durable, source-folder-backed task ledger. Every |
| `app/memory/task_record` | app | 3 | 16 | task_record.py -- task lifecycle record (spec 61/62/63). Pure conversion layer between :class:`TaskRecord` (th |
| `app/memory/vector_db` | app | 1 | 7 | In-memory vector store (cosine similarity). Memory notes (this is the single biggest consumer of MOON-AI's RSS |
| `app/memory/vector_store` | app | 4 | 21 | Pluggable vector store (spec sections 39, 40). The interface is intentionally backend-agnostic so the architec |
| `app/memory/working_memory` | app | 2 | 19 | Working memory -- transient scratch space per agent brain. Advanced implementation with attention mechanisms,  |
| `app/models` | app | 0 | 0 | Data models for MOON-AI. |
| `app/models/agent` | app | 1 | 0 | Agent card / registry models. |
| `app/models/memory` | app | 1 | 2 | Memory entry model for persistent stores. |
| `app/models/message` | app | 1 | 4 | Conversation message model. |
| `app/models/task` | app | 1 | 5 | Task model -- the unit of work MOON-AI executes. |
| `app/orchestrator` | app | 0 | 0 | MOON-AI Orchestrator package (spec section 6: orchestrator/). This is a COMPATIBILITY LAYER. The real orchestr |
| `app/orchestrator/goal_manager` | app | 0 | 0 | Goal Manager (spec sections 6, 34: orchestrator/goal_manager.py). Re-exports the real GoalManager/Goal from ap |
| `app/orchestrator/planner` | app | 0 | 0 | Planner (spec sections 11, 6: orchestrator/planner.py). MOON-AI's orchestrator already builds dependency-aware |
| `app/orchestrator/router` | app | 0 | 0 | Agent Router (spec sections 12, 6: orchestrator/router.py). Re-exports the real AgentRouter from app.runtime.a |
| `app/orchestrator/task_analyzer` | app | 0 | 0 | Task Analyzer (spec sections 10, 6: orchestrator/task_analyzer.py). Re-exports the real TaskAnalyzer/GoalSpec  |
| `app/research` | app | 3 | 6 | Sourced research pipeline (Phase 2). Workflow: QUESTION -> RESEARCH PLAN -> SEARCH -> SOURCE DISCOVERY -> SOUR |
| `app/runtime` | app | 0 | 0 | MOON-AI runtime subsystems (spec sections 3, 9, 10, 12, 28, 30, 41, 46, 57). Additive integration layer that f |
| `app/runtime/agent_router` | app | 1 | 8 | AgentRouter (spec section 12). Selects agents based on capability match, permissions, historical performance,  |
| `app/runtime/autonomy` | app | 2 | 5 | AutonomyLevel (spec section 46). Configurable autonomy gate. MOON-AI must never make high-risk system changes  |
| `app/runtime/backup` | app | 0 | 6 | Cross-platform backup & restore (spec 25). Pure-Python, ``pathlib``-based implementation that replaces the bas |
| `app/runtime/brain_provider` | app | 9 | 20 | Brain provider abstraction + model health + brain fallback (spec 17, 19, 37). MOON-AI's agents must not depend |
| `app/runtime/evaluation` | app | 2 | 7 | EvaluationEngine (spec section 28). Scores an execution across correctness, reliability, latency, resource usa |
| `app/runtime/event_bus` | app | 3 | 5 | EventBus (spec sections 3, 41). An internal event system for the runtime. Events are published to the existing |
| `app/runtime/goal_manager` | app | 2 | 9 | GoalManager (spec section 9). Manages the lifecycle of a goal: create an execution id, capture the structured  |
| `app/runtime/hermes_rule` | app | 0 | 12 | Hermes Rule -- durable task recording + rule recall (additive module). This module implements the project-gove |
| `app/runtime/integration` | app | 0 | 14 | Integration glue: makes the spec runtime modules (app/runtime/*) functional inside MOON-AI's live orchestrator |
| `app/runtime/messaging` | app | 3 | 8 | Internal agent messaging (spec section 33). Agent A -> task message -> Agent B -> result -> Orchestrator. Ever |
| `app/runtime/model_router` | app | 2 | 3 | ModelRouter (spec section 30). Chooses the appropriate model based on task complexity, coding/reasoning requir |
| `app/runtime/rate_limit` | app | 5 | 12 | Rate limiting (spec 51). Spec 51 forbids "unlimited tool calls" and "uncontrolled agent spawning". The iterati |
| `app/runtime/skill_system` | app | 2 | 11 | SkillSystem (spec section 24). A skill is reusable procedural knowledge. MOON-AI already ships a large skills/ |
| `app/runtime/task_analyzer` | app | 2 | 2 | TaskAnalyzer (spec section 10). Converts a free-form user request into a structured GoalSpec: { goal, requirem |
| `app/sandbox` | app | 1 | 2 | MOON-AI Sandbox package (spec section 6: sandbox/, section 19). Compatibility layer re-exporting the real Sand |
| `app/sandbox/filesystem` | app | 0 | 0 | Sandbox filesystem / limits / policies (spec 6: sandbox/). These re-export the real SandboxExecutor behaviour. |
| `app/sandbox/limits` | app | 0 | 0 | Sandbox limits (spec 6: sandbox/limits.py). |
| `app/sandbox/policies` | app | 0 | 0 | Sandbox policies (spec 6: sandbox/policies.py). |
| `app/sandbox/process` | app | 0 | 0 | Sandbox process runner (spec 6: sandbox/process.py). |
| `app/scripts/acceptance_test` | app | 0 | 1 | — |
| `app/security` | app | 0 | 0 | security package -- MOON-AI's cyber operations authorization + tooling. |
| `app/security/authorization` | app | 1 | 3 | authorization.py -- authorization gate for active security operations. MOON-AI is a capable defensive + offens |
| `app/services` | app | 0 | 0 | Service layer: model + embedding clients. |
| `app/services/embedding_service` | app | 1 | 5 | Embedding service with a deterministic offline fallback. When no embedding endpoint is configured (EMBEDDING_B |
| `app/services/hf_inference` | app | 1 | 5 | Hugging Face InferenceClient service for MOON-AI. Wraps `huggingface_hub.InferenceClient` so MOON-AI can use H |
| `app/services/llm_service` | app | 3 | 6 | LLM service -- OpenAI-compatible chat client for a LOCAL model endpoint. |
| `app/services/resume` | app | 0 | 9 | Resume and pause service. Provides the HERMES pause/resume function: a command that saves the current project  |
| `app/services/telegram_bot` | app | 1 | 8 | telegram_bot.py -- MOON-AI's Telegram chat channel (polling listener). Lets you talk to MOON-AI from Telegram. |
| `app/skills/advanced` | app | 0 | 0 | Advanced skill system for MOON. Professional-grade skill management: intelligent matching, chaining, performan |
| `app/skills/advanced/skill_chainer` | app | 3 | 7 | Skill chaining and composition. Enables chaining multiple skills together where the output of one skill become |
| `app/skills/advanced/skill_context` | app | 1 | 6 | Skill context injection into prompts. Injects relevant skill instructions, examples, and constraints into the  |
| `app/skills/advanced/skill_discovery` | app | 1 | 10 | Skill discovery from filesystem and knowledge base. Discovers available skills from: 1. The Hermes skills dire |
| `app/skills/advanced/skill_lifecycle` | app | 3 | 12 | Skill lifecycle state machine. Manages the lifecycle of a skill from discovery through activation, usage, depr |
| `app/skills/advanced/skill_matcher` | app | 2 | 6 | Intelligent skill matching with multi-signal scoring. Matches user tasks to the most relevant skills using key |
| `app/skills/advanced/skill_orchestrator` | app | 1 | 20 | Unified skill orchestrator. Ties together all advanced skill modules into a cohesive system: discovery, matchi |
| `app/skills/advanced/skill_performance` | app | 3 | 10 | Skill performance tracking and analytics. Tracks how often skills are used, success rates, execution times, an |
| `app/skills/advanced/skill_registry` | app | 2 | 13 | Advanced skill registry. Central registry for all skills with metadata, state management, and fast lookup capa |
| `app/skills/advanced/skill_validator` | app | 2 | 5 | Skill validation and quality checking. Validates skill definitions for completeness, correctness, and quality  |
| `app/terminal` | app | 0 | 0 | MOON-AI Terminal — AI-agent execution subsystem. Public API: from app.terminal import ( terminal_interface, ex |
| `app/terminal/backend_manager` | app | 1 | 3 | — |
| `app/terminal/backends/docker` | app | 1 | 7 | Docker backend with real container execution. Provides isolated workspace, resource limits, environment isolat |
| `app/terminal/backends/local` | app | 1 | 12 | Local backend with real streaming, background, and PTY support. Uses subprocess.Popen for streaming output and |
| `app/terminal/backends/ssh` | app | 1 | 7 | SSH backend with real remote execution. Supports host, port, username, authentication, remote cwd, environment |
| `app/terminal/environment_manager` | app | 1 | 17 | Environment manager for MOON-AI terminal sessions. Handles: - Shell detection (bash, sh, zsh, fish) - Environm |
| `app/terminal/event_bus` | app | 2 | 8 | Typed Event Bus for the terminal UI. Provides: - ``Event`` enum with all event names used across the system. - |
| `app/terminal/execution_engine` | app | 1 | 7 | Core execution engine for MOON-AI terminal. Orchestrates the full execution pipeline: 1. State machine transit |
| `app/terminal/history_manager` | app | 2 | 13 | Execution history manager for MOON-AI terminal. Stores execution history with search, filtering, and paginatio |
| `app/terminal/models` | app | 2 | 0 | — |
| `app/terminal/output_engine` | app | 1 | 8 | Output Engine for buffering and streaming command output. Provides: - In‑memory buffering of stdout and stderr |
| `app/terminal/permission_engine` | app | 3 | 5 | Permission engine – decides whether a command may be executed. The policy is defined in ``permission_policy.ya |
| `app/terminal/process_manager` | app | 2 | 8 | Process manager for tracking background processes in MOON-AI terminal. Provides an in‑memory registry of runni |
| `app/terminal/pty_manager` | app | 1 | 10 | PTY manager for interactive terminal sessions. Provides real PTY (pseudo-terminal) support for interactive app |
| `app/terminal/python_executor` | app | 1 | 17 | Python executor for MOON-AI terminal. Provides specialized Python execution capabilities: - Detect Python (pyt |
| `app/terminal/recovery_engine` | app | 3 | 7 | Recovery engine for MOON-AI terminal. When execution fails, the recovery engine: 1. Captures the failure 2. An |
| `app/terminal/repl` | app | 1 | 15 | MOON-AI Terminal REPL — interactive readline terminal wired to the main brain. Usage: python -m app.terminal.r |
| `app/terminal/risk_engine` | app | 1 | 3 | Risk engine – determines a risk level for an ExecutionRequest. It loads ``risk_policy.yaml`` (placed in ``app/ |
| `app/terminal/security` | app | 0 | 2 | Security utilities for terminal commands. Provides `sanitize_command` which redacts secret-like tokens from a  |
| `app/terminal/session` | app | 1 | 2 | Session model for MOON-AI terminal. Each session tracks its own working directory, environment, backend, and P |
| `app/terminal/session_manager` | app | 2 | 11 | Session manager for MOON-AI terminal. Provides in‑memory tracking of terminal sessions and optional JSON persi |
| `app/terminal/state_machine` | app | 2 | 10 | Execution state machine for MOON-AI terminal. States: IDLE → PLANNING → WAITING_PERMISSION → STARTING → RUNNIN |
| `app/terminal/terminal_interface` | app | 1 | 31 | Terminal interface — unified API for the MOON-AI terminal system. This is the main entry point for UI, agent,  |
| `app/terminal/ui` | app | 6 | 11 | MOON-AI Terminal UI — dark-themed terminal log display. A single-user terminal that displays a log of automate |
| `app/terminal/verification_engine` | app | 1 | 4 | Verification engine – post‑execution checks. The engine receives the original ``ExecutionRequest`` and the raw |
| `app/terminal_interface` | app | 3 | 79 | terminal_interface.py -- MOON-AI's terminal interface backend (API + WebSocket). Serves MOON-AI's terminal bac |
| `app/tools` | app | 0 | 0 | Tool implementations. |
| `app/tools/api_requests` | app | 1 | 1 | Generic HTTP API requests tool. |
| `app/tools/base` | app | 2 | 3 | Base tool interface + result type. |
| `app/tools/browser` | app | 1 | 11 | Browser automation tool (optional; requires playwright). Features verified in this environment: - Public HTTPS |
| `app/tools/computer_use` | app | 10 | 33 | Computer-use adapter layer for MOON (Phase 2). This module implements the Phase-2 computer-use workflow: INSPE |
| `app/tools/cv_and_memory_tools` | app | 5 | 10 | cv_and_memory_tools.py -- computer vision, autonomous chaining, multimodal and habit memory for MOON-AI. Real  |
| `app/tools/database` | app | 1 | 3 | Database query tool (sqlite by default). |
| `app/tools/docker_tool` | app | 1 | 2 | docker_tool.py -- Docker operations (operator's host). Read + lifecycle. |
| `app/tools/exploit_intel_tool` | app | 1 | 1 | exploit_intel_tool.py -- retrieve exploit / CVE / red-team knowledge. Searches MOON-AI's indexed skill corpus  |
| `app/tools/file_manager` | app | 1 | 4 | File manager tool (read/write/list within an allowed root). |
| `app/tools/git_tool` | app | 1 | 1 | git_tool.py -- Git operations on a repository (operator's workspace). |
| `app/tools/github_feed` | app | 0 | 6 | github_feed.py -- MOON-AI's autonomous GitHub tool-feed. This is the "always-connected, self-extending" behavi |
| `app/tools/github_sync_tool` | app | 1 | 10 | github_sync_tool.py -- MOON-AI's SAFE, always-connected GitHub capability. Two modes (one tool, selected by `m |
| `app/tools/hardening_audit_tool` | app | 1 | 1 | hardening_audit_tool.py -- defensive configuration / system hardening review. Analyzes a provided config snipp |
| `app/tools/huggingface_deploy` | app | 1 | 9 | huggingface_deploy.py -- find, compare, and deploy HF models as Inference Endpoints. Implements the operator w |
| `app/tools/huggingface_tool` | app | 1 | 4 | huggingface_tool.py -- Hugging Face inference via MOON-AI's tool interface. Exposes two actions: * chat -> cha |
| `app/tools/image_processing` | app | 1 | 2 | Image processing tool (optional; requires Pillow). |
| `app/tools/learning_tool` | app | 1 | 2 | learning_tool.py -- MOON-AI's continuous learning engine (ReAct tool). Implements learn_topic / check_learning |
| `app/tools/local_media` | app | 0 | 1 | Path and resource limits shared by local document and image tools. |
| `app/tools/log_analyzer_tool` | app | 1 | 1 | log_analyzer_tool.py -- detect attacks / IOCs in logs (defensive SOC aid). Scans provided log text for common  |
| `app/tools/malware_analysis_tool` | app | 1 | 1 | malware_analysis_tool.py -- static triage of a sample (defensive/IR). Computes hashes, extracts printable stri |
| `app/tools/model_management_tool` | app | 1 | 3 | model_management_tool.py -- MOON-AI's advanced model orchestration (ReAct tool). Exposes the model-management  |
| `app/tools/model_pull_tool` | app | 1 | 1 | model_pull_tool.py -- let MOON-AI (or an agent) pull/install an AI model. Thin wrapper over `ollama pull` so a |
| `app/tools/ocr` | app | 1 | 2 | OCR tool (optional; requires pytesseract + tesseract). |
| `app/tools/pdf_reader` | app | 1 | 2 | PDF reader tool (optional; requires pypdf). |
| `app/tools/powershell_tool` | app | 1 | 1 | powershell_tool.py -- Windows PowerShell execution (operator's Windows host). |
| `app/tools/process_capture` | app | 1 | 3 | Bounded subprocess execution for agent tools. |
| `app/tools/python_executor` | app | 1 | 2 | Python executor tool (sandboxed subprocess, time-limited). |
| `app/tools/recon_tool` | app | 1 | 1 | recon_tool.py -- reconnaissance for authorized targets. Passive (DNS/whois) and active (port/service) reconnai |
| `app/tools/registry` | app | 1 | 7 | Tool registry -- name -> tool instance. |
| `app/tools/self_evolve_tool` | app | 1 | 1 | self_evolve_tool.py -- bounded self-evolution: ingest a resource into MOON-AI's KB. The system prompt says MOO |
| `app/tools/system_command_tool` | app | 1 | 2 | System command tool -- controlled host command execution (additive). Replaces the earlier hard-coded shell pas |
| `app/tools/system_info_tool` | app | 1 | 1 | system_info_tool.py -- cross-OS host reconnaissance (defensive/IT). Reports OS, kernel, hostname, CPU, memory, |
| `app/tools/telegram_tool` | app | 2 | 2 | telegram_tool.py -- Telegram send + listen + webhook for MOON-AI. Token is read from TELEGRAM_BOT_TOKEN env (n |
| `app/tools/terminal` | app | 1 | 1 | Shell command execution tool (hosted, guarded). Provides a guard‑ed terminal execution that respects MOON-AI's |
| `app/tools/terminal_tool` | app | 0 | 0 | Re-export TerminalTool from app.tools.terminal for backward compatibility. |
| `app/tools/tool_acquisition` | app | 1 | 6 | tool_acquisition.py -- MOON-AI's ability to self-extend with tools on demand. When a task needs a capability M |
| `app/tools/utility_tools` | app | 3 | 3 | utility_tools.py -- environment, conversion, and location utilities for MOON-AI. Real implementations (no simu |
| `app/tools/vuln_scanner_tool` | app | 1 | 1 | vuln_scanner_tool.py -- vulnerability scanning for authorized targets. Runs known-good scanner binaries if ava |
| `app/tools/web_search` | app | 2 | 8 | Web search tool with explicit egress consent and source attribution. |
| `app/tools/xai_analysis_tool` | app | 1 | 4 | xai_analysis_tool.py -- explainable-AI (XAI) analysis tool. Self-contained tool for "explainability"-style ana |
| `app/utils` | app | 0 | 0 | Utility helpers. |
| `app/utils/text` | app | 0 | 1 | Text utilities. |
| `app/v13` | app | 0 | 0 | Additive MOON V13 extension pack. Every module here is opt-in and standard-library-only. Importing this packag |
| `app/v13/catalog` | app | 0 | 9 | Capability catalogue and non-destructive registration for the V13 pack. |
| `app/v13/cost_aware_routing` | app | 4 | 7 | Cost-, latency-, privacy- and capability-aware model routing (additive). |
| `app/v13/deployment` | app | 4 | 6 | Honest deployment-target assessment; no target is 'deployed' without evidence. |
| `app/v13/feature_flags` | app | 3 | 18 | Opt-in feature flags with dependency checks, history and rollback. Additive by design: a capability absent fro |
| `app/v13/memory_governance` | app | 4 | 16 | Provenance, sensitivity and correction controls for MOON memory writes. |
| `app/v13/observability` | app | 4 | 10 | Privacy-safe structured execution tracing for MOON V13. |
| `app/v13/sbom` | app | 0 | 2 | Software bill of materials built from real installed distribution metadata. |
| `app/v13/security_scorecard` | app | 4 | 10 | Evidence-based security scorecard. Static findings are never called verified. |
| `app/v13/semantic_memory` | app | 2 | 5 | Deterministic, permission-aware semantic retrieval over governed memory. |
| `app/verification` | app | 2 | 6 | Verification subsystem (spec section 27). MOON-AI must never accept "Done." as success -- it requires evidence |
| `app/voice` | app | 1 | 6 | voice.py -- MOON-AI's female voice (TTS) + speech-to-text (STT). Female voice design ------------------- MOON- |
| `app/voice_engine` | app | 1 | 27 | voice_engine.py -- MOON-AI's premium voice engine (female + voice cloning). ADDITIVE: sits beside app.voice.Vo |
| `apps/moon_ui` | apps | 0 | 0 | Packaged MOON HUD assets. |
| `cli` | root | 0 | 7 | MOON-AI Gateway CLI -- entry point. Run with --gateway to start the ConnectionGateway: a persistent, permissio |
| `deep_check_probe` | root | 0 | 1 | — |
| `deep_proof` | root | 0 | 1 | — |
| `main` | root | 0 | 19 | MOON-AI CLI entrypoint. |
| `moon` | moon | 0 | 0 | MOON-AI top-level package marker. MOON-AI is a single-package project: all functionality lives in ``app`` (app |
| `moon/__main__` | moon | 0 | 10 | MOON-AI top-level command-line entry point for ``python -m moon``. MOON-AI is a single-package project (all lo |
| `moon/build` | moon | 1 | 20 | moon.build — Universal Project Builder. Adds one command to MOON's CLI that can generate a complete, working V |
| `moon_terminal` | root | 0 | 0 | Compatibility shim for the legacy `python -m moon_terminal` entry point. |
| `moon_twin` | root | 0 | 2 | MOON — Standalone Agent System A self-contained AI agent system with: - Multi-agent persona engine (general, c |
| `plugins/loader` | plugins | 0 | 3 | Plugin loader (spec 45). Spec 45: a new agent/tool must be able to register itself WITHOUT rewriting the Main  |
| `probe_tool_exec` | root | 0 | 1 | — |
| `scaffold/test_build_check` | scaffold | 0 | 2 | — |
| `script` | root | 0 | 29 | script.py -- MOON ONE-CLICK INSTALLER (single source of truth). One command to install MOON FULLY and FUNCTION |
| `scripts/.scan_imports` | scripts | 0 | 0 | — |
| `scripts/acceptance_test` | scripts | 0 | 3 | Acceptance test script for the MOON-AI project. Steps: 1. Scan the repository (prints cwd). 2. Ensure a local  |
| `scripts/build_moon_infra` | scripts | 0 | 6 | MOON Online Infrastructure Builder Builds a free, always-online internet setup for MOON using: - Cloudflare Wo |
| `scripts/example` | scripts | 0 | 1 | example.py -- MOON project example settings (single self-contained file). This is the canonical, copy-paste re |
| `scripts/gen_model_registry` | scripts | 0 | 4 | Build the MOON-AI model registry (main brain + every agent) at a 1M context window, then a qwen-family variant |
| `scripts/generate_program_inventory` | scripts | 1 | 12 | Generate a reproducible inventory of every MOON-AI Python class and function. |
| `scripts/install_ollama` | scripts | 0 | 7 | install_ollama.py -- Install / health-check the OLLAMA backend service. Designed to be best-effort and idempot |
| `scripts/live_smoke_pipeline` | scripts | 0 | 3 | MOON-AI live smoke pipeline -- run: `make verify` (or `make live`) A genuine, end-to-end runtime verification  |
| `scripts/memory_acceptance` | scripts | 0 | 2 | Spec 86 acceptance audit for the cognitive memory infrastructure. Every criterion is checked by REAL execution |
| `scripts/mo_on_probe` | scripts | 0 | 1 | — |
| `scripts/moon_agents` | scripts | 1 | 3 | MOON-AI agent runner -- run every agent role one by one, in order. The requested roles map onto real, verifiab |
| `scripts/moon_deep_monitor` | scripts | 0 | 5 | MOON-AI deep-operational monitor (self-contained, no agent required). Runs a REAL operational scan of the MOON |
| `scripts/moon_launcher` | scripts | 0 | 8 | moon_launcher.py -- run MOON-AI anywhere with one cross-platform command. Pure-Python, OS-agnostic launcher fo |
| `scripts/moon_monitor` | scripts | 0 | 10 | MOON-AI System Monitor + Self-Heal Runs periodic health checks on the MOON-AI install and auto-fixes common is |
| `scripts/moon_online/moon_sync` | scripts | 1 | 14 | MOON Sync — Backup MOON data to Cloudflare R2 storage. This script syncs MOON's local data directory to a Clou |
| `scripts/moon_terminal` | scripts | 0 | 0 | Entry point to launch the Textual terminal UI for MOON-AI. Running ``python MOON-AI_terminal.py`` (or ``python |
| `scripts/moon_v13_acceptance` | scripts | 0 | 1 | Run functional acceptance checks for the additive MOON V13 extension pack. Non-destructive: writes only under  |
| `scripts/moon_workflow` | scripts | 0 | 5 | MOON Workflow Runner -- save-first + auto-build + GitHub-complete. ALL project tasks / work / builds are first |
| `scripts/multibrain_boot_probe` | scripts | 0 | 1 | Boot probe: prove which multi-brain subsystems are ACTIVE (not None). |
| `scripts/open_hud` | scripts | 0 | 7 | MOON-AI HUD window keeper. Opens the NEURAL CORE HUD window (web UI) in the system browser and keeps it open.  |
| `scripts/probes/deep_probe` | scripts | 0 | 1 | — |
| `scripts/probes/deep_probe_fast` | scripts | 0 | 1 | — |
| `scripts/probes/deep_proof_probe` | scripts | 0 | 1 | — |
| `scripts/script` | scripts | 0 | 29 | script.py -- MOON-AI ONE-CLICK INSTALLER (single source of truth). DEEP-AUDITED 2026-09-29: this installer was |
| `scripts/setup_repo` | scripts | 0 | 7 | MOON-AI fresh-machine bootstrap (Linux, macOS, Windows). Usage (after cloning the repo): python3 scripts/setup |
| `scripts/spec52_gates` | scripts | 0 | 2 | Spec 52 PHASE APPROVAL GATES — verifies each gate with real execution. GATE 1 Existing architecture understood |
| `scripts/spec57_audit` | scripts | 0 | 5 | §57 ACCEPTANCE AUDIT — tests each spec acceptance criterion with real execution. Every check must produce EVID |
| `scripts/uninstall_moon` | scripts | 0 | 14 | MOON Uninstaller -- native, standalone, non-destructive by default. Mirrors the "uninstall" step of agent inst |
| `scripts/verify_release` | scripts | 2 | 12 | Verify that a MOON-AI checkout is clean, synced, and green on GitHub. The script is read-only apart from an op |
| `terminal/app` | terminal | 1 | 16 | MOON Terminal — Hermes desktop terminal replica for MOON. Interactive TUI REPL with: - Agent selection (agent: |
| `test_build_check` | root | 0 | 2 | — |
| `tests` | tests | 0 | 0 | Test suite for MOON-AI. |
| `tests/agent/test_spec40_agents` | tests | 0 | 4 | Agent-level tests: the 40-agent registry + selection (spec 8, 12, 40). |
| `tests/conftest` | tests | 0 | 5 | Pytest configuration for MOON-AI. # Added top‑level fixtures for temporary repo copy and session guard. Provid |
| `tests/factory/test_agent_factory` | tests | 0 | 7 | Agent Factory integration tests (spec 43, 57). These verify the ADDITIVE agent-generation subsystem end-to-end |
| `tests/integration/test_eventbus` | tests | 0 | 2 | Integration test: internal event bus (spec 33, 41) emits spec events. |
| `tests/regression/test_factory_rollback` | tests | 0 | 1 | Regression test: factory rollback restores a previous version (spec 45). |
| `tests/runtime/test_gap_closures` | tests | 0 | 6 | Tests for the gap-closing subsystems: SelfImprovement, pluggable vector store, and the extended AgentStore tab |
| `tests/runtime/test_registry_factory` | tests | 0 | 6 | Tests for the MOON-AI 40-agent spec integration + Agent Factory sub-components. Real behavior, no mocks: regis |
| `tests/runtime/test_runtime_subsystems` | tests | 0 | 8 | Tests for the additive MOON-AI runtime subsystems (spec 3,9,10,12,28,30,41,46,57). These verify the newly-adde |
| `tests/runtime/test_spec_subsystems` | tests | 0 | 4 | Tests for the newly integrated spec subsystems (verification, execution, learning) and the runtime integration |
| `tests/security/test_media_boundaries` | tests | 0 | 3 | — |
| `tests/security/test_security_boundary` | tests | 0 | 4 | Security boundary tests (spec 18, 47, 48, 49, 50). |
| `tests/security/test_security_regression` | tests | 0 | 5 | — |
| `tests/security/test_subprocess_tools` | tests | 0 | 2 | — |
| `tests/security/test_tool_boundaries` | tests | 0 | 8 | — |
| `tests/security/test_voice_input` | tests | 3 | 14 | — |
| `tests/test_acceptance_flow` | tests | 0 | 2 | — |
| `tests/test_acp_connector` | tests | 0 | 6 | — |
| `tests/test_acp_connector_cli` | tests | 3 | 12 | — |
| `tests/test_advanced_conflict` | tests | 6 | 18 | Tests for advanced conflict resolution — AdvancedConflictResolver. |
| `tests/test_advanced_memory_modules` | tests | 27 | 139 | Tests for advanced memory modules — reasoning, conflict resolution, importance scoring, temporal reasoning, li |
| `tests/test_agent_manifest` | tests | 3 | 29 | — |
| `tests/test_agent_tool` | tests | 0 | 1 | — |
| `tests/test_backend_stubs` | tests | 0 | 1 | Tests for optional backends when their external runtimes are unavailable. |
| `tests/test_build_cli` | tests | 0 | 1 | — |
| `tests/test_capability_marketplace` | tests | 0 | 9 | Tests for V13 section 38 capability marketplace (additive, isolated store). |
| `tests/test_capability_system` | tests | 0 | 27 | Tests for MOON-AI's autonomous Capability Management subsystem. Covers: registry persistence, permission polic |
| `tests/test_cognitive_memory` | tests | 0 | 27 | Cognitive memory infrastructure tests (spec 72, 86). Covers the P0/P1 surface: record model, store, candidate  |
| `tests/test_cognitive_memory_full` | tests | 24 | 112 | Comprehensive cognitive memory infrastructure tests (spec 72). Covers: - Memory model (spec 7) - Classificatio |
| `tests/test_communication_protocol` | tests | 4 | 17 | Tests for Agent Communication Protocol (spec 24, 25). |
| `tests/test_computer_use` | tests | 1 | 12 | Phase-2 computer-use adapter tests (no display server required). |
| `tests/test_context_budget` | tests | 3 | 14 | Tests for Context Budget Enforcer (spec 49). |
| `tests/test_decomposition_budget` | tests | 1 | 11 | Tests for spec 5 (MainBrain decomposition) and spec 49 (context budget). |
| `tests/test_deploy_unit` | tests | 0 | 3 | Regression tests for the installed MOON-AI control-plane service. |
| `tests/test_distributed_execution` | tests | 7 | 22 | Tests for distributed execution — AgentPool, DistributedTask, ResourceAwareScheduler. |
| `tests/test_doctor_databases` | tests | 0 | 2 | Doctor must self-heal the two runtime databases it reports on. |
| `tests/test_e2e_verification` | tests | 6 | 11 | Tests for End-to-End Multi-Agent Verification (spec 56). |
| `tests/test_enhanced_memory` | tests | 6 | 35 | test_enhanced_memory.py -- Tests for the enhanced memory system. |
| `tests/test_global_connector` | tests | 7 | 48 | Tests for MOON-AI's Global Connector (permission-gated outbound connections). Covers: permission gate (SAFE/CO |
| `tests/test_global_connector_api` | tests | 1 | 15 | — |
| `tests/test_health_monitor` | tests | 3 | 18 | Tests for Agent Health Monitor (spec 19). |
| `tests/test_hf_autonomy` | tests | 0 | 5 | Tests that MOON-AI can autonomously CHOOSE (discover + acquire) her built-in Hugging Face capabilities -- the  |
| `tests/test_hud_assets` | tests | 0 | 2 | — |
| `tests/test_huggingface_deploy` | tests | 0 | 8 | Tests for the HuggingFace deploy tool (find / compare / deploy-with-gating). The `hf` CLI and huggingface_hub  |
| `tests/test_huggingface_inference` | tests | 3 | 15 | Tests for HuggingFace inference (chat + text_to_image) via mocked InferenceClient. huggingface_hub is NOT inst |
| `tests/test_imports` | tests | 0 | 4 | Smoke test: every app module imports cleanly. |
| `tests/test_interfaces` | tests | 5 | 15 | Tests for the new MOON-AI interfaces: Telegram channel and the Terminal authz gate. The TUI (Textual NEURAL TE |
| `tests/test_knowledge_consolidator` | tests | 0 | 6 | Tests for the autonomous KnowledgeConsolidator (MOON-AI self-learning loop). |
| `tests/test_live_llm_integration` | tests | 4 | 17 | Live LLM Integration Tests — verify real LLM calls work end-to-end. These tests verify that: 1. Agent brains c |
| `tests/test_local_backend` | tests | 1 | 2 | — |
| `tests/test_mcp_real/stdio_server` | tests | 0 | 2 | Minimal MCP stdio server over JSONRPC-over-stdin lines. |
| `tests/test_mcp_real/test_stdio_connector_real` | tests | 1 | 2 | Real stdio MCP server -> MCPConnector outbound call. PROves real stdio transport. A local minios JSONRPC-over- |
| `tests/test_memory_infrastructure` | tests | 0 | 23 | Context engine, health, backup and sync tests (spec 24/25/46-50/32-39). |
| `tests/test_multibrain_spec` | tests | 0 | 33 | Tests for spec 17/18/19/37 (brains), 29/30/31 (execution + supervision), 36 (recovery decisions) and the spec- |
| `tests/test_openai_fallback` | tests | 0 | 13 | Tests for MOON-AI's OpenAI-compatible fallback backend. MOON-AI must keep working when the local model endpoin |
| `tests/test_output_engine` | tests | 1 | 2 | — |
| `tests/test_per_agent_brains` | tests | 2 | 16 | Tests for expanded agent roster + per-agent brains + advanced workflow. |
| `tests/test_phase1_connector` | tests | 21 | 77 | Phase 1: Universal Agent Connector -- test suite (revision, API-correct). Tests the real multi-protocol connec |
| `tests/test_process_manager` | tests | 0 | 4 | — |
| `tests/test_professional_agent` | tests | 3 | 54 | Tests for the professional agent system. |
| `tests/test_research_pipeline` | tests | 4 | 13 | Phase-2 research-pipeline tests (no network or model backend required). |
| `tests/test_research_tools` | tests | 1 | 7 | — |
| `tests/test_result_aggregation` | tests | 0 | 9 | Tests for spec 26/27/28: result aggregation + conflict resolution. |
| `tests/test_runtime_backup_restore` | tests | 0 | 7 | — |
| `tests/test_runtime_hub_dispatch` | tests | 4 | 18 | — |
| `tests/test_security` | tests | 0 | 3 | Security tests for the MOON-AI terminal. Covers: - ``sanitize_command`` correctly redacts secret‑like tokens.  |
| `tests/test_self_evolution` | tests | 1 | 7 | Tests for MOON-AI's self-evolution / autonomous capability acquisition. Covers: - _auto_acquire_for_task runs  |
| `tests/test_session_manager` | tests | 0 | 2 | Tests for the Session Manager implementation. Covers creation, listing, attachment/detachment, renaming, and c |
| `tests/test_setup_repo` | tests | 0 | 3 | Tests for the cross-platform fresh-machine bootstrap script. |
| `tests/test_spec7_agents_memory` | tests | 0 | 10 | Spec 55 coverage gaps + spec 7 agent roster completeness. Covers the two §55 test categories that had no test  |
| `tests/test_specialist_agents` | tests | 3 | 20 | Tests for specialist agents — WebAgent, SecurityAgent, GitHubAgent. |
| `tests/test_supervision_dashboard` | tests | 4 | 15 | Tests for Agent Supervision Dashboard (spec 41). |
| `tests/test_synthesis` | tests | 8 | 15 | Tests for Result Synthesis Pipeline (spec 39). |
| `tests/test_synthesis_plugins_config_ratelimit` | tests | 1 | 12 | Tests for spec 39/40 (synthesis), 45 (plugins), 46 (agent config), 51 (rate limiting). |
| `tests/test_task_record` | tests | 2 | 3 | — |
| `tests/test_terminal` | tests | 14 | 54 | Tests for MOON-AI terminal system. |
| `tests/test_ui_launch` | tests | 0 | 1 | — |
| `tests/unit/test_base_agent` | tests | 1 | 6 | Unit tests for the Base Agent runtime (spec 7). |
| `tests/unit/test_gateway_auth_binding` | tests | 0 | 3 | Regression: gateway router mounts and honours its configured auth gate. |
| `tests/unit/test_hermes_rule` | tests | 6 | 18 | Tests for the Hermes Rule integration (additive, non-destructive). |
| `tests/unit/test_openapi_operation_ids` | tests | 0 | 1 | Regression test for duplicate OpenAPI operation IDs (D-03). |
| `tests/unit/test_task_ledger_portability` | tests | 0 | 3 | Regression tests: task ledger must resolve its project root portably. Guards against reintroducing a machine-s |
| `tests/unit/test_terminal_token_config` | tests | 0 | 9 | Regression tests for the Terminal bearer-token configuration aliases (D-01). The documented variable is MOON_T |
| `tests/unit/test_v13_additive_extensions` | tests | 0 | 8 | Regression tests for the additive MOON V13 extension pack. |
| `tmp_deep_verify` | root | 0 | 1 | — |
| `tmp_deep_verify2` | root | 0 | 1 | — |
| `uninstall_moon` | root | 0 | 14 | MOON Uninstaller -- native, standalone, non-destructive by default. Mirrors the "uninstall" step of agent inst |
| `verify/test_build_check` | verify | 0 | 2 | — |
