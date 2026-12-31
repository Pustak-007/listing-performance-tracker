-- Buy versus sell flow of the token per day after launch.
-- Table: dex.trades. "Buy" = the token is the bought side of the swap; on an AMM the
-- swapper is the taker and the pool supplies liquidity. Multi-hop routes through
-- the token count on both sides.
SELECT
  CAST(floor(date_diff('second', TIMESTAMP '{{launch_time}}', block_time) / 86400.0) AS integer) + 1 AS day_n,
  SUM(CASE WHEN token_bought_address = {{token_address}} THEN amount_usd ELSE 0 END) AS taker_buy_usd,
  SUM(CASE WHEN token_sold_address = {{token_address}} THEN amount_usd ELSE 0 END) AS taker_sell_usd
FROM dex.trades
WHERE blockchain = '{{blockchain}}'
  AND block_month >= CAST(date_trunc('month', DATE '{{launch_date}}') AS date)
  AND block_time >= TIMESTAMP '{{launch_time}}'
  AND block_time < TIMESTAMP '{{launch_time}}' + INTERVAL '30' DAY
  AND (token_bought_address = {{token_address}} OR token_sold_address = {{token_address}})
GROUP BY 1
ORDER BY 1
