-- Rank products by revenue and divide into four equally sized bands.
WITH totals AS (
 SELECT product,sum(net_pence) AS net_pence FROM sales GROUP BY product
)
SELECT *,NTILE(4) OVER(ORDER BY net_pence DESC,product) AS revenue_quartile
FROM totals ORDER BY revenue_quartile,net_pence DESC,product;
