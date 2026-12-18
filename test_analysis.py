import pandas as pd
import pytest

from cidade_alfa.analysis import validate_and_prepare, aggregate_by_neighborhood


def sample_data():
    return pd.DataFrame({
        "neighborhood": ["Centro", "Centro", "Bela Vista", "Bela Vista"],
        "tourist_attraction": ["Museu", "Museu", "Parque", "Parque"],
        "latitude": [-23.5, -23.5, -23.6, -23.6],
        "longitude": [-46.6, -46.6, -46.7, -46.7],
        "evaluation_date": ["2025-01-01", "2025-01-02", "2025-01-03", "2025-01-04"],
        "score": [9, -1, 8, None],
        "evaluation_id": [1, 2, 3, 4],
    })


def test_validation_removes_missing_and_out_of_range_scores():
    valid, report = validate_and_prepare(sample_data())
    assert len(valid) == 2
    assert report["negative_scores"] == 1
    assert report["missing_scores"] == 1
    assert report["rows_removed"] == 2


def test_aggregation_ranks_neighborhoods():
    valid, _ = validate_and_prepare(sample_data())
    summary, city_average = aggregate_by_neighborhood(valid)
    assert city_average == 8.5
    assert summary.iloc[0]["neighborhood"] == "Centro"
    assert summary.iloc[0]["ranking"] == 1


def test_missing_required_column_raises_error():
    data = sample_data().drop(columns=["score"])
    with pytest.raises(ValueError, match="Colunas obrigatórias ausentes"):
        validate_and_prepare(data)
