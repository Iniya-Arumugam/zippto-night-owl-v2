-- Q1
SELECT count(*) FROM orders;
-- Q2
SELECT city, round(sum(gmv-refund),2) net_gmv FROM orders WHERE post GROUP BY 1 ORDER BY 2 DESC;
-- Q3
SELECT round(100.0*avg((period='night')::INT),2) FROM orders WHERE post;
-- Q4
SELECT period, round(avg(gmv),2) FROM orders WHERE post GROUP BY 1 ORDER BY 1;
-- Q5
SELECT period, round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) FROM orders WHERE post GROUP BY 1 ORDER BY 1;
-- Q6
SELECT period, round((sum(revenue-var_cost) - CASE WHEN period='night' THEN 2300*(SELECT count(*) FROM store_nights) ELSE 0 END)/count(*),2) cm FROM orders WHERE post GROUP BY period ORDER BY 1;
-- Q7
WITH o AS (SELECT city,count(*) n,sum(revenue-var_cost) m FROM orders WHERE post AND period='night' GROUP BY 1), s AS (SELECT city,2300*count(*) c FROM store_nights GROUP BY 1)
SELECT city, round((m-c)/n,2) cm FROM o JOIN s USING(city) ORDER BY 2;
-- Q8
SELECT round(100.0*avg((n>=2)::INT),2) FROM (SELECT customer_id,count(*) n FROM orders WHERE post AND period='night' GROUP BY 1);
-- Q9
SELECT period, round(100*sum(refund)/sum(gmv),3) FROM orders WHERE post GROUP BY 1 ORDER BY 1;
-- Q10
SELECT (SELECT count(*) FROM raw)-(SELECT count(*) FROM dedup);
-- Q11
SELECT count(*) FROM raw WHERE created_at LIKE '%Z';
-- Q12
WITH u AS (SELECT customer_id,experiment_group g FROM read_csv_auto('raw/experiment_assignment.csv')),
n AS (SELECT customer_id,count(*) k FROM orders WHERE post AND period='night' GROUP BY 1)
SELECT g, count(*) users, sum(coalesce(k,0)) orders, round(avg(coalesce(k,0)),5) per_user FROM u LEFT JOIN n USING(customer_id) GROUP BY 1 ORDER BY 1;
