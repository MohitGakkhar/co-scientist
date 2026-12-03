---
name: research-memory
description: Healthcare and biomedical research only. Use for Co-Scientist research memory, checkpoints,
  resuming or exporting research, evidence ledgers, and scientific knowledge graphs or causal maps.
---
# Research memory and scientific knowledge graphs

## Biomedical-only scope gate (mandatory)
This skill is restricted to healthcare and biomedical research. Before researching, generating hypotheses, retrieving data, analysing, or exporting a resumed project, apply [the biomedical scope and governance policy](../co-scientist/references/biomedical-scope.md). If there is no substantive health, disease, biological, clinical, or healthcare-system research objective, explain that Co-Scientist is biomedical-only and decline the out-of-scope work. Apply the same boundary to every command, agent, team, imported checkpoint, database request and interdisciplinary method. Supporting mathematics, engineering, computing, economics or social science is allowed only when directly relevant to an in-scope biomedical question. This restriction takes precedence over older broad examples and defaults. Do not use an invented health connection to bypass the scope.

Use explicit user-controlled portable checkpoints rather than implying a persistent database. Read current context or supplied checkpoint. Do not assume cross-chat state. Never silently store, share or send research data. Ask before saving to a connected destination; use only authorized tools. De-identify sensitive data, avoid secrets, and record access constraints. Keep original data immutable.

## Checkpoint workflow
Create project ID, schema version, revision, timestamp/as-of, scope, objective, constraints, mode, team, tasks, source log, evidence ledger, claim ledger, hypothesis lineage, match log, graph, methods, artifacts, decisions, dissent, limitations, unresolved tasks and next step. Use stable IDs; on revision append changes, mark superseded records, do not silently rewrite prior findings. Record evidence access level and actual completion. Export JSON or Markdown with source links. Use references/checkpoint-schema.json as a structural template. Validate parseability, uniqueness, and foreign keys; if context is truncated explicitly mark missing entries. On resume compare scope and revision, confirm date-sensitive evidence is refreshed, retain original IDs and reconcile conflicts; never invent history. Use `/checkpoint`, `/memory`, `/export`, `/resume` and `/graph` conversationally.

## Knowledge graph
Represent concepts, variables, mechanisms, outcomes, studies, theories, interventions and hypotheses as typed nodes; edges have direction, relation (causes, associated_with, inhibits, predicts, supports, contradicts, measures, part_of, analogous_to), sign, context, evidence IDs, confidence rationale, status and limitations. A correlation edge is not causal. Separate evidence-backed edges from conjectural predictions; capture contradictions as explicit edges. Use stable node and edge IDs; normalize synonyms with aliases, avoid merging distinct concepts. Maintain an evidence trail for every material edge. In causal graphs state confounders, colliders, mediators, selection effects and assumptions; graph structure is a proposed model, not proof. Detect cycles when a DAG is required and discuss feedback loops separately. Export edge list CSV, JSON or Mermaid if suitable, with legend and a readable table. No invented evidence or automatic external graph database.

## Acceptance
All non-hypothetical decisive graph claims trace to verified evidence, unknowns are explicit, no dangling IDs, and checkpoints can be resumed from an actual file or visible context. Keep change log and uncertainty on export.
