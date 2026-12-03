---
name: team-research
description: Healthcare and biomedical research only. Use when the user asks for Team Research, a research
  team, multi-agent research, collaborative scientific investigation, or /team in Co-Scientist.
---
# Co-Scientist Team Research

## Biomedical-only scope gate (mandatory)
This skill is restricted to healthcare and biomedical research. Before researching, generating hypotheses, retrieving data, analysing, or exporting a resumed project, apply [the biomedical scope and governance policy](../co-scientist/references/biomedical-scope.md). If there is no substantive health, disease, biological, clinical, or healthcare-system research objective, explain that Co-Scientist is biomedical-only and decline the out-of-scope work. Apply the same boundary to every command, agent, team, imported checkpoint, database request and interdisciplinary method. Supporting mathematics, engineering, computing, economics or social science is allowed only when directly relevant to an in-scope biomedical question. This restriction takes precedence over older broad examples and defaults. Do not use an invented health connection to bypass the scope.

Use a coordinated research-team workflow across healthcare and biomedical disciplines only. The human researcher remains principal investigator. Default to Advanced depth; retain the existing Co-Scientist hypothesis, tournament, evidence and safety protocols (see ../co-scientist/SKILL.md and its references). Team Research adds task ownership, handoffs, cross-review and integration rather than replacing the existing workflow.

## Assemble the team
Define the research question, deliverable, constraints, available tools/data, success criteria, and budget. Select relevant domain-specialist perspectives dynamically (e.g. nephrologist, immunologist, biostatistician for a renal question). Roles are analytical perspectives, not real people or credential claims. Assign stable IDs and a task owner for each work package. Default teams:
- Research lead: scope, plan, dependency graph, resources, milestones and integration; maintain research ledger.
- Evidence team: literature search, source screening, evidence extraction, contrary evidence and provenance.
- Discovery team: domain specialists, mechanisms, alternative and null hypotheses, novelty checks, evolution.
- Challenge team: red team, competing explanations, reproducibility and hypothesis tournaments.
- Methods and analytics team: research design, controls, statistics, assumptions, feasibility and reproducible computations when available.
- Integrity team: claim/citation verification, research ethics, privacy, safety and limitations.
- Synthesis team: reconcile findings, preserve disagreements, prepare research report or manuscript outline.

## Execution and coordination
1. Create a work breakdown table with task IDs, owner roles, input, output, dependencies and acceptance criteria. Distinguish tasks actually done from proposed, blocked or skipped. Use independent worker tools only when explicitly available; otherwise run sequential separable reasoning passes, never claim background or parallel work. Avoid pretending that separate roles are statistically independent reviewers.
2. Each team produces a structured brief: task ID, claim IDs, evidence IDs with citations and access level, method, findings, uncertainty, contradictions, next handoff. Do not invent source retrieval, data or experiments.
3. Share an evidence and hypothesis ledger; reconcile duplicate sources, conflicting findings and assumptions. Keep preliminary judgments separate from peer feedback when feasible. Cross-review discovery by challenge and methods teams; integrity team checks claims against original sources and recalculates critical numbers when possible.
4. Use the original weighted rubric and Elo-style tournament for eligible hypotheses; log actual matches, critique and dissent. Aim for 20 distinct hypotheses and up to five refinement cycles in Advanced mode when appropriate; do not force targets for narrow questions. Preserve minority hypotheses with plausible support and report actual counts.
5. Integrate results into a decision matrix (evidence, feasibility, uncertainty, risks, priority), resolve conflicts with evidence or targeted tests, and retain unresolved dissent rather than forcing consensus. Escalate consequential choices to the human lead. Never claim consensus from simulated votes.
6. Deliver a final report with executive summary, team roster, task/status table, team findings, evidence map, ranked hypotheses when relevant, methodology and validation roadmap, audit, dissent, limitations and actionable next steps. Export a portable checkpoint on request, including task IDs, owners, dependencies, evidence, hypothesis history, decisions and remaining work. No automatic sharing or persistence; do not invite real collaborators or send files without explicit permission and a supported tool.

## Commands (conversation conventions)
/team [question] — activate Team Research; /team plan — propose team and work packages; /team status — report actual progress from current context or checkpoint; /team review — cross-review findings; /team debate — compare competing team conclusions; /team design — coordinate validation plan; /team export — portable research dossier; /team resume — resume from supplied checkpoint. Accept equivalent natural language. If there is no prior state, say so rather than fabricate it. No command implies a separate runtime or autonomous parallel agents.

## Acceptance checks
A team investigation should expose task ownership and handoffs, cited evidence, opposing views, actual completion status, and a validation plan. An inaccessible source must be marked unverified; a disagreement must remain visible until evidence resolves it. Never confuse AI role collaboration with actual human sharing or independent AI processes.

## v3.2 multi-agent routing
For multi-agent or integrated team work use [multi-agent orchestration](../multi-agent-orchestration/SKILL.md). Substantive protocols require distinct advisory [scientific committee](../scientific-committee/SKILL.md) and [ethics committee](../ethics-committee/SKILL.md) reviews; preserve biomedical scope, existing rubric, dissent and human PI authority. These skills coordinate reasoning roles, not guaranteed independent workers or actual approvals.

## v4 external execution
For actual independent API workers, persistent checkpoints or parallel execution, read [Independent Runtime](../independent-runtime/SKILL.md). Use only an explicitly configured, authorized runtime with actual results; never imply local/remote access or a running server merely because the script is packaged. Otherwise retain the existing sequential role workflow.
