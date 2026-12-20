# Seismic • Owner-supplied problem statement

This is the text supplied by the owner, with headings and line breaks added for reference. [Traceability and test evidence](../seismic-matrix.md) maps these clauses separately from internal release checks.

## Context & Motivation

Commercial AI tools treat literature review and scientific synthesis as single-prompt text generation. This black-box approach results in fabricated citations, superficial keyword-matching, logical contradictions between cited theories, and generic prose filled with conversational filler. High-assurance research demands a different paradigm: AI must act not as an autonomous writer, but as an interactive proposal and search engine governed by human domain expertise, formal verification, and inspectable intermediate states.

## Project Objective

Design, build, and benchmark an open-source, visual research harness that enables researchers to collaboratively design, execute, and inspect agentic workflows for deep literature synthesis and research-gap analysis. Drawing direct inspiration from node-based workflow canvases like Figma Weave, the platform replaces linear chatbot threads with a modular, interactive Directed Acyclic Graph (DAG).

## Core Technical Requirements

### 1. Interactive Workflow Canvas (The "Weave" Engine)

Implement a web-based canvas (e.g., React Flow) where researchers visually construct and modify multi-step pipelines. Nodes must represent modular research operations (Corpus Ingestion, Theoretical Alignment Matrix, Knowledge Graph Extraction, Adversarial Stress-Testing, and Section Synthesis). Every edge must carry an inspectable state, allowing humans to pause, edit schemas, review citations, or roll back at non-negotiable verification gates.

### 2. Heterogeneous Multi-Model Routing

Build a dynamic model gateway (via LiteLLM/OpenRouter) enabling per-node model assignment based on task needs:

- High-reasoning frontier models for theoretical tension analysis.
- Specialized reasoning/code models for formal logic, schema parsing, and ontology generation.
- Local, privacy-preserving open-weight models (e.g., DeepSeek-R1, Llama 3) for proprietary or offline research corpora.

### 3. Decoupled LLM-as-a-Judge Evaluation Engine

Implement an automated adversarial auditor that benchmarks candidate syntheses before human sign-off:

- Mechanistic Coherence Judge: Validates whether cited theories (e.g., tacit knowledge vs. formal automation) logically support the student's thesis without category errors.
- Forensic Style Scrubber: Flags and strips classic LLM prose artifacts (contrastive "Not X, but Y" framing, op-ed imperative hooks, and copy-paste UI chips).
- Topological Graph Auditor: Detects dangling/pendant citations and unclosed reasoning loops.
