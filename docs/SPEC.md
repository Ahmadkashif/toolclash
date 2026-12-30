# toolclash

**User:** a developer who writes the tool list for an AI agent or an MCP server.

**Job:** find pairs of tools whose wording is so alike that a model may take the wrong one, before users find out.

## Acceptance criteria

1. Reads OpenAI, Anthropic and MCP tool lists. A broken list gives a clear message and exit code 2.
2. Scores every pair from 0 to 1. The order of the two tools does not matter, and clearly different tools stay below the warning line.
3. For each flagged pair it shows the shared words, the words only one side has, and plain notes.
4. The exit code follows a chosen level, so it can run in a build.
5. With example requests it lists the ones whose words fit another tool better.
6. The flags are checked against wrong picks by real models, on tools kept aside from the design, and compared with simpler scores.
7. The demo runs offline and writes one self-contained page.

## Out of scope

Rewriting descriptions, calling a model, wrong arguments, and requests that need no tool.
