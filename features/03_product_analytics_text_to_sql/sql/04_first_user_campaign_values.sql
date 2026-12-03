-- January 2021 purchases: list first-user campaign values before classifying them.
WITH purchases AS (
  SELECT
    NULLIF(TRIM(user_pseudo_id), '') AS buyer_id,
    NULLIF(LOWER(TRIM(traffic_source.name)), '') AS first_user_campaign
  FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
  WHERE _TABLE_SUFFIX BETWEEN '20210101' AND '20210131'
    AND event_name = 'purchase'
)
SELECT
  first_user_campaign,
  COUNT(DISTINCT buyer_id) AS unique_buyer_ids,
  COUNT(*) AS purchase_events,
  CASE
    WHEN first_user_campaign IS NULL
      OR first_user_campaign IN ('(not set)', '<other>', '(direct)', '(none)')
      THEN 'excluded'
    ELSE 'retained'
  END AS previous_filter
FROM purchases
GROUP BY first_user_campaign
ORDER BY unique_buyer_ids DESC, first_user_campaign;
