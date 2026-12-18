"""Geração de visualizações estáticas e mapa interativo."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import folium


def create_visuals(valid, summary, city_average, output_dir):
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    ordered_neighborhoods = summary["neighborhood"].tolist()
    distributions = [
        valid.loc[valid["neighborhood"] == name, "score"]
        for name in ordered_neighborhoods
    ]

    fig, ax = plt.subplots(figsize=(max(10, len(ordered_neighborhoods) * 0.55), 5))
    ax.boxplot(distributions, tick_labels=ordered_neighborhoods)
    ax.axhline(city_average, linestyle="--", linewidth=1, label=f"Média da cidade: {city_average:.2f}")
    ax.set_title("Distribuição das avaliações por bairro")
    ax.set_ylabel("Nota (0–10)")
    ax.tick_params(axis="x", rotation=55)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output / "score_distribution.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

    center = [
        float(summary["centroid_latitude"].mean()),
        float(summary["centroid_longitude"].mean()),
    ]
    map_view = folium.Map(location=center, zoom_start=11, control_scale=True)
    for row in summary.to_dict(orient="records"):
        color = "green" if row["above_city_average"] else "orange"
        popup = (
            f"<b>{row['neighborhood']}</b><br>"
            f"Ranking: {row['ranking']}<br>"
            f"Média: {row['average_score']:.2f}<br>"
            f"Avaliações válidas: {row['evaluation_count']}<br>"
            f"Pontos turísticos: {row['attraction_count']}<br>"
            "Localização: centróide aproximado dos pontos"
        )
        folium.CircleMarker(
            location=[row["centroid_latitude"], row["centroid_longitude"]],
            radius=8,
            color=color,
            fill=True,
            fill_opacity=0.75,
            popup=folium.Popup(popup, max_width=300),
            tooltip=row["neighborhood"],
        ).add_to(map_view)
    map_view.save(str(output / "neighborhood_map.html"))
