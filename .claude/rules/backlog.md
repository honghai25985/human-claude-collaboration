# Backlog
GitHub Issues is the only backlog. Use the `gh` CLI.

- Read: `gh issue list`, then `gh issue view N`.
- Publish: whenever something is left unfixed, deferred or limited, run `gh issue create --label LABEL --title TITLE` (add `--milestone` when one applies) with a body stating **Missing**, **Effect**, **Done when**. Do this without being asked, before reporting it.
- Labels: `bug`, `debt`, `blocked`. In a new repository, create the last two with `gh label create`.
- A `shortcut:` comment that is changed gets its issue number: `shortcut(#N):`.
- End of each milestone: review its open issues, resolve those you can, then move or close the rest with a reason. A milestone is not reported finished before this.
- Close with `Fixes #N` in the PR body, or `gh issue close N --comment COMMENT`.
- Issues are public: no personal data, credentials or other secrets.
