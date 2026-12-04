# CLAUDE.md — instructions for AI agents working on the DIY Pen Plotter

Everything that applies to humans and agents alike lives in these files. Read them; don't
duplicate their content here.

The plotter's CAD is built on **cadder**, a separate repository checked out beside this one
(`../cadder`, <https://github.com/shevron/cadder>) and installed editable. **cadder owns the
generic rules**; this repository adds only what is about the plotter, and wins only on plotter
topics.

- [`README.md`](README.md): goals, requirements, high-level design and decisions,
  repository layout, setup and commands, **the plotter's contribution rules** (§7: hard rules,
  design constraints, documentation, firmware, the plotter's FEM data).
- [`CODING_STANDARDS.md`](CODING_STANDARDS.md): the plotter's additions to cadder's coding
  standards.
- [`STATUS.md`](STATUS.md): the status line, work plan, open questions, detailed decisions,
  inventory, key numbers, as-built design notes and ideas.
- cadder's [`CODING_STANDARDS.md`](../cadder/CODING_STANDARDS.md) (**how code is written**),
  [`CONTRIBUTING.md`](../cadder/CONTRIBUTING.md) (working process, hand-over checklist, FEM
  checks, measuring) and [`README.md`](../cadder/README.md) (the framework's building blocks and
  commands). Generic code goes to cadder (cadder's `CLAUDE.md` for working there); cadder never
  imports plotzker.

## Starting a session

1. Read `README.md` §7, cadder's `CODING_STANDARDS.md` and `CONTRIBUTING.md`, this repository's
   `CODING_STANDARDS.md` (the rules you must follow) and the `STATUS.md` status line.
2. Read the `STATUS.md` task being worked on, the sections it references, and the linked
   `docs/` files it needs (`docs/controller.md` for electronics/firmware,
   `docs/hardware.md` for part dimensions).

## Finishing a session

- Follow the "task finished" steps in `README.md` §7.1.
- Before handing over a CAD change, follow cadder's `CONTRIBUTING.md` §2 and `README.md` §7.4,
  including the FEM check by the **`cadder:fem-analyst`** sub-agent for structural parts
  (cadder's plugin, enabled in `.claude/settings.json`). Report its verdict; never change loads,
  limits or safety factors to make a part pass without the user's agreement.
- A change in `../cadder` is committed there, with its own test, before the plotter's commit that
  uses it.

## Working style

- Deliver results the user can use directly: files in the project folder, plus a short
  summary of what changed and what's next.
