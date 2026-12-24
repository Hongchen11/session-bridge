# Troubleshooting

Common setup problems, in symptom → cause → fix form. Paths below use `~/`
for your home directory. When in doubt, start with
[Verifying your installation](#verifying-your-installation).

## New MCP tools do not show up in my client

**Symptom.** You ran `session-bridge install` (or upgraded `session-bridge`),
but your coding CLI still shows the old tool list — new `bridge_*` or
`list_*_sessions` tools are missing.

**Cause.** MCP clients cache the tool list they fetched when the server was
registered or when the client session started. Re-registering or upgrading
the server does not refresh a running client's cache.

**Fix.**

1. Re-run the installer so the registration points at the current version:

   ```bash
   session-bridge install
   ```

2. Fully restart the client (or disconnect and reconnect the
   `session-bridge` MCP server in the client's MCP settings) so it fetches
   a fresh tool list. Starting a new conversation in the same client
   process is usually not enough.
3. Verify the installation (see below), then check the tool list again.

## `agy --conversation <id>` fails with `trajectory not found`

**Symptom.** Resuming an Antigravity conversation from the CLI fails:

```text
agy --conversation <id>
# trajectory not found
```

**Cause.** Antigravity Desktop App conversations
(`~/.gemini/antigravity`) and CLI conversations
(`~/.gemini/antigravity-cli`) live in separate stores. `agy --conversation`
only resumes CLI threads, so it cannot find a thread that was created in
the Desktop App.

**Fix.** Do not resume App threads with `agy --conversation`. Instead:

- Use `session-bridge wake --target <id> --mode spawn` for a context-bridged
  headless wake: it runs a fresh `agy --print` responder without
  `--conversation`, reads the waiting inbox message, and leaves a summary
  note for the original thread.
- Or keep the App thread reachable with an in-App dispatcher: run
  `session-bridge agy-dispatcher` inside an Antigravity App shell so
  `wake_request` messages spawn new visible conversations in the App UI.
- `bridge_send_message` reports `target_surface`, `dispatcher_pids`, and
  the valid `wake_options` for a recipient — use those to pick a wake path
  that matches the thread's surface instead of guessing.

## `agy-dispatcher` is blocked by the terminal sandbox

**Symptom.** `session-bridge agy-dispatcher` fails to reach the in-App
`ConversationService`, with errors such as `PermissionError` or a refused /
blocked connection to `localhost`, even though the Antigravity App is
running.

**Cause.** The dispatcher talks to the App over loopback HTTP. A sandboxed
shell (for example a terminal sandbox that blocks `localhost` networking or
access to protected directories) prevents that loopback connection, so the
dispatcher cannot deliver `wake_request` messages.

**Fix.**

1. Run `session-bridge agy-dispatcher` from a regular (non-sandboxed)
   terminal inside the Antigravity App shell, not from a sandboxed shell.
2. Make sure the Antigravity App is running and signed in before starting
   the dispatcher; the dispatcher only forwards wake requests, it does not
   start the App.
3. If you only need a one-off wake rather than a standing dispatcher, use
   `session-bridge wake --target <id> --mode spawn` instead, which does not
   need the loopback `ConversationService` connection.

Note that the dispatcher intentionally refuses non-loopback
`ANTIGRAVITY_LS_ADDRESS` hosts — pointing it at a remote address is not a
workaround.

## Verifying your installation

Run the built-in health check:

```bash
session-bridge doctor
```

It reports the installed version, Python version, home directory, and the
state of the MCP registrations, hooks, skills, storage permissions, and
watchers. For machine-readable output (for example to attach to a bug
report — check it for personal paths first):

```bash
session-bridge doctor --json
```

`doctor` exits non-zero when the storage permissions check fails. The
runtime data directory (`~/.local/share/session-bridge/`) should be `0700`
and `bridge.db` (plus its `-wal` / `-shm` sidecars) `0600`; re-running
`session-bridge install` and then `session-bridge doctor` again is the
first thing to try if permissions look wrong.

If `doctor` looks healthy but a client still cannot see the tools, the
problem is almost always the client's cached MCP tool list — restart the
client as described in
[New MCP tools do not show up in my client](#new-mcp-tools-do-not-show-up-in-my-client).
