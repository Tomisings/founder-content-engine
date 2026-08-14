# Agent Reach assessment — 2026-08-14

## Decision

Keep Agent Reach disabled and outside the Cloud Mobility critical path. Do not install it during this phase.

The correct project is [Panniantong/Agent-Reach](https://github.com/Panniantong/Agent-Reach). The latest formal release reviewed was [v1.5.0](https://github.com/Panniantong/Agent-Reach/releases/tag/v1.5.0) under the [MIT license](https://github.com/Panniantong/Agent-Reach/blob/main/LICENSE). Its moving `main` branch was substantially ahead of that release, so an unpinned install would not be reproducible.

## Security and platform findings

- Agent Reach is a Python installer/router around multiple independently maintained tools and services, not one narrow research API.
- Public webpage reading sends the requested URL and retrieved public content through Jina Reader.
- Public YouTube metadata/subtitles use `yt-dlp`; modern extraction may also require Node or Deno.
- Rich LinkedIn access uses an interactive browser login and stores a persistent profile under `~/.linkedin-mcp/profile/`.
- X functionality can require `auth_token` and `ct0` browser cookies. Those cookies are account credentials and can enable actions beyond research.
- Instagram relies on OpenCLI and an already authenticated desktop Chrome session; the project does not recommend that server-side.
- Configuration/tokens may live in `~/.agent-reach/config.yaml`, with additional channel-specific credential files.
- Optional components can involve Docker, downloaded browsers/binaries, proxies, MCP servers, extensions, and third-party services.

No cookie, browser profile, password, authenticated social session, or API key will be copied into Codex Cloud or this repository. LinkedIn inbox access, X/Instagram authentication, posting, messaging, liking, commenting, Docker-backed channels, proxies, and `--channels=all` are disabled by policy.

## Safe future boundary

If a later evidence gap justifies a small trial, it requires explicit approval and must:

1. Pin a reviewed release or full commit SHA; never install moving `main`.
2. Run isolated and read-only, without `--system`.
3. Permit only public webpage and public YouTube URL retrieval.
4. Use no cookies, logins, browser profiles, Docker, proxies, messaging, or private inbox access.
5. Produce the existing evidence packet only; it receives no database or event-writing access.
6. Preserve source URL, retrieval time, source date/location, claim type, observed behavior, and confidence.
7. Label incomplete distribution visibility as an inference and require human review before import.
8. Fall back to the current public-web workflow on any failure.

This preserves the contract:

```text
Optional public research source -> evidence packet -> validation -> qualification/scoring
```

Agent Reach does not change the ICP, offer, score weights, grade thresholds, or human-controlled outreach model.
