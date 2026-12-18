"""Executa o pipeline Cidade Alfa ponta a ponta."""
from __future__ import annotations

import argparse
from pathlib import Path

from cidade_alfa.database import load_oracle_script, table_row_counts
from cidade_alfa.queries import fetch_evaluations
from cidade_alfa.analysis import validate_and_prepare, aggregate_by_neighborhood, export_outputs
from cidade_alfa.visualization import create_visuals
from cidade_alfa.redis_store import publish_to_redis


def run(sql_path: Path, output_dir: Path, seed: int = 2026, use_redis: bool = False):
    connection = load_oracle_script(sql_path, seed=seed)
    try:
        print("Registros carregados:")
        for table, count in table_row_counts(connection).items():
            print(f"  {table}: {count:,}")

        raw = fetch_evaluations(connection)
        valid, quality_report = validate_and_prepare(raw)
        summary, city_average = aggregate_by_neighborhood(valid)
        export_outputs(summary, quality_report, output_dir)
        create_visuals(valid, summary, city_average, output_dir)

        print(f"\nMédia geral das avaliações válidas: {city_average:.2f}")
        print(f"Registros válidos: {len(valid):,} de {len(raw):,}")
        print(f"Relatório de qualidade: {output_dir / 'data_quality_report.json'}")
        print(f"Resumo por bairro: {output_dir / 'neighborhood_summary.csv'}")
        print(f"Gráfico: {output_dir / 'score_distribution.png'}")
        print(f"Mapa: {output_dir / 'neighborhood_map.html'}")

        if use_redis:
            publish_to_redis(summary)
        return summary, quality_report
    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser(description="Pipeline analítico Cidade Alfa")
    parser.add_argument("--sql", type=Path, default=Path("sql/cria_avaliacao.sql"))
    parser.add_argument("--output", type=Path, default=Path("outputs"))
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--redis", action="store_true", help="Publica o resumo no RedisJSON")
    args = parser.parse_args()
    run(args.sql, args.output, seed=args.seed, use_redis=args.redis)


if __name__ == "__main__":
    main()
