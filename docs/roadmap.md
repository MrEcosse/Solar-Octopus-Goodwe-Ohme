# Roadmap

## Rate-aware planning (time-varying tariffs)
On a flat peak rate (e.g. Intelligent Octopus Go) it makes no difference to cost when the battery discharges. For Agile, Flux or Cosy:
- Read the planned day's rates from the Octopus Energy `event.…_next_day_rates` entity (published in the afternoon; `current_day_rates` only covers today) as a selectable input.
- Keep battery energy for the most expensive hours, holding it in cheaper daytime hours with the depth-of-discharge floor.
- Charge in the cheapest hours rather than one off-peak block.

## Other ideas
- **Solcast** as an alternative forecast source (low-end estimate, learns shading).
- **Overnight recheck** (~02:00) in case the forecast changes after the evening plan.
- **myenergi Eddi**: its "energy diverted" sensor (myenergi HACS integration, needs a hub) can go in the diversion loads input.
- **Switch-controlled immersions** without metering: template power sensor (rated W when on) → Integral helper (Left method, kWh) → diversion loads.

## Going live checklist
- Run in dry run for a few days and check the nightly targets.
- Keep any manual Eco schedule until dry run is off; afterwards check the inverter is in General during the day with no Eco charge slots left active.
