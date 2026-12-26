-- Q13: What share of all ad spend comes from the top 10% of advertisers?
-- Reports both FLOOR(0.10 * 411) = 41 and CEIL(0.10 * 411) = 42.
WITH rest_spend AS (
    SELECT restaurant_id, SUM(cost_inr) AS spend_inr
    FROM fct_ad_clicks
    GROUP BY restaurant_id
),
ranked AS (
    SELECT
        restaurant_id,
        spend_inr,
        ROW_NUMBER() OVER (ORDER BY spend_inr DESC) AS rn,
        COUNT(*) OVER () AS total_advertisers,
        SUM(spend_inr) OVER () AS total_spend
    FROM rest_spend
)
SELECT
    MAX(total_advertisers) AS total_advertisers,
    41 AS top_41_count,
    ROUND(SUM(CASE WHEN rn <= 41 THEN spend_inr ELSE 0 END), 2) AS top_41_spend_inr,
    ROUND(SUM(CASE WHEN rn <= 41 THEN spend_inr ELSE 0 END) * 100.0 / MAX(total_spend), 4) AS top_41_share_pct,
    42 AS top_42_count,
    ROUND(SUM(CASE WHEN rn <= 42 THEN spend_inr ELSE 0 END), 2) AS top_42_spend_inr,
    ROUND(SUM(CASE WHEN rn <= 42 THEN spend_inr ELSE 0 END) * 100.0 / MAX(total_spend), 4) AS top_42_share_pct
FROM ranked;
