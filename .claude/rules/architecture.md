# Architecture
Project layers and their call rules go in `AGENTS.md`. These defaults apply to every project.
- Keep domain logic free of I/O, operating system and user interface code.
- Put platform-specific code in adapters and applications, behind interfaces at the boundary.
- Prefer the standard library, few dependencies and simple designs.
- Keep the supported toolchain and platform versions building.
- Treat external data as untrusted: validate it, bound buffers and queues, and handle disconnects, timeouts and cleanup.
- Make focused changes; preserve public APIs and existing conventions. A public API follows semantic versioning.
