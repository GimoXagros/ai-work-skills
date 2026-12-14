# v2026.12.14.1

- Update humanize-korean to 2.5.4-codex.1, Graphify to 0.9.130, twelve Remotion skills to 4.0.549, and Claude Automation Recommender to the reviewed Atlassian documentation update.
- Update Ponytail to 5.4.0, Superpowers to 7.1.0, HyperFrames to 0.10.42, and Claude-Mem to 17.4.1.
- Applied 15 skill updates locally. The Korean preservation gate, Graphify sample graph, HyperFrames launcher, and Firecrawl compatibility fixture passed. All 63 repository tests passed. The production npm audit found zero vulnerabilities.
- Backed up Claude-Mem settings and SQLite databases. The isolated migration passed integrity and record-count checks. The live worker initialized and reported MCP readiness. Existing settings values matched the backup.
- The design-taste-frontend 2.5.1 candidate introduces a Claude-specific Stop hook and requires a separate Codex compatibility review. This release keeps the existing pin.
- Full video renders and individual hook events were outside this validation. The Claude-Mem installer warned about rebuilding the launcher on a Unicode Windows path. The existing launcher responded to its version probe.
