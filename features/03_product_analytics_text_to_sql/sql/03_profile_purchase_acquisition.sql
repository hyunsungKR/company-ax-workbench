-- January 2021 purchase events. Check first-user campaign coverage before defining the metric.
WITH purchases AS (
  SELECT
    NULLIF(TRIM(user_pseudo_id), '') AS buyer_id,
    NULLIF(LOWER(TRIM(traffic_source.name)), '') AS first_user_campaign
  FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
  WHERE _TABLE_SUFFIX BETWEEN '20210101' AND '20210131'
    AND event_name = 'purchase'
)
SELECT
  COUNT(*) AS purchase_events,
  COUNT(DISTINCT buyer_id) AS unique_buyer_ids,
  COUNT(DISTINCT CASE
    WHEN first_user_campaign NOT IN ('(not set)', '<other>', '(direct)', '(none)')
    THEN buyer_id
  END) AS buyer_ids_with_campaign_name
FROM purchases;
