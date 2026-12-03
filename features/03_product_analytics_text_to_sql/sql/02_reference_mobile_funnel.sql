-- GoogleSQL. Representative question: where did January's mobile funnel lose sessions?
-- Scope: visible January events only; strict event-time ordering within a session.
WITH events AS (
  SELECT
    user_pseudo_id,
    (SELECT MAX(p.value.int_value) FROM UNNEST(event_params) AS p
     WHERE p.key = 'ga_session_id') AS session_id,
    event_name,
    event_timestamp,
    device.category AS device_category
  FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
  WHERE _TABLE_SUFFIX BETWEEN '20210101' AND '20210131'
    AND event_name IN ('session_start', 'view_item', 'add_to_cart', 'purchase')
    AND user_pseudo_id IS NOT NULL
), mobile_sessions AS (
  SELECT
    user_pseudo_id,
    session_id,
    MIN(IF(event_name = 'session_start', event_timestamp, NULL)) AS start_at,
    ARRAY_AGG(STRUCT(event_name, event_timestamp)) AS timeline
  FROM events
  WHERE session_id IS NOT NULL
  GROUP BY user_pseudo_id, session_id
  HAVING COUNTIF(event_name = 'session_start' AND device_category = 'mobile') > 0
), views AS (
  SELECT *, (SELECT MIN(e.event_timestamp) FROM UNNEST(timeline) AS e
             WHERE e.event_name = 'view_item' AND e.event_timestamp >= start_at) AS view_at
  FROM mobile_sessions
), carts AS (
  SELECT *, (SELECT MIN(e.event_timestamp) FROM UNNEST(timeline) AS e
             WHERE e.event_name = 'add_to_cart' AND e.event_timestamp > view_at) AS cart_at
  FROM views
), purchases AS (
  SELECT *, (SELECT MIN(e.event_timestamp) FROM UNNEST(timeline) AS e
             WHERE e.event_name = 'purchase' AND e.event_timestamp > cart_at) AS purchase_at
  FROM carts
), totals AS (
  SELECT COUNT(*) AS mobile_sessions, COUNTIF(view_at IS NOT NULL) AS viewed_sessions,
         COUNTIF(cart_at IS NOT NULL) AS cart_sessions, COUNTIF(purchase_at IS NOT NULL) AS purchased_sessions
  FROM purchases
)
SELECT *,
       SAFE_DIVIDE(viewed_sessions - cart_sessions, viewed_sessions) AS view_to_cart_drop_rate,
       SAFE_DIVIDE(cart_sessions - purchased_sessions, cart_sessions) AS cart_to_purchase_drop_rate
FROM totals;
