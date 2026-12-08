-- Only the requested business views, rather than the full cube.
SELECT region,category,channel,GROUPING_ID(region,category,channel) AS grouping_id,
       count(*) AS lines,sum(units) AS units,sum(net_pence) AS net_pence
FROM sales GROUP BY GROUPING SETS ((region,category),(channel),())
ORDER BY grouping_id,region,category,channel;
