# Power BI: DAX measures and calculated columns

Data source: `ANT_Data_for_PowerBI.xlsx` (one sheet per pipeline table).

## Relationships
- `drivers[driverid]` 1 → * `geolocation`, `truck_mileage`
- `drivers[driverid]` 1 → 1 `riskfactor`, `driver_mileage`
- `driver_truck_assignments[driverid]` * → 1 `drivers` (single direction, to avoid ambiguous paths)
- `trucks[truckid]` 1 → * `geolocation`, `truck_mileage`, `driver_truck_assignments`; 1 → 1 `avg_mileage`

## Measures
```DAX
Abnormal Events = CALCULATE(COUNTROWS(geolocation), geolocation[event] <> "normal")
Total Readings  = COUNTROWS(geolocation)
Abnormal Rate % = DIVIDE([Abnormal Events], [Total Readings])          -- format: Percentage, 2 decimals
Drivers Above 7 = CALCULATE(COUNTROWS(riskfactor), riskfactor[riskfactor] > 7)
```

## Calculated columns (table: `drivers`)
```DAX
Risk Group = IF(RELATED(riskfactor[riskfactor]) > 7, "High risk", "Low risk")

Truck Model =
LOOKUPVALUE(
    trucks[model], trucks[truckid],
    LOOKUPVALUE(driver_truck_assignments[truckid], driver_truck_assignments[driverid], drivers[driverid])
)

Years Licensed = DATEDIFF(drivers[certified_date], DATE(2013, 6, 30), YEAR)   -- data ends June 2013

Experience Group =
SWITCH(TRUE(),
    drivers[Years Licensed] < 5,  "Under 5 yrs",
    drivers[Years Licensed] < 10, "5–10 yrs",
    "10+ yrs")
```

## Dashboard visuals
- Map of abnormal events in the western US (size = Abnormal Events, `normal` filtered out)
- Drivers by risk factor with a 7.0 constant line
- Stacked bar: event types by truck model
- Line chart: monthly MPG, 2009–2013
- KPI card: Drivers Above 7
