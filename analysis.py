"""Validação, agregação e exportação dos dados analíticos."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = {
    "neighborhood", "tourist_attraction", "latitude",
    "longitude", "evaluation_date", "score", "evaluation_id",
}


def validate_and_prepare(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Valida campos, identifica problemas e mantém notas no intervalo 0–10."""
    missing_columns = REQUIRED_COLUMNS.difference(raw.columns)
    if missing_columns:
        raise ValueError(f"Colunas obrigatórias ausentes: {sorted(missing_columns)}")

    df = raw.copy()
    df["evaluation_date"] = pd.to_datetime(df["evaluation_date"], errors="coerce")
    df["score"] = pd.to_numeric(df["score"], errors="coerce")
    df["latitude"] = pd.to_numeric(df["latitude"], errors="coerce")
    df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")

    duplicate_ids = int(df["evaluation_id"].duplicated().sum())
    missing_scores = int(df["score"].isna().sum())
    negative_scores = int((df["score"] < 0).sum())
    above_scale_scores = int((df["score"] > 10).sum())
    invalid_dates = int(df["evaluation_date"].isna().sum())
    invalid_coordinates = int(
        (df["latitude"].isna() | df["longitude"].isna()).sum()
    )

    valid_mask = (
        df["score"].between(0, 10, inclusive="both")
        & df["evaluation_date"].notna()
        & df["latitude"].notna()
        & df["longitude"].notna()
        & df["neighborhood"].notna()
    )
    valid = df.loc[valid_mask].copy()
    valid["score"] = valid["score"].astype(float)

    report = {
        "rows_received": int(len(df)),
        "rows_retained": int(len(valid)),
        "rows_removed": int(len(df) - len(valid)),
        "missing_scores": missing_scores,
        "negative_scores": negative_scores,
        "scores_above_10": above_scale_scores,
        "invalid_dates": invalid_dates,
        "invalid_coordinates": invalid_coordinates,
        "duplicate_evaluation_ids": duplicate_ids,
        "score_valid_range": "0–10",
    }
    return valid, report


def aggregate_by_neighborhood(valid: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    """Calcula indicadores por bairro; coordenadas são centróides aproximados."""
    if valid.empty:
        raise ValueError("Não há avaliações válidas para agregar.")

    summary = (
        valid.groupby("neighborhood", as_index=False)
        .agg(
            average_score=("score", "mean"),
            score_std=("score", "std"),
            evaluation_count=("score", "count"),
            attraction_count=("tourist_attraction", "nunique"),
            centroid_latitude=("latitude", "mean"),
            centroid_longitude=("longitude", "mean"),
        )
    )
    city_average = float(valid["score"].mean())
    summary["ranking"] = (
        summary["average_score"]
        .rank(method="dense", ascending=False)
        .astype(int)
    )
    summary["above_city_average"] = summary["average_score"] > city_average
    summary = summary.sort_values(
        ["average_score", "evaluation_count"],
        ascending=[False, False],
    ).reset_index(drop=True)
    return summary, city_average


def export_outputs(
    summary: pd.DataFrame,
    quality_report: dict,
    output_dir: str | Path,
) -> None:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    summary.to_csv(output / "neighborhood_summary.csv", index=False)
    (output / "neighborhood_summary.json").write_text(
        summary.to_json(orient="records", force_ascii=False, indent=2),
        encoding="utf-8",
    )
    (output / "data_quality_report.json").write_text(
        json.dumps(quality_report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
