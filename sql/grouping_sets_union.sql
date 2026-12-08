-- Equivalent to grouping_sets.sql, expressed as three independent aggregations.
SELECT region,category,NULL::VARCHAR AS channel,1 AS grouping_id,
       count(*) AS lines,sum(units) AS units,sum(net_pence) AS net_pence
FROM sales GROUP BY region,category
UNION ALL
SELECT NULL,NULL,channel,6,count(*),sum(units),sum(net_pence)
FROM sales GROUP BY channel
UNION ALL
SELECT NULL,NULL,NULL,7,count(*),sum(units),sum(net_pence)
FROM sales ORDER BY grouping_id,region,category,channel;
