✅ Capstone Evaluation Rubric

## Agent Functionality and Correctness

☐ Agent runs end-to-end on all defined capstone scenarios without crashing
☐ Outputs conform to the Pydantic models defined in the spec (structured, typed, validated)
☐ Final decision (approve / deny / escalate, or go / no-go) includes supporting rationale tied to evidence
☐ Handles the provided test inputs, including edge cases identified in the capstone brief
☐ Agent selects appropriate tools and calls them with valid arguments (the full trajectory, not just the final output)
☐ Tool docstrings are clear enough that the agent reliably selects the right tool


## Spec-Driven Design Quality
OpenSpec & Documentation

☐ OpenSpec change proposal exists (proposal.md) and is coherent: clear why, what changes, and impact
☐ tasks.md exists with an implementation checklist, and the checklist reflects the actual work completed
☐ design.md present for non-trivial design decisions (or a justified absence for straightforward changes)

Specification Alignment

☐ Spec deltas (specs/ additions or modifications) are present and match what was built
☐ Pydantic models match the spec


## Engineering Quality

☐ Test coverage on the agent's tools (not just the agent class)
☐ Test coverage on decision logic and edge cases, including partial-data scenarios
☐ Error handling on every tool call, with a defined fallback path

(e.g., partial recommendation when a tool is unavailable)


☐ Guardrails on agent inputs and outputs:

schema validation
refusal or escalation paths for out-of-policy requests


☐ No hardcoded secrets or credentials in the repository
☐ Code is readable:

clear naming
good structure
comments where appropriate




## RAPID Controls Execution (FedEx-Specific)

These two RAPID controls are provided as ready-to-use artifacts:

GitHub Copilot peer-review prompt
Go/No-Go checklist template



You invoke and complete them — you do not create them from scratch.


ITC.009 — Code Review and Approval

☐ Review artifact produced via GitHub Copilot RAPID peer-review prompt (docs/rapid-peer-review.md)
☐ All six RAPID Code Work Product criteria addressed:

Modified-file inventory
Author and reviewer identification
InfoSec alignment
Reference Architecture alignment
Documentation adequacy
Behavioral scope compliance


☐ Summary recommendation present:

approved
approved with conditions
not approved




ITC.004 — Go / No-Go Decision


☐ Go/No-Go checklist (docs/go-no-go-checklist.md) completed with all sections filled:

Requirements documented
Code review complete
Test results summary
Outstanding issues
Backout plan
Decision with rationale



☐ Rationale is evidence-backed (not just asserted)


☐ (Brownfield track only)
The agent’s go/no-go output and the team’s checklist are explicitly compared:

Clear articulation of alignment and differences





✅ Note:
Both RAPID controls are graded together as a single category.
Both must be completed to pass.


## AI-Assisted Development Practice


☐ .github/copilot-instructions.md is present, coherent, and customized for the project

(AGENTS.md is acceptable if used instead)



☐ Commit history is preserved and inspectable

No flattened branches
No destructive force-pushes



☐ Prompts, prompt logs, or design notes are present in the repository or deliverables


☐ OpenSpec proposal iteration is visible in commit history

Proposal evolved naturally (not backfilled after implementation)



☐ Team can articulate at least one instance where they:

rejected Copilot output
or redirected it
and explain why



☐ Team can explain:

where Copilot accelerated development
where manual correction was required
(aligned with structured debrief questions)




## Demonstration and Communication

☐ Team delivers a 3–5 minute demonstration within the allotted time
☐ Team explains why design choices were made, not just what was built
☐ Team identifies what they would do differently with more time
☐ Team answers structured debrief questions live (not relying only on slides)
☐ Demo is presented as if to a stakeholder/sponsor, not just peers