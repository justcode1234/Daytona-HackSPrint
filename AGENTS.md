# Agent instructions (all coding agents)
- Read this file and CLAUDE.md before changing anything; read docs/HACKATHON_CONTEXT.md for rules.
- Never print, log or commit secrets. `.env` stays git-ignored. Generated code runs only in Daytona, never on the host.
- Reuse `hacksprint/llm.py` (Qwen/Nosana) and `hacksprint/sandbox.py` (Daytona); don't add new client code paths.
- Every network call has a timeout; sandboxes are always deleted in `finally`.
- No fake integrations or invented results. After verifying a task, tick it in docs/IMPLEMENTATION_PLAN.md and record evidence in docs/SPONSOR_INTEGRATIONS.md.
- Priority: P0 working end-to-end flow > P1 extra sponsor depth > P2 polish.
