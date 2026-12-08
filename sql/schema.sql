-- A deterministic demonstration warehouse; amounts are integer pence.
CREATE TABLE dim_date AS
SELECT CAST(d AS DATE) AS date_key, CAST(year(d) AS INTEGER) AS year,
       CAST(quarter(d) AS INTEGER) AS quarter, strftime(d, '%Y-%m') AS month
FROM generate_series(DATE '2024-01-01', DATE '2025-12-31', INTERVAL '1 day') t(d);
ALTER TABLE dim_date ADD PRIMARY KEY (date_key);

CREATE TABLE dim_region(region_id INTEGER PRIMARY KEY, region VARCHAR NOT NULL UNIQUE);
INSERT INTO dim_region VALUES (1,'North'),(2,'Midlands'),(3,'South'),(4,'Scotland');

CREATE TABLE dim_channel(channel_id INTEGER PRIMARY KEY, channel VARCHAR NOT NULL UNIQUE);
INSERT INTO dim_channel VALUES (1,'Online'),(2,'Store'),(3,'Wholesale');

CREATE TABLE dim_product(product_id INTEGER PRIMARY KEY, category VARCHAR NOT NULL,
                         product VARCHAR NOT NULL UNIQUE, price_pence INTEGER NOT NULL CHECK(price_pence > 0));
INSERT INTO dim_product VALUES
(1,'Home','Desk lamp',3200),(2,'Home','Storage box',1800),(3,'Home','Kitchen scale',2400),
(4,'Office','Notebook set',1200),(5,'Office','Desk organiser',2200),(6,'Office','Monitor stand',4500),
(7,'Technology','USB hub',3500),(8,'Technology','Keyboard',5900),(9,'Technology','Webcam',4900),
(10,'Outdoors','Water bottle',1600),(11,'Outdoors','Day bag',4200),(12,'Outdoors','Camping light',2800);

CREATE TABLE fact_sale(
  line_id BIGINT PRIMARY KEY, date_key DATE NOT NULL REFERENCES dim_date(date_key),
  product_id INTEGER NOT NULL REFERENCES dim_product(product_id),
  region_id INTEGER NOT NULL REFERENCES dim_region(region_id),
  channel_id INTEGER NOT NULL REFERENCES dim_channel(channel_id),
  units INTEGER NOT NULL CHECK(units > 0), unit_price_pence INTEGER NOT NULL CHECK(unit_price_pence > 0),
  discount_pct INTEGER NOT NULL CHECK(discount_pct BETWEEN 0 AND 100),
  net_pence BIGINT NOT NULL CHECK(net_pence >= 0)
);
-- Independent salted hashes distribute the synthetic lines across dimensions.
INSERT INTO fact_sale
WITH sample AS (
 SELECT i AS line_id,
        DATE '2024-01-01' + CAST(hash('date:' || i::VARCHAR) % 731 AS INTEGER) AS date_key,
        1+CAST(hash('product:' || i::VARCHAR) % 12 AS INTEGER) AS product_id,
        1+CAST(hash('region:' || i::VARCHAR) % 4 AS INTEGER) AS region_id,
        1+CAST(hash('channel:' || i::VARCHAR) % 3 AS INTEGER) AS channel_id,
        1+CAST(hash('units:' || i::VARCHAR) % 5 AS INTEGER) AS units,
        5*CAST(hash('discount:' || i::VARCHAR) % 5 AS INTEGER) AS discount_pct
 FROM range(1, 24001) t(i)
)
SELECT s.line_id,s.date_key,s.product_id,s.region_id,s.channel_id,s.units,p.price_pence,
       s.discount_pct, (s.units * p.price_pence * (100-s.discount_pct)) // 100
FROM sample s JOIN dim_product p USING(product_id);

CREATE VIEW sales AS
SELECT f.line_id,d.year,d.quarter,d.month,r.region,c.channel,p.category,p.product,
       f.units,f.unit_price_pence,f.discount_pct,f.net_pence
FROM fact_sale f
JOIN dim_date d USING(date_key)
JOIN dim_region r USING(region_id)
JOIN dim_channel c USING(channel_id)
JOIN dim_product p USING(product_id);
