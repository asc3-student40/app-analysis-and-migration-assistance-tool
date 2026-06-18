# Evaluation Against rubric.md

Scope: repository evidence as of June 18, 2026.
Source rubric: [rubric.md](rubric.md)

## Agent Functionality and Correctness

### Agent runs end-to-end on all defined capstone scenarios without crashing
Assessment: Partially covered.
Explanation: End-to-end flows are tested in code, but full alignment to every scenario in the external capstone brief is not provable from repository files alone.
Evidence:
- [tests/test_main.py](tests/test_main.py)
- [tests/test_parallel_assessment_orchestrator.py](tests/test_parallel_assessment_orchestrator.py)
- [tests/test_repository_analysis_orchestrator.py](tests/test_repository_analysis_orchestrator.py)
- [tests/test_app_cloud_readiness_orchestrator.py](tests/test_app_cloud_readiness_orchestrator.py)

### Outputs conform to the Pydantic models defined in the spec (structured, typed, validated)
Assessment: Covered.
Explanation: Agents validate model outputs and inputs with Pydantic in runtime paths.
Evidence:
- [app/models/schema.py](app/models/schema.py)
- [app/agents/pydantic_ai_runtime.py](app/agents/pydantic_ai_runtime.py)
- [app/agents/llm_execution.py](app/agents/llm_execution.py)
- [app/agents/repository_analysis_agent.py](app/agents/repository_analysis_agent.py)
- [app/agents/tech_query_agent.py](app/agents/tech_query_agent.py)
- [app/agents/app_cloud_readiness_agent.py](app/agents/app_cloud_readiness_agent.py)
- [tests/test_schema_models.py](tests/test_schema_models.py)

### Final decision (approve / deny / escalate, or go / no-go) includes supporting rationale tied to evidence
Assessment: Covered in app decisions; Human work for formal capstone go/no-go narrative.
Explanation: App decision outputs include rationale fields and escalation logs. A final capstone sponsor-facing decision summary still needs team-authored narrative.
Evidence:
- [app/models/schema.py](app/models/schema.py)
- [app/agents/app_cloud_readiness_agent.py](app/agents/app_cloud_readiness_agent.py)
- [app/agents/tech_query_agent.py](app/agents/tech_query_agent.py)

### Handles the provided test inputs, including edge cases identified in the capstone brief
Assessment: Partially covered.
Explanation: Edge cases are strongly tested in code. Mapping to "identified in capstone brief" requires manual crosswalk to brief text.
Evidence:
- [tests/test_tech_query_agent.py](tests/test_tech_query_agent.py)
- [tests/test_repository_analysis_agent.py](tests/test_repository_analysis_agent.py)
- [tests/test_app_cloud_readiness_agent.py](tests/test_app_cloud_readiness_agent.py)
- [tests/test_extraction.py](tests/test_extraction.py)

### Agent selects appropriate tools and calls them with valid arguments (the full trajectory, not just the final output)
Assessment: Covered.
Explanation: Shared loop validates allowed actions and tool inputs, logs per-step trajectory, and app agents dispatch through tool registries. Cloud readiness now logs action/input/output per call.
Evidence:
- [app/agents/llm_execution.py](app/agents/llm_execution.py)
- [app/agents/repository_analysis_agent.py](app/agents/repository_analysis_agent.py)
- [app/agents/tech_query_agent.py](app/agents/tech_query_agent.py)
- [app/agents/app_cloud_readiness_agent.py](app/agents/app_cloud_readiness_agent.py)
- [tests/test_tech_query_agent.py](tests/test_tech_query_agent.py)
- [tests/test_app_cloud_readiness_agent.py](tests/test_app_cloud_readiness_agent.py)

### Tool docstrings are clear enough that the agent reliably selects the right tool
Assessment: Covered.
Explanation: Tool functions and MCP wrappers include descriptive docstrings and argument intent.
Evidence:
- [app/tools/support_tools.py](app/tools/support_tools.py)
- [app/tools/policy_tools.py](app/tools/policy_tools.py)
- [app/mcp/server.py](app/mcp/server.py)

## Spec-Driven Design Quality

### OpenSpec change proposal exists (proposal.md) and is coherent: clear why, what changes, and impact
Assessment: Covered.
Explanation: Active and archived proposals clearly document why, what, and impact.
Evidence:
- [openspec/changes/refactor-agents-to-pydantic-ai-guardrails/proposal.md](openspec/changes/refactor-agents-to-pydantic-ai-guardrails/proposal.md)
- [openspec/changes/refactor-agents-to-llm-orchestrated-tool-execution/proposal.md](openspec/changes/refactor-agents-to-llm-orchestrated-tool-execution/proposal.md)
- [openspec/changes/archive](openspec/changes/archive)

