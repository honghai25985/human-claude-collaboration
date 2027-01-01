# Testing and traceability
- Test core logic on its own with mocks; verify integration in the target environment.
- Tests never send requests to real devices or production services.
- Each change adds or updates its tests and the documents it affects.
- Code carries `Satisfies: ID`; a test carries `Test case: TC-nnn` and `Verifies: ID`. Test case IDs are never reused.
- Generate `docs/traceability.md` with the project's trace command when it has one; never edit generated output by hand.
- Run the full check commands from `AGENTS.md` before reporting completion. Report failures, unverified assumptions and remaining risks.
