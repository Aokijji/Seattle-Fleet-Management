let
    Source = PostgreSQL.Database("localhost:5432", "seattle_fleet"),
    Plan = Source{[Schema="public",Item="fleet_replacement_plan"]}[Data],
    Selected = Table.SelectRows(Plan, each List.Contains({"Past Due","Due This Year","Upcoming"}, [status])),
    Ordered = Table.Sort(Selected,{{"years_late",Order.Descending},{"equip_id",Order.Ascending}}),
    Fields = Table.SelectColumns(Ordered,{"equip_id","department","equipment_type","due_year","status","years_late","department_overdue_share","in_service_cost","oldest_threshold","cheapest_threshold","department_threshold","snapshot_date","source_updated_at"})
in
    Fields