### tasks.md exists with an implementation checklist, and the checklist reflects the actual work completed
Assessment: Covered.
Explanation: tasks.md files exist and are marked complete for active and archived changes.
Evidence:
- [openspec/changes/refactor-agents-to-pydantic-ai-guardrails/tasks.md](openspec/changes/refactor-agents-to-pydantic-ai-guardrails/tasks.md)
- [openspec/changes/refactor-agents-to-llm-orchestrated-tool-execution/tasks.md](openspec/changes/refactor-agents-to-llm-orchestrated-tool-execution/tasks.md)
- [openspec/changes/archive](openspec/changes/archive)

### design.md present for non-trivial design decisions (or a justified absence for straightforward changes)
Assessment: Covered.
Explanation: design.md is present for non-trivial changes.
Evidence:
- [openspec/changes/refactor-agents-to-pydantic-ai-guardrails/design.md](openspec/changes/refactor-agents-to-pydantic-ai-guardrails/design.md)
- [openspec/changes/refactor-agents-to-llm-orchestrated-tool-execution/design.md](openspec/changes/refactor-agents-to-llm-orchestrated-tool-execution/design.md)
- [openspec/changes/archive](openspec/changes/archive)

### Spec deltas (specs/ additions or modifications) are present and match what was built
Assessment: Covered.
Explanation: Spec deltas are present and now mapped to concrete implementation files plus verification tests via an explicit OpenSpec traceability matrix.
Evidence:
- [openspec/changes/refactor-agents-to-pydantic-ai-guardrails/specs](openspec/changes/refactor-agents-to-pydantic-ai-guardrails/specs)
- [openspec/changes/refactor-agents-to-llm-orchestrated-tool-execution/specs](openspec/changes/refactor-agents-to-llm-orchestrated-tool-execution/specs)
- [openspec/specs](openspec/specs)
- [docs/spec-traceability.md](docs/spec-traceability.md)

### Pydantic models match the spec
Assessment: Covered.
Explanation: Central schema models are used by agent runtime validation and tested.
Evidence:
- [app/models/schema.py](app/models/schema.py)
- [tests/test_schema_models.py](tests/test_schema_models.py)

## Engineering Quality

### Test coverage on the agent's tools (not just the agent class)
Assessment: Covered.
Explanation: Tool modules and server tool behavior are directly tested.
Evidence:
- [tests/test_analysis_tools.py](tests/test_analysis_tools.py)
- [tests/test_renderers.py](tests/test_renderers.py)
- [tests/test_policy_tools.py](tests/test_policy_tools.py)
- [tests/test_support_tools.py](tests/test_support_tools.py)
- [tests/test_mcp_server.py](tests/test_mcp_server.py)

### Test coverage on decision logic and edge cases, including partial-data scenarios
Assessment: Covered.
Explanation: Decision loops, retries, fallback, unknown tech, and malformed outputs are tested.
Evidence:
- [tests/test_tech_query_agent.py](tests/test_tech_query_agent.py)
- [tests/test_repository_analysis_agent.py](tests/test_repository_analysis_agent.py)
- [tests/test_app_cloud_readiness_agent.py](tests/test_app_cloud_readiness_agent.py)

### Error handling on every tool call, with a defined fallback path
Assessment: Covered.
Explanation: All agent tool-call paths include defined fallbacks: deterministic per-tool fallback in tech-query and cloud-readiness, plus explicit repository-analysis tool-call fallback and loop-level fallback handling. Regression tests now validate each fallback path.
Evidence:
- [app/agents/tech_query_agent.py](app/agents/tech_query_agent.py)
- [app/agents/app_cloud_readiness_agent.py](app/agents/app_cloud_readiness_agent.py)
- [app/agents/llm_execution.py](app/agents/llm_execution.py)
- [app/agents/repository_analysis_agent.py](app/agents/repository_analysis_agent.py)
- [tests/test_tech_query_agent.py](tests/test_tech_query_agent.py)
- [tests/test_app_cloud_readiness_agent.py](tests/test_app_cloud_readiness_agent.py)
- [tests/test_repository_analysis_agent.py](tests/test_repository_analysis_agent.py)

### Guardrails on agent inputs and outputs: schema validation
Assessment: Covered.
Explanation: Input and output validation plus decision schema enforcement are implemented across agents.
Evidence:
- [app/models/schema.py](app/models/schema.py)
- [app/agents/llm_execution.py](app/agents/llm_execution.py)
- [app/agents/tech_query_agent.py](app/agents/tech_query_agent.py)
- [app/agents/repository_analysis_agent.py](app/agents/repository_analysis_agent.py)
- [app/agents/app_cloud_readiness_agent.py](app/agents/app_cloud_readiness_agent.py)

