# railspot-tools

Repository tooling used by developers and CI. It is a uv workspace member installed by `uv sync`,
but it is never part of a container image or a deployment.

| Module                           | Command                                           | Purpose                                                                                |
| -------------------------------- | ------------------------------------------------- | -------------------------------------------------------------------------------------- |
| `railspot_tools.data_validation` | `uv run python -m railspot_tools.data_validation` | Validate every file in `data/` against its JSON Schema and check cross-file references |

Tests live in `tests/` and run with the rest of the Python suite (`pnpm test:py`).
