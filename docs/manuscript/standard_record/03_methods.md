# Methods and repository structure

The Python package lives under `src/template_sia/` with task tests under `tests/` and task/configuration data under `data/`. The manuscript config, preamble, layer contract, bibliography, authored tokenized sections, and figure assets live in `docs/manuscript/`; rendering uses the pinned `docxology/template` SDK conventions described in README and standalone docs. Deterministic fixture replay and fail-closed loop validation gate changes; optional Docker/Ollama lanes are explicitly opt-in.