### Guardrails on agent inputs and outputs: refusal or escalation paths for out-of-policy requests
Assessment: Covered.
Explanation: Unknown or unmapped technologies produce escalation or human-analysis messaging and guardrail logs.
Evidence:
- [app/agents/tech_query_agent.py](app/agents/tech_query_agent.py)
- [app/agents/app_cloud_readiness_agent.py](app/agents/app_cloud_readiness_agent.py)
- [app/agents/repository_analysis_agent.py](app/agents/repository_analysis_agent.py)

### No hardcoded secrets or credentials in the repository
Assessment: Covered for tracked files; Human work for operational hygiene.
Explanation: .env is ignored and not tracked, but rotating any previously exposed local secrets is still team responsibility.
Evidence:
- [.gitignore](.gitignore)
- local check: git ls-files .env returned no tracked file

### Code is readable: clear naming
Assessment: Covered.
Explanation: Agent and tool names are descriptive and consistent with responsibilities.
Evidence:
- [app/agents](app/agents)
- [app/tools](app/tools)

### Code is readable: good structure
Assessment: Covered.
Explanation: Logic is decomposed into focused helpers, orchestrators, and schema contracts.
Evidence:
- [app/pipeline](app/pipeline)
- [app/agents/tech_query_agent.py](app/agents/tech_query_agent.py)
- [app/agents/llm_execution.py](app/agents/llm_execution.py)

### Code is readable: comments where appropriate
Assessment: Covered.
Explanation: Non-trivial logic has comments/docstrings without excessive noise.
Evidence:
- [app/tools/support_tools.py](app/tools/support_tools.py)
- [app/tools/policy_tools.py](app/tools/policy_tools.py)
- [app/mcp/server.py](app/mcp/server.py)

## RAPID Controls Execution (FedEx-Specific)

### Review artifact produced via GitHub Copilot RAPID peer-review prompt (docs/rapid-peer-review.md)
Assessment: Covered.
Explanation: The RAPID peer-review artifact is present in the required docs path and includes control metadata, modified-file inventory, six-criterion findings, summary recommendation, and required-actions disposition.
Evidence:
- [docs/rapid-peer-review.md](docs/rapid-peer-review.md)
- [.github/skills/rapid-peer-review.md](.github/skills/rapid-peer-review.md)

### All six RAPID Code Work Product criteria addressed
Assessment: Covered.
Explanation: The peer-review artifact explicitly addresses all six criteria: modified-file inventory, author/reviewer separation, InfoSec alignment, reference architecture alignment, documentation adequacy, and behavioral scope compliance.
Evidence:
- [docs/rapid-peer-review.md](docs/rapid-peer-review.md)

### Summary recommendation present: approved / approved with conditions / not approved
Assessment: Covered.
Explanation: A summary recommendation is present in the RAPID review, including overall rating and rationale tied to criteria, and the resolved-actions addendum records closure evidence.
Evidence:
- [docs/rapid-peer-review.md](docs/rapid-peer-review.md)

### Go/No-Go checklist (docs/go-no-go-checklist.md) completed with all sections filled
Assessment: Covered.
Explanation: The Go/No-Go checklist is present in the required docs path and populated across requirements, code review, test metrics, outstanding defects, backout plan, and decision sections.
Evidence:
- [docs/go-no-go-checklist.md](docs/go-no-go-checklist.md)
- [backoutPlan.md](backoutPlan.md)
- [docs/test-results.xml](docs/test-results.xml)

### Rationale is evidence-backed (not just asserted)
Assessment: Covered.
Explanation: Decision rationale references concrete evidence from peer review disposition, test execution counts, and documented non-blocking defects in the checklist.
Evidence:
- [docs/go-no-go-checklist.md](docs/go-no-go-checklist.md)
- [docs/rapid-peer-review.md](docs/rapid-peer-review.md)

### Brownfield track only: agent go/no-go output and team checklist explicitly compared
Assessment: Human work if Brownfield track applies.
Explanation: This item is explicitly Brownfield-only in the rubric. If your submission is Brownfield, add a short comparison subsection between agent-produced go/no-go output and team checklist outcome.
Evidence:
- comparison artifact not found in repository

## AI-Assisted Development Practice

### .github/copilot-instructions.md is present, coherent, and customized for the project (AGENTS.md acceptable if used instead)
Assessment: Covered.
Explanation: Project-specific Copilot and AGENTS guidance files are present.
Evidence:
- [.github/copilot-instructions.md](.github/copilot-instructions.md)
- [AGENTS.md](AGENTS.md)

### Commit history is preserved and inspectable (no flattened branches, no destructive force-pushes)
Assessment: Human work.
Explanation: Final verification depends on remote history/review policy outside repository files alone.
Evidence:
- local git history exists, but force-push/branch policy requires team/reviewer confirmation

