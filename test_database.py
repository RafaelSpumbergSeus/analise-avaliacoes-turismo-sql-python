from pathlib import Path

from cidade_alfa.database import load_oracle_script, table_row_counts


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SQL_PATH = PROJECT_ROOT / "sql" / "cria_avaliacao.sql"


def test_oracle_script_loads_into_sqlite_with_expected_core_tables():
    connection = load_oracle_script(SQL_PATH, seed=2026)
    try:
        counts = table_row_counts(connection)
        assert counts["ALFA_CATEGORIA"] == 7
        assert counts["ALFA_LOCALIZACAO"] == 27
        assert counts["ALFA_PONTO_TURISTICO"] == 27
        assert counts["ALFA_AVALIACAO"] == 11045
    finally:
        connection.close()
