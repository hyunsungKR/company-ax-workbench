-- January 2021 GA4 schema: which traffic-source fields exist in the sample?
WITH wanted AS (
  SELECT 1 AS position, 'traffic_source.name' AS field_path
  UNION ALL SELECT 2, 'session_traffic_source_last_click.manual_campaign.campaign_name'
  UNION ALL SELECT 3, 'collected_traffic_source.manual_campaign_name'
  UNION ALL SELECT 4, 'event_params.key'
), january_schema AS (
  SELECT table_name, field_path
  FROM `bigquery-public-data`.ga4_obfuscated_sample_ecommerce.INFORMATION_SCHEMA.COLUMN_FIELD_PATHS
  WHERE table_name BETWEEN 'events_20210101' AND 'events_20210131'
)
SELECT
  wanted.field_path,
  COUNT(DISTINCT january_schema.table_name) AS tables_with_field
FROM wanted
LEFT JOIN january_schema ON wanted.field_path = january_schema.field_path
GROUP BY wanted.position, wanted.field_path
ORDER BY wanted.position;
