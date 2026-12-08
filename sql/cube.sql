-- All eight aggregation levels of three dimensions, per month.
SELECT month,region,category,channel,GROUPING_ID(region,category,channel) AS grouping_id,
       count(*) AS lines,sum(units) AS units,sum(net_pence) AS net_pence
FROM sales GROUP BY month,CUBE(region,category,channel)
ORDER BY month,grouping_id,region,category,channel;
