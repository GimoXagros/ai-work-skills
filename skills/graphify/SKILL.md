---
name: graphify
description: "Use when building or querying a local code knowledge graph with Graphify."
---

# graphify

Run `graphify --help`. For deterministic local code analysis use `graphify update <project> --no-cluster`; inspect `graphify-out/graph.json` and query with `graphify query "question" --graph <path>`. Read files to verify graph-derived claims. Graph extraction can miss dynamic relationships. LLM labels and remote ingestion are separate opt-ins. Do not run the global always-on installer or modify AGENTS.md merely to analyze one repository; use this scoped entrypoint.

## Installation and provenance

Reuse a working CLI. If it is missing, check the managed environment in `docs/INTEGRATIONS.md` first. For Graphify alone, use an isolated virtual environment and install only the Graphify package pinned in `integrations-lock.json` (currently `python -m pip install graphifyy==0.9.131`). Verify `graphify --help` in that environment.

Reserve `python setup_integrations.py --install` for an explicitly requested full Windows x64 setup. It also installs unrelated tools and configures global GSD hooks unless `--skip-gsd` is set.

This is an independently authored Codex routing skill. Upstream: https://github.com/Graphify-Labs/graphify/tree/05849b4d4fca94a4cba8b70501346720246106ed. Runtime version and source audit pin are recorded separately in `integrations-lock.json`. Follow the host tool policy and user instructions.
