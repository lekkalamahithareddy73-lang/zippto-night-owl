-- Q1 Delivered orders after cleaning
SELECT count(*) AS delivered_orders FROM d;
-- Q2 Net GMV by city since launch
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM d WHERE since GROUP BY city ORDER BY 2 DESC;
-- Q3 Night share of orders since launch (%)
SELECT round(100.0*avg(night),2) AS night_share_pct FROM d WHERE since;
-- Q4 AOV since launch
SELECT iif(night,'night','day') AS period, round(avg(gmv),2) AS aov FROM d WHERE since GROUP BY night;
-- Q5 On-time % since launch
SELECT iif(night,'night','day') AS period, round(100.0*avg(ontime),2) AS on_time_pct FROM d WHERE since GROUP BY night;
-- Q6 Contribution margin per order since launch
SELECT iif(night,'night','day') AS period, round((sum(var_cm) - iif(night,(SELECT sum(cost) FROM fixed),0))/count(*),2) AS cm_per_order FROM d WHERE since GROUP BY night;
-- Q7 Night contribution margin per order by city (most negative first)
SELECT city, round((sum(var_cm)-cost)/count(*),2) AS night_cm_per_order FROM d JOIN fixed USING(city) WHERE since AND night GROUP BY city ORDER BY 2;
-- Q8 Night repeat rate (%)
SELECT round(100.0*avg(n>=2),2) AS repeat_pct, count(*) AS night_customers FROM (SELECT customer_id,count(*) n FROM d WHERE since AND night GROUP BY 1);
-- Q9 Refund rate since launch (%)
SELECT iif(night,'night','day') AS period, round(100.0*sum(refund)/sum(gmv),2) AS refund_rate_pct FROM d WHERE since GROUP BY night;
-- Q10 Duplicate rows removed
SELECT (SELECT count(*) FROM std)-(SELECT count(*) FROM dedup) AS duplicates_removed;
-- Q11 Raw rows stamped in UTC
SELECT count(*) AS utc_rows FROM orders WHERE source_system='legacy_pos';
-- Q12 Night orders per assigned user since launch
WITH x AS (SELECT experiment_group g, count(*) users, (SELECT count(*) FROM d WHERE since AND night AND grp=experiment_group) orders FROM experiment_assignment GROUP BY 1)
SELECT g, users, orders, round(1.0*orders/users,4) AS per_user, round(100.0*((1.0*orders/users)/(SELECT 1.0*orders/users FROM x WHERE g='control')-1),2) AS lift_pct FROM x;
