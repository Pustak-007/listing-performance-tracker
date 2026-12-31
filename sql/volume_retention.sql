-- DEX volume per 24h window after launch (day 1 = first 24h).
-- Table: dex.trades (Dune curated EVM DEX trades).
-- Each pool hop is a row, so this is volume routed through pools containing the token.
-- Parameters: {{blockchain}}, {{token_address}}, {{launch_date}}, {{launch_time}}
SELECT
  CAST(floor(date_diff('second', TIMESTAMP '{{launch_time}}', block_time) / 86400.0) AS integer) + 1 AS day_n,
  SUM(amount_usd) AS volume_usd,
  COUNT(*) AS trades
FROM dex.trades
WHERE blockchain = '{{blockchain}}'
  AND block_month >= CAST(date_trunc('month', DATE '{{launch_date}}') AS date)
  AND block_time >= TIMESTAMP '{{launch_time}}'
  AND block_time < TIMESTAMP '{{launch_time}}' + INTERVAL '30' DAY
  AND (token_bought_address = {{token_address}} OR token_sold_address = {{token_address}})
GROUP BY 1
ORDER BY 1
