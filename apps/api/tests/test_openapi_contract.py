from pathlib import Path

from railspot_api.openapi import main, render_openapi_document

COMMITTED_CONTRACT = Path(__file__).resolve().parents[1] / "openapi.json"


def test_committed_contract_matches_the_application() -> None:
    committed = COMMITTED_CONTRACT.read_text(encoding="utf-8")

    assert committed == render_openapi_document(), (
        "apps/api/openapi.json is stale: run `pnpm api:generate` and commit the result."
    )


def test_cli_writes_the_document_with_unix_newlines(tmp_path: Path) -> None:
    output = tmp_path / "openapi.json"

    exit_status = main([str(output)])

    assert exit_status == 0
    assert output.read_bytes() == render_openapi_document().encode()
