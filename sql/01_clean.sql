CREATE TABLE raw AS SELECT * FROM read_csv_auto('raw/orders.csv', types={'created_at':'VARCHAR'});
CREATE TABLE typed AS SELECT * REPLACE (
 CASE lower(trim(city)) WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai' WHEN 'blr' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
  WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram' WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city),
 CASE WHEN created_at LIKE '%Z' THEN strptime(created_at,'%Y-%m-%dT%H:%M:%SZ') + INTERVAL '330 minutes' ELSE strptime(created_at,'%Y-%m-%d %H:%M:%S') END AS ts
FROM raw;
CREATE TABLE dedup AS SELECT * FROM typed QUALIFY row_number() OVER (PARTITION BY order_id, status ORDER BY source_system)=1;
CREATE TABLE orders AS
WITH r AS (SELECT replace(order_id,'-R','') order_id, -sum(gmv) refund FROM dedup WHERE status='REFUNDED' AND NOT is_test GROUP BY 1)
SELECT d.order_id,d.customer_id,d.store_id,d.city,d.ts,gmv,discount,delivery_fee,promised_minutes,delivered_minutes,
 coalesce(refund,0) refund, hour(ts) hr, CASE WHEN hour(ts)<4 THEN 'night' ELSE 'day' END period,
 ts>=TIMESTAMP '2026-09-28' post, coalesce(e.experiment_group,'unassigned') grp,
 0.22*(gmv-discount)+delivery_fee AS revenue, c.rider_cost_per_order+7 AS var_cost
FROM dedup d LEFT JOIN r USING(order_id)
JOIN read_csv_auto('raw/cost_rider_by_hour.csv') c ON c.hour=hour(d.ts)
LEFT JOIN read_csv_auto('raw/experiment_assignment.csv') e USING(customer_id)
WHERE status='DELIVERED' AND NOT is_test;
CREATE TABLE store_nights AS SELECT store_id,city,d::DATE night FROM read_csv_auto('raw/stores.csv'),
 generate_series(TIMESTAMP '2026-09-28',(SELECT date_trunc('day',max(ts)) FROM orders),INTERVAL 1 DAY) t(d) WHERE night_enabled;
