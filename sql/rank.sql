-- Rank categories within each region; ties receive the same rank.
WITH totals AS (
 SELECT region,category,sum(net_pence) AS net_pence FROM sales GROUP BY region,category
)
SELECT *,RANK() OVER(PARTITION BY region ORDER BY net_pence DESC) AS revenue_rank,
         DENSE_RANK() OVER(PARTITION BY region ORDER BY net_pence DESC) AS dense_rank
FROM totals ORDER BY region,revenue_rank,category;
