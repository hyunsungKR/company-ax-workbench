-- GoogleSQL. January sample profile. Returns grouped counts only.
WITH events AS (
  SELECT
    event_date,
    event_name,
    user_pseudo_id,
    (SELECT MAX(p.value.int_value) FROM UNNEST(event_params) AS p
     WHERE p.key = 'ga_session_id') AS ga_session_id,
    device.category AS device_category,
    NULLIF(TRIM(traffic_source.source), '') AS first_user_source,
    NULLIF(TRIM(traffic_source.medium), '') AS first_user_medium
  FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
  WHERE _TABLE_SUFFIX BETWEEN '20210101' AND '20210131'
)
SELECT
  event_name,
  COUNT(*) AS event_rows,
  MIN(event_date) AS first_event_date,
  MAX(event_date) AS last_event_date,
  COUNTIF(user_pseudo_id IS NULL OR ga_session_id IS NULL) AS missing_session_key_rows,
  COUNTIF(device_category = 'mobile') AS mobile_rows,
  COUNTIF(first_user_source IS NOT NULL AND first_user_medium IS NOT NULL
          AND first_user_source NOT IN ('<Other>', '(not set)')
          AND first_user_medium NOT IN ('<Other>', '(not set)')) AS first_user_source_medium_present_rows
FROM events
GROUP BY event_name
ORDER BY event_rows DESC;
