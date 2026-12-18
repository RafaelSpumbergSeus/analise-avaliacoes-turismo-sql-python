-- Extração analítica: avaliações de pontos turísticos ativos.
-- A CTE prepara os dados relacionais; a função de janela contextualiza
-- o volume de avaliações de cada bairro sem reduzir o detalhe das linhas.

WITH evaluation_base AS (
    SELECT
        loc.nm_bairro AS neighborhood,
        poi.nm_ponto_turistico AS tourist_attraction,
        poi.nr_latitude AS latitude,
        poi.nr_longitude AS longitude,
        evaluation.dt_avaliacao AS evaluation_date,
        evaluation.nr_nota_avaliacao AS score,
        evaluation.id_avaliacao AS evaluation_id,
        COUNT(*) OVER (
            PARTITION BY loc.nm_bairro
        ) AS neighborhood_evaluation_rows
    FROM ALFA_LOCALIZACAO AS loc
    INNER JOIN ALFA_PONTO_TURISTICO AS poi
        ON poi.id_localizacao = loc.id_localizacao
    INNER JOIN ALFA_EVENTO_PONTO_TURISTICO AS event_poi
        ON event_poi.id_ponto_turistico = poi.id_ponto_turistico
    INNER JOIN ALFA_AVALIACAO AS evaluation
        ON evaluation.id_evento_ponto_turistico =
           event_poi.id_evento_ponto_turistico
    WHERE poi.st_ponto_turistico = 'A'
)
SELECT
    neighborhood,
    tourist_attraction,
    latitude,
    longitude,
    evaluation_date,
    score,
    evaluation_id,
    neighborhood_evaluation_rows
FROM evaluation_base
ORDER BY neighborhood, tourist_attraction, evaluation_date, evaluation_id;
