# Working on mcp-lab

## Check

`./scripts/check.sh` runs ruff (lint and format), pyright and pytest, and CI runs the same script.
Extra arguments go to pytest. Run it before every commit; warnings fail the tests.

Fix a lint finding by changing the code. Ruff's complexity, branch, statement and argument limits use
the default thresholds, and the code has no `noqa` or `type: ignore`.

## Where decisions are recorded

- [`docs/superpowers/specs/`](docs/superpowers/specs/): the design of the lab and its milestones.
- [`docs/superpowers/plans/`](docs/superpowers/plans/): the implementation plan of each change.
- [`docs/notes/`](docs/notes/): per-milestone notes, including deliberate choices and known gaps. Read
  the note for the package you are changing, and add to it when you make such a choice.
- [`docs/reviewing.md`](docs/reviewing.md): how to review a branch.
