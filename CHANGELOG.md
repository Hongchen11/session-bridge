# Changelog

All notable changes to `session-bridge` are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Experimental A2A support: an inbound gateway (`a2a-serve`, Agent Card at
  `/.well-known/agent-card.json`, JSON-RPC `message/send`, SSE `message/stream`,
  `tasks/get`, `tasks/cancel`, `tasks/list`) and outbound MCP client tools
  (`a2a_discover`, `a2a_send_task`, `a2a_get_task`) that mirror remote task
  progress into the local ledger.
- Quota telemetry, auto-routing, and rate-limit failover across connected
  coding CLIs (`bridge_get_budgets`, `bridge_report_limit`, `bridge_route_task`).
- App surface-aware wake modes and the `agy-dispatcher` wake-request dispatcher
  for Antigravity conversations.
- Symmetric peer waking between Antigravity and Claude Code, with honest
  `live_wakeup` vs `queued_for_next_turn` delivery reporting.
- `docs/quota-routing.md` guide covering the quota readers, routing policies,
  and failover behavior.

## [0.1.0]

### Added

- Zero-dependency Python 3.9+ MCP server connecting Claude Code, Antigravity,
  Codex CLI, and Gemini CLI.
- Read-only session adapters to list, read, and search sessions across all
  four supported CLIs.
- Shared SQLite WAL task ledger (`bridge.db` + auto-rendered `LEDGER.md`)
  tracking task status, ownership, worktree, branch, and PR links, with
  worktree-collision warnings.
- Cross-agent mailbox with `wait-inbox` watcher tracking and prompt-turn hooks
  scoped to direct and same-repo messages.
- Installer (`session-bridge install` / `doctor`) registering the MCP server,
  hooks, and packaged `session-handoff` skill for each detected CLI.
- Strict security defaults: `0700` data directory, `0600` ledger files, and
  canonical root confinement rejecting symlink escapes and `..` traversal.
