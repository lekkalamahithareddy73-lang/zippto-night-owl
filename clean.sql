CREATE TABLE std AS SELECT order_id,customer_id,store_id,rider_id,
 CASE WHEN lower(trim(city)) IN ('mumbai','bombay') THEN 'Mumbai' WHEN lower(trim(city)) IN ('bengaluru','bangalore','blr') THEN 'Bengaluru'
      WHEN lower(trim(city)) IN ('gurugram','gurgaon') THEN 'Gurugram' WHEN lower(trim(city)) IN ('hyderabad','hyd') THEN 'Hyderabad' ELSE trim(city) END AS city,
 datetime(replace(rtrim(created_at,'Z'),'T',' '), CASE source_system WHEN 'legacy_pos' THEN '+330 minutes' ELSE '+0 minutes' END) AS ist,
 status,gmv,discount,delivery_fee,promised_minutes,delivered_minutes,is_test FROM orders;
CREATE TABLE dedup AS SELECT * FROM (SELECT *, row_number() OVER (PARTITION BY order_id) rn FROM std) WHERE rn=1;
CREATE TABLE clean AS SELECT * FROM dedup WHERE is_test=0;
CREATE TABLE refunds AS SELECT replace(order_id,'-R','') AS order_id, -sum(gmv) AS refund FROM clean WHERE status='REFUNDED' GROUP BY 1;
CREATE TABLE d AS SELECT c.order_id,customer_id,store_id,c.city,ist,gmv,discount,delivery_fee,
 coalesce(refund,0) AS refund, CAST(strftime('%H',ist) AS INT) AS hour,
 CAST(strftime('%H',ist) AS INT)<4 AS night, ist>='2026-09-28' AS since,
 CAST((julianday(date(ist))-julianday('2026-08-03'))/7 AS INT)+1 AS week,
 delivered_minutes<=promised_minutes AS ontime,
 0.22*(gmv-discount)+delivery_fee-h.rider_cost_per_order-7.0 AS var_cm, e.experiment_group AS grp
 FROM clean c LEFT JOIN refunds USING(order_id)
 JOIN cost_rider_by_hour h ON h.hour=CAST(strftime('%H',ist) AS INT)
 LEFT JOIN experiment_assignment e USING(customer_id) WHERE status='DELIVERED';
-- night store cost: every night-enabled store, every night since launch (56 nights)
CREATE TABLE fixed AS SELECT city, count(*)*56*2300.0 AS cost FROM stores WHERE night_enabled=1 GROUP BY city;
