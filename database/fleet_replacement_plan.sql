-- A single release, with one row per asset. Do not pool historical releases.
CREATE OR REPLACE VIEW public.fleet_replacement_plan AS
WITH latest AS (
 SELECT source_updated_at, snapshot_date, equip_id, department, equipment_type,
        estimated_replacement_year AS due_year, in_service_cost,
        extract(year FROM snapshot_date)::int AS base_year
 FROM public.active_fleet
 WHERE source_updated_at = (SELECT max(source_updated_at) FROM public.active_fleet)
), classified AS (
 SELECT *, CASE
   WHEN due_year IS NULL OR due_year <= 0 THEN 'Unknown'
   WHEN due_year < base_year THEN 'Past Due'
   WHEN due_year = base_year THEN 'Due This Year'
   WHEN due_year <= base_year + 5 THEN 'Upcoming'
   ELSE 'Outside Window' END AS status,
   CASE WHEN due_year > 0 THEN greatest(base_year - due_year,0) END AS years_late
 FROM latest
), scored AS (
 SELECT *, (count(*) FILTER (WHERE status='Past Due') OVER dept)::numeric
            / count(*) OVER dept AS department_overdue_share
 FROM classified WINDOW dept AS (PARTITION BY department)
), ranked AS (
 -- Cumulative historical dollars form a threshold for strict priority funding.
 -- One uniform positive multiplier preserves all three rankings.
 SELECT equip_id, sum(in_service_cost) OVER oldest AS oldest_threshold,
        sum(in_service_cost) OVER cheapest AS cheapest_threshold,
        sum(in_service_cost) OVER concentration AS department_threshold
 FROM scored WHERE status='Past Due' AND in_service_cost>0
 WINDOW oldest AS (ORDER BY years_late DESC, equip_id),
        cheapest AS (ORDER BY in_service_cost, years_late DESC, equip_id),
        concentration AS (ORDER BY department_overdue_share DESC,department,years_late DESC,equip_id)
)
SELECT s.*,r.oldest_threshold,r.cheapest_threshold,r.department_threshold
FROM scored s LEFT JOIN ranked r USING(equip_id);
