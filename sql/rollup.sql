-- Hierarchical subtotals: year > quarter > month.
SELECT year,quarter,month,GROUPING_ID(year,quarter,month) AS grouping_id,
       count(*) AS lines,sum(units) AS units,sum(net_pence) AS net_pence
FROM sales GROUP BY ROLLUP(year,quarter,month)
ORDER BY year NULLS LAST,quarter NULLS LAST,month NULLS LAST;
