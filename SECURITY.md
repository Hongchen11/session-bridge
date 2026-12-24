# Security Policy

`session-bridge` is a local-first tool: it reads coding-CLI session files on
your own machine, keeps a local SQLite mailbox/ledger, and (optionally)
exposes that mailbox through a local Agent2Agent (A2A) gateway. This document
describes the threat model, the security invariants the code maintains, and
how to report a vulnerability.

## Supported Versions

| Version | Supported |
| :--- | :--- |
| Latest release (`0.1.x`) and `main` | ✅ |
| Older releases | ❌ |

Security fixes land on `main` and in the next release. Please upgrade to the
latest release before reporting an issue, in case it is already fixed.

## Reporting a Vulnerability

Please report vulnerabilities privately through GitHub Private Vulnerability
Reporting: open the repository's **Security** tab and choose
**Report a vulnerability**.

- Do **not** open a public issue for a security problem.
- Do **not** include real tokens, message contents, session transcripts, or
  personal home-directory paths in your report; use `~/` placeholders.
- Include the version (`session-bridge --version`), your OS, the affected
  command or MCP tool, and the smallest reproduction you can share safely.

Please allow the maintainer a reasonable amount of time to investigate and
ship a fix before disclosing the issue publicly.

## Threat Model

`session-bridge` assumes a single-user machine where the coding CLIs it
bridges (Claude Code, Antigravity, Codex CLI, Gemini CLI) run as your own OS
user. Within that model it defends against:

- **Other local users** reading your mailbox or ledger.
- **Malicious or corrupted session data** — for example a symlink inside a
  canonical session directory pointing elsewhere on disk — tricking the
  bridge into reading or writing files outside the expected roots.
- **Accidental network exposure** of the mailbox through the A2A gateway or
  the Antigravity dispatcher.
- **Secret leakage** of A2A bearer tokens into transcripts, logs, or the
  ledger.

Out of scope:

- An attacker who already runs code as your OS user. Such an attacker can
  read the same session files and database the bridge can.
- A compromised coding CLI, MCP client, or OS account.
- Physical access to an unlocked machine.

## Security Invariants

These properties are enforced in code and covered by the test suite; a change
that weakens one should be treated as a security regression.

### Filesystem confinement

- Every session-file read goes through `paths.resolve_confined_path`, which
  resolves symlinks and `..` segments **before** checking that the result
  stays inside an allowed root. A symlink inside a session directory that
  points outside the root is rejected.
- The runtime data directory (`~/.local/share/session-bridge/`, or
  `$SESSION_BRIDGE_DIR` when set) is kept at `0700`.
- `bridge.db` and its SQLite `-wal` / `-shm` sidecars are kept at `0600`
  (`paths.enforce_db_permissions`), as is the rendered `LEDGER.md`.

### Loopback-only local services

- The Antigravity `agy-dispatcher` talks to the in-App
  `ConversationService` over loopback HTTP only and refuses a non-loopback
  `ANTIGRAVITY_LS_ADDRESS` host.
- The A2A gateway (`a2a-serve`) binds to `127.0.0.1` by default. Binding to
  any non-loopback host is refused unless a bearer auth token is configured
  (`--auth-token` or `SESSION_BRIDGE_A2A_TOKEN`); see
  `a2a.validate_bind`.

### Secret hygiene

- Outbound A2A tools accept `auth_env_var` — the **name** of an environment
  variable holding the bearer token — so the secret itself never has to
  appear in tool arguments, transcripts, or the ledger. The variable name is
  validated, and an unset or empty variable is an error rather than a
  silent unauthenticated request.
- The repository has zero third-party runtime dependencies (Python 3.9+
  standard library only), which keeps the supply-chain surface small.
- CI runs `scripts/privacy_scan.py`, which rejects committed email
  addresses, tokens, and personal home-directory paths.

## Your Responsibilities

- Keep the A2A gateway on loopback unless you really need remote access. If
  you bind it to a non-loopback address, use a long, random token, pass it
  via an environment variable, and put the gateway behind your own TLS
  terminator or private network — the gateway itself speaks plain HTTP.
- Treat `~/.local/share/session-bridge/bridge.db` and `LEDGER.md` as
  sensitive: they contain message bodies and task notes. Do not share them
  or commit them to a repository.
- Run `session-bridge doctor` after installing or upgrading; it checks the
  installation, storage permissions, and watcher health.
