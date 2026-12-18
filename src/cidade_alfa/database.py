"""Carregamento reproduzível do script Oracle fornecido no projeto, usando SQLite local."""
from __future__ import annotations

import random
import re
import sqlite3
from datetime import date, timedelta
from pathlib import Path


def _read_sql(path: Path) -> str:
    raw = path.read_bytes()
    for encoding in ("utf-8", "cp1252"):
        try:
            return raw.decode(encoding).replace("\r", "")
        except UnicodeDecodeError:
            continue
    raise UnicodeError(f"Não foi possível decodificar o arquivo SQL: {path}")


def _apply_food_updates(connection: sqlite3.Connection, rng: random.Random) -> None:
    """Replica em Python a lógica do bloco PL/SQL de comentários da categoria Alimentação."""
    negative_comments = [
        "Banheiros sujos, filas longas e desorganizacao",
        "Mesa suja, falta de pessoas para antendimento",
        "Demora para fechar a conta, música muito alta",
        "Som de baixa qualidade e falta de empatia com as pessoas",
    ]
    positive_comments = [
        "Excelente lugar para comer",
        "Muito bem organizado",
        "Experiencia excelente",
        "Recomendo muito",
    ]
    rows = connection.execute(
        """
        SELECT a.id_avaliacao, a.nr_nota_avaliacao
        FROM ALFA_AVALIACAO AS a
        JOIN ALFA_EVENTO_PONTO_TURISTICO AS ept
          ON a.id_evento_ponto_turistico = ept.id_evento_ponto_turistico
        JOIN ALFA_PONTO_TURISTICO AS pt
          ON ept.id_ponto_turistico = pt.id_ponto_turistico
        WHERE pt.id_categoria = 3
        """
    ).fetchall()

    start = date(2024, 1, 1)
    number_of_days = (date(2026, 5, 31) - start).days
    for evaluation_id, score in rows:
        comments = negative_comments if score is not None and score <= 6 else positive_comments
        comment = comments[rng.randrange(len(comments))]
        evaluated_at = (start + timedelta(days=rng.randrange(number_of_days))).isoformat()
        connection.execute(
            """
            UPDATE ALFA_AVALIACAO
            SET ds_comentario = ?, dt_avaliacao = ?
            WHERE id_avaliacao = ?
            """,
            (comment, evaluated_at, evaluation_id),
        )


def load_oracle_script(sql_path: str | Path, seed: int = 2026) -> sqlite3.Connection:
    """Executa localmente o DDL/DML do script Oracle em um banco SQLite em memória.

    A adaptação cobre os recursos efetivamente usados no arquivo didático:
    TO_DATE, DBMS_RANDOM, ROWNUM em updates limitados e o bloco PL/SQL de alimentação.
    COMMENT ON, ALTER TABLE e COMMIT são ignorados por não serem necessários
    para a análise neste banco temporário.
    """
    sql_path = Path(sql_path)
    if not sql_path.exists():
        raise FileNotFoundError(f"Script SQL não encontrado: {sql_path}")

    rng = random.Random(seed)
    connection = sqlite3.connect(":memory:")
    connection.create_function("sorteia", 2, lambda low, high: rng.randrange(low, high))

    script = _read_sql(sql_path)
    script = "\n".join(
        line for line in script.splitlines()
        if not line.strip().startswith("--")
    )

    # O bloco procedural Oracle é implementado em Python abaixo.
    plsql_block = re.search(r"\ndeclare.*?\n/\s*\n", script, flags=re.IGNORECASE | re.DOTALL)
    if plsql_block:
        script = script.replace(plsql_block.group(0), "\n")

    statements = [part.strip() for part in re.split(r";\s*\n", script) if part.strip()]
    update_pattern = re.compile(
        r"^update alfa_avaliacao set (?P<set>.*?)\s*"
        r"where id_evento_ponto_turistico in\s*\((?P<sub>.*)\)\s*"
        r"(?:and rownum < (?P<limit>\d+))?$",
        flags=re.IGNORECASE | re.DOTALL,
    )
    random_pattern = re.compile(
        r"TRUNC\(DBMS_RANDOM\.VALUE\((\d+),\s*(\d+)\)\)",
        flags=re.IGNORECASE,
    )

    food_updates_applied = False
    try:
        for statement in statements:
            keyword = statement.split(maxsplit=1)[0].upper()
            if keyword == "CREATE":
                connection.execute(statement)
            elif keyword == "INSERT":
                sqlite_statement = re.sub(
                    r"TO_DATE\('([^']+)'\s*,\s*'YYYY-MM-DD'\)",
                    r"'\1'",
                    statement,
                    flags=re.IGNORECASE,
                )
                connection.execute(sqlite_statement)
            elif keyword == "UPDATE":
                match = update_pattern.match(statement)
                if match:
                    limit = int(match.group("limit")) - 1 if match.group("limit") else -1
                    set_clause = random_pattern.sub(
                        r"sorteia(\1,\2)", match.group("set")
                    )
                    connection.execute(
                        f"""
                        UPDATE ALFA_AVALIACAO
                        SET {set_clause}
                        WHERE id_avaliacao IN (
                            SELECT id_avaliacao
                            FROM ALFA_AVALIACAO
                            WHERE id_evento_ponto_turistico IN ({match.group("sub")})
                            ORDER BY id_avaliacao
                            {"LIMIT " + str(limit) if limit >= 0 else ""}
                        )
                        """
                    )
                else:
                    if not food_updates_applied:
                        _apply_food_updates(connection, rng)
                        food_updates_applied = True
                    connection.execute(statement)
            # COMMENT ON, ALTER TABLE e COMMIT não são necessários no SQLite em memória.

        if not food_updates_applied:
            _apply_food_updates(connection, rng)
        connection.commit()
        return connection
    except Exception:
        connection.close()
        raise


def table_row_counts(connection: sqlite3.Connection) -> dict[str, int]:
    """Retorna a quantidade de registros nas tabelas principais."""
    tables = [
        "ALFA_CATEGORIA", "ALFA_LOCALIZACAO", "ALFA_PONTO_TURISTICO",
        "ALFA_EVENTO", "ALFA_EVENTO_PONTO_TURISTICO", "ALFA_PESSOA",
        "ALFA_AVALIACAO",
    ]
    return {
        table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        for table in tables
    }