### Prompts, prompt logs, or design notes are present in repository or deliverables
Assessment: Covered.
Explanation: Prompt files and design notes are present.
Evidence:
- [.github/prompts](.github/prompts)
- [openspec/changes](openspec/changes)
- [capstone-deliverables/reconstructed-opsx-prompts.md](capstone-deliverables/reconstructed-opsx-prompts.md)

### OpenSpec proposal iteration is visible in commit history (proposal evolved naturally)
Assessment: Human work.
Explanation: Requires commit-sequence demonstration, not just artifact existence.
Evidence:
- proposal files exist under [openspec/changes](openspec/changes), but commit evolution proof is a history review task

### Team can articulate at least one instance where they rejected Copilot output or redirected it and explain why
Assessment: Covered.
Explanation: During the pydantic-ai migration, Copilot suggested a more LLM-first tech-query flow. The team rejected that as the default path because this app requires deterministic baseline behavior, especially for disjunctive comparisons such as "A or B" and "A vs B". The team redirected implementation to preserve deterministic fallback and stable comparison outputs when orchestration is unavailable or fails, preventing unstable single-entity collapse.
Evidence:
- [app/agents/tech_query_agent.py](app/agents/tech_query_agent.py)
- [tests/test_tech_query_agent.py](tests/test_tech_query_agent.py)
- [README.md](README.md)
- [docs/spec-traceability.md](docs/spec-traceability.md)

### Team can explain where Copilot accelerated development and where manual correction was required
Assessment: Covered.
Explanation: Copilot accelerated development by drafting the pydantic-ai runtime helper layer and repetitive migration/test scaffolding across agent modules. Manual correction was required to preserve deterministic fallback behavior in tech-query and to align documentation/spec artifacts with rubric and CLI schema requirements (for example required Purpose and Requirements sections, plus RAPID artifact completion and evidence linking).
Evidence:
- [app/agents/pydantic_ai_runtime.py](app/agents/pydantic_ai_runtime.py)
- [app/agents/tech_query_agent.py](app/agents/tech_query_agent.py)
- [app/agents/repository_analysis_agent.py](app/agents/repository_analysis_agent.py)
- [tests/test_tech_query_agent.py](tests/test_tech_query_agent.py)
- [tests/test_repository_analysis_agent.py](tests/test_repository_analysis_agent.py)
- [openspec/specs/agent-structured-output-contracts/spec.md](openspec/specs/agent-structured-output-contracts/spec.md)
- [openspec/specs/app-cloud-readiness-evaluation/spec.md](openspec/specs/app-cloud-readiness-evaluation/spec.md)
- [docs/rapid-peer-review.md](docs/rapid-peer-review.md)
- [docs/go-no-go-checklist.md](docs/go-no-go-checklist.md)

## Demonstration and Communication

### Team delivers a 3–5 minute demonstration within the allotted time
Assessment: Human work.
Explanation: Live presentation criterion cannot be proven from source files.
Evidence:
- not a repository-verifiable artifact

### Team explains why design choices were made, not just what was built
Assessment: Partially covered; Human work for live explanation.
Explanation: Design intent is documented in-repository with explicit tradeoffs and rationale (for example, preserving deterministic fallback behavior while adopting pydantic-ai construction, and keeping schema contracts stable during migration). This satisfies the "why" documentation portion, but the rubric still requires a live verbal explanation during the demo session.
Evidence:
- [openspec/changes/refactor-agents-to-pydantic-ai-guardrails/design.md](openspec/changes/refactor-agents-to-pydantic-ai-guardrails/design.md)
- [openspec/changes/refactor-agents-to-llm-orchestrated-tool-execution/design.md](openspec/changes/refactor-agents-to-llm-orchestrated-tool-execution/design.md)
- [openspec/changes/rebuild-agents-with-pydantic-ai-preserving-io/design.md](openspec/changes/rebuild-agents-with-pydantic-ai-preserving-io/design.md)
- [docs/spec-traceability.md](docs/spec-traceability.md)

### Team identifies what they would do differently with more time
Assessment: Human work.
Explanation: Requires explicit retrospective statement.
Evidence:
- no dedicated retrospective document found

### Team answers structured debrief questions live (not relying only on slides)
Assessment: Human work.
Explanation: Live session criterion.
Evidence:
- not repository-verifiable

### Demo is presented as if to a stakeholder/sponsor, not just peers
Assessment: Human work.
Explanation: Presentation style criterion.
Evidence:
- not repository-verifiable

## Quick Summary

Covered in repository evidence:
- Core agent correctness and schema validation
- Tool selection and trajectory logging across agents
- OpenSpec artifacts (proposal/tasks/design)
- Tools and decision-logic tests
- Copilot/agent instruction files and prompt/design artifacts
- RAPID controls artifacts and completed ITC.004/ITC.009 documentation
- Latest local verification run: 134 tests passed

Human work still required:
- Live demo/debrief criteria
- Commit-history process confirmation and proposal-iteration proof presentation
