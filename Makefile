# Common development commands. Setup details: README §6.

.DEFAULT_GOAL := help
.PHONY: help develop clean check typecheck format lint test stl layout render render-inspect plates freecad fem fem-status diff studio studio-run

PYTHON_VERSION := $(shell cat .python-version)
UV_RUN := uv run --extra dev --extra diff --extra fem --extra photo --extra studio
# The cadder checkout; its own Makefile builds studio, links the CPSK addon and tests cadder
CADDER_DIR ?= ../cadder

help:  ## List the available commands
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F ':.*## ' '{printf "  make %-9s %s\n", $$1, $$2}'

develop:  ## Set up the development environment (.venv on pyenv's Python, all dependencies; cadder from ../cadder)
	@test -d $(CADDER_DIR) || { echo "cadder is not checked out at $(CADDER_DIR): git clone git@github.com:shevron/cadder.git $(CADDER_DIR)" >&2; exit 1; }
	pyenv install --skip-existing $(PYTHON_VERSION)
	test -d .venv || uv venv --python "$$(pyenv which python)"
	uv sync --extra dev --extra diff --extra fem --extra photo --extra studio
	uv run --extra fem python -m plotzker fem-setup

clean:  ## Remove all generated files (STLs, plates, renders, FreeCAD assembly, caches, build output); keeps .venv
	rm -rf stl plates renders fem/results freecad/*/ freecad/*.FCStd freecad/*.FCBak build dist .pytest_cache .ruff_cache .mypy_cache
	find . -path ./.venv -prune -o -name __pycache__ -type d -exec rm -rf {} +

check: typecheck  ## Run the static code checks (ruff lint + formatting, mypy)
	$(UV_RUN) ruff check .
	$(UV_RUN) ruff format --check .

typecheck:  ## Run the type checks (mypy)
	$(UV_RUN) mypy

format:  ## Re-format the code (ruff format)
	$(UV_RUN) ruff format .

lint:  ## Run ruff linting and apply its automatic fixes
	$(UV_RUN) ruff check --fix .

test:  ## Run the unit tests (pytest)
	$(UV_RUN) python -m pytest

stl:  ## Generate the STLs of all printable parts into stl/
	$(UV_RUN) python -m plotzker stl

layout:  ## Generate the baseboard drilling template (1:1 SVG, A0 PDF), A4 dimension sheets and hole table into docs/
	$(UV_RUN) python -m plotzker layout

render:  ## Generate PNG renders of all parts and assemblies into renders/ (needs the PythonSCAD app)
	$(UV_RUN) python -m plotzker render

render-inspect:  ## Render every view (iso, rear iso, front, rear, left, right, top) into renders/inspect/; NAMES="x_carriage gantry" limits it
	$(UV_RUN) python -m plotzker render --inspect $(NAMES)

ASSEMBLIES ?= machine
plates:  ## Lay out the printed parts on print beds into plates/<assembly>/ (one STL per plate); ASSEMBLIES="carriage machine", BED=220x220
	for name in $(ASSEMBLIES); do $(UV_RUN) python -m plotzker plates $$name $(if $(BED),--bed $(BED)) || exit 1; done

freecad:  ## Build the FreeCAD Assembly (freecad/PenPlotter.FCStd; needs FreeCAD 1.x, see freecad/README.md)
	$(UV_RUN) python -m plotzker freecad

fem:  ## FEM check of parts into fem/results/ (CalculiX from `make develop`); NAMES="x_idler_slider ..."
	$(UV_RUN) python -m plotzker fem $(NAMES)

fem-status:  ## FEM state of every printable part; flags verdicts that are stale (spec or geometry changed)
	$(UV_RUN) python -m plotzker fem-status

diff:  ## Parts changed between revisions: REV_A=HEAD REV_B=WORKTREE (defaults); add ARGS=--all
	$(UV_RUN) python -m plotzker diff $(REV_A) $(REV_B) $(ARGS)

studio:  ## Build cadder studio's front end and the diff report's page in the cadder checkout (needs Node.js)
	$(MAKE) -C $(CADDER_DIR) studio

studio-run: studio  ## Build and start cadder studio on the plotter (http://127.0.0.1:8766/)
	$(UV_RUN) python -m plotzker studio
