-- Unique active traders per day after launch.
-- Table: dex.trades. tx_from (the signing wallet) is used instead of taker,
-- because taker is often a router or aggregator contract. A wallet is not a person.
SELECT
  CAST(floor(date_diff('second', TIMESTAMP '{{launch_time}}', block_time) / 86400.0) AS integer) + 1 AS day_n,
  COUNT(DISTINCT tx_from) AS unique_traders
FROM dex.trades
WHERE blockchain = '{{blockchain}}'
  AND block_month >= CAST(date_trunc('month', DATE '{{launch_date}}') AS date)
  AND block_time >= TIMESTAMP '{{launch_time}}'
  AND block_time < TIMESTAMP '{{launch_time}}' + INTERVAL '30' DAY
  AND (token_bought_address = {{token_address}} OR token_sold_address = {{token_address}})
GROUP BY 1
ORDER BY 1
