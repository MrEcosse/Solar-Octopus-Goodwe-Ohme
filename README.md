# Solar-Octopus-Goodwe-Ohme

Balances overnight charging automatically based on learnt daily consumption and predicted solar generation. Prevents Ohme charging during peak power hours from depleting battery.

Home Assistant blueprints for a GoodWe battery inverter on an Octopus off-peak tariff (e.g. Intelligent Octopus Go) with an Ohme EV charger and Forecast.Solar:

| Blueprint | What it does |
|---|---|
| **Solar battery smart charge** | Each evening works out how much to charge the battery in the cheap-rate window, times the charge, holds the battery overnight, and stops it discharging into the car. |
| **Solar, battery and tariff savings report** | Daily report of what solar, battery and the cheap rate save you against a flat standard rate, plus an analysis of whether more battery storage would pay back. |
| **Octopus Power Up** | Phone notifications and reminders for Octoplus free electricity sessions; during a session charges the battery, runs chosen loads and puts the car on max charge. |

## Import

| Blueprint | |
|---|---|
| Solar battery smart charge | [![Open your Home Assistant instance and show the blueprint import dialog with this blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FMrEcosse%2FSolar-Octopus-Goodwe-Ohme%2Fblob%2Fmain%2Fblueprints%2Fautomation%2FMrEcosse%2Fsolar_battery_smart_charge.yaml) |
| Solar, battery and tariff savings report | [![Open your Home Assistant instance and show the blueprint import dialog with this blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FMrEcosse%2FSolar-Octopus-Goodwe-Ohme%2Fblob%2Fmain%2Fblueprints%2Fautomation%2FMrEcosse%2Fsolar_savings_report.yaml) |
| Octopus Power Up (free electricity) | [![Open your Home Assistant instance and show the blueprint import dialog with this blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FMrEcosse%2FSolar-Octopus-Goodwe-Ohme%2Fblob%2Fmain%2Fblueprints%2Fautomation%2FMrEcosse%2Foctopus_power_up.yaml) |
| Ohme — car battery level and charge target | [![Open your Home Assistant instance and show the blueprint import dialog with this blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FMrEcosse%2FSolar-Octopus-Goodwe-Ohme%2Fblob%2Fmain%2Fblueprints%2Fautomation%2FMrEcosse%2Fohme_car_soc_sync.yaml) |

## Install

[![Import smart charge blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FMrEcosse%2FSolar-Octopus-Goodwe-Ohme%2Fblob%2Fmain%2Fblueprints%2Fautomation%2FMrEcosse%2Fsolar_battery_smart_charge.yaml) Solar battery smart charge

[![Import savings report blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FMrEcosse%2FSolar-Octopus-Goodwe-Ohme%2Fblob%2Fmain%2Fblueprints%2Fautomation%2FMrEcosse%2Fsolar_savings_report.yaml) Savings report

Or copy the files from `blueprints/automation/MrEcosse/` into the same folder under your Home Assistant `config` directory and reload automations.

## Requirements

- **GoodWe** (core integration) — battery inverter; tested with a GW5000S-BP (AC-coupled) and Pylontech US2000/US2000C (5 modules, 12 kWh).
- **Octopus Energy** (HACS, BottlecapDave) — the *Off peak* binary sensor sets the charging window.
- **Forecast.Solar** (core) — hourly forecast via `forecast_solar.get_forecast`.
- **Ohme** (core) — charger status, to stop the battery charging the car.
- **Energy dashboard** set up with grid import/export, solar and battery energy. For the savings report, set the import (and export) price to *Use an entity with current price* pointing at the Octopus rate sensors, which creates the cost/compensation sensors it reads.
- A recent Home Assistant release (uses `recorder.get_statistics`).

## Smart charge — how it works

Every evening when off-peak starts:

1. **Load profile** — your average house use for each hour of the day, from the last 28 days of Energy dashboard statistics, weighted towards the same day of the week (washing days, weekends). Car charging and solar-diversion loads (e.g. immersion heaters) are taken out.
2. **Forecast** — tomorrow's hourly Forecast.Solar forecast, scaled by a confidence factor.
3. **Simulation** — steps backwards through the day from the next off-peak start: morning shortfalls, daytime solar surplus refilling the battery, evening shortfalls, with charge/discharge losses, the battery's usable size and its power limits (BMS charge/discharge limit × battery voltage, capped at the inverter rating read from the model name). Load above the discharge limit is treated as bought regardless.
4. **Target** — the lowest charge level that avoids peak-rate import (capped at full), plus a safety margin and your reserve. The reserve is read from the inverter's depth of discharge; capacity is scaled by battery state of health.

Then overnight:

- The battery is **held** (no discharge) using the depth-of-discharge floor, so the house runs on cheap grid power.
- **Eco charge** starts late enough to finish just before off-peak ends, based on the battery's charge limit (the current GoodWe integration always charges at full power, so starting late is the gentle option) and stops at the target.
- When off-peak ends the inverter returns to **General** (self-use) with your normal depth of discharge.

The nightly notification also looks back at the day just ending: last night's target and the level reached by the end of off-peak, expected v actual house use, forecast v actual solar, and when (if) the battery reached its reserve and how much was then bought at peak.

During the day, while the Ohme is charging, the depth of discharge is set to 0 so the battery doesn't empty into the car.

**Vacation:** once the vacation flag has been in its current state for 2+ days, only those days are used for the profile. Before that a vacation factor applies.

**Dry run:** works everything out and sends the nightly notification without changing any inverter settings. Recommended for the first few days.

### Setup

Pick your **battery inverter** (the GoodWe device the battery is on). The blueprint finds its operation mode, depth of discharge, battery charge level, state of health, voltage and charge/discharge limits by their standard names. If any of the required ones can't be found you get a notification saying which. Some GoodWe sensors are disabled by default — enable the battery voltage and limit sensors for the power limits to be used.

### Inverters without "eco_charge"

Some GoodWe inverters (e.g. GW5000S-BP) only offer **general, off_grid, backup, eco** in Home Assistant. For these, set one **Eco (time-of-use) charge slot** in the GoodWe app covering the off-peak window (e.g. 23:30–05:30, charge, to 100%). The blueprint then switches the mode to **eco** to start charging and back to **general** when the target is reached. Keeping the slot inside off-peak means the battery never charges from the grid at peak rate if the mode is ever left on eco.

### GoodWe ES/BP inverters (e.g. GW5000S-BP): charge window script

On these inverters "eco_charge" (even in the experimental GoodWe integration) writes settings the inverter ignores. A fix has been proposed in the goodwe library ([marcelblijleven/goodwe#173](https://github.com/marcelblijleven/goodwe/pull/173), see also [mletenay/home-assistant-goodwe-inverter#481](https://github.com/mletenay/home-assistant-goodwe-inverter/issues/481)); until it reaches the integration, use the script below. The SolarGo app instead writes a **charge window** (start, end, charge power %) with older commands. [`scripts/goodwe_slot.py`](scripts/goodwe_slot.py) sends exactly the same commands locally (UDP port 8899, no extra packages), and keeps the discharge window and its power limit unchanged.

1. Copy `goodwe_slot.py` to `/config/scripts/` (File editor or Studio Code Server).
2. Add to `configuration.yaml` (your inverter's IP) and restart:
   ```yaml
   shell_command:
     goodwe_slot: "python3 /config/scripts/goodwe_slot.py --host 192.168.1.50 {{ action }}"
   ```
3. Test in Developer tools > Actions: `shell_command.goodwe_slot` with `action: status` (read only), then e.g. `action: charge 23:30 05:30 70` — SolarGo should show the same.
4. In the blueprint, keep **Control charging** on and set **Charge window action** to `shell_command.goodwe_slot`.

The script also has `discharge 16:00 19:00 50` (forced discharge window, e.g. to export at a high price) and `discharge-clear` (charge side: `charge`, `charge-clear`; the older `set`/`clear` still work). These send the same commands with the discharge window instead; not yet tested on the inverter, and the blueprint doesn't use them. The discharge power % is also the inverter's general discharge power limit, so `discharge-clear` keeps it.

The blueprint then writes a window from now to the end of off-peak at the power needed to reach the target (gentle charging; 20% ≈ 1 kW on a 5 kW inverter), clears it (00:00–00:00) when the target is reached, and clears any leftover window when off-peak ends. The inverter stays in Eco. Each save makes the inverter pause its control for about a minute, so the script skips writes that change nothing.

### Charging the battery in daytime car slots (Intelligent Octopus Go)

When Octopus schedules the car to smart charge outside 23:30–05:30, the whole house gets the off-peak rate for that slot (within the car's 6-hour allowance; Max Charge/boost is billed at peak). Turn on **Charge the battery in daytime car slots** (needs the Charge window action) and the battery charges from the grid during those slots:

- Runs while the charger status is "charging" outside off-peak and, if set, the Ohme **Charge mode** is smart charge (recommended, excludes Max Charge) and the Octopus **intelligent dispatching** sensor is on (optional; its Ohme support is partial).
- Window: 00:00 to the dispatch end time if known, otherwise a rolling half hour ahead, renewed every 15 minutes during the slot. Power and stop level are settings (default 50% ≈ 2.5 kW, up to 100%) — the car, battery and house all draw at once, so keep within your supply fuse.
- Cleared when the car stops, the battery reaches the slot level, or HA restarts outside a slot. The battery is held (depth of discharge 0) for the whole slot as before.

### Octopus Power Up (free electricity sessions)

[`octopus_power_up.yaml`](blueprints/automation/MrEcosse/octopus_power_up.yaml) — for Octoplus "Power Up" sessions:

- **Phone notification** when a new session or bookable event (weekend happy hour, paid with tokens) appears — book those in the Octopus app.
- **During a session:** charges the battery via the charge window script, switches on the loads you pick (immersion, granny charger), puts the Ohme on Max charge if a car is plugged in, and pauses automations you pick (e.g. solar diversion).
- **Reminder** (default 10 minutes before): says whether the car is plugged in and, with the car's battery level and charge target sensors (e.g. Polestar), suggests raising the target if the car is nearly there — and after the session reminds you to set it back if it was raised.
- **Afterwards:** loads off, Ohme back to smart charge, battery window cleared, paused automations back on. With the grid import sensor set, the end notification says how much you imported during the session and what it would have cost at your normal rate (read from the Octopus integration's current rate sensor automatically).

Enable the integration's Power Up calendar and events entities (disabled by default). In the smart charge blueprint, set **Leave the battery window alone while this is on** to the Power Up calendar, so its car-slot logic doesn't clear the session's window while the car is on Max charge. Everything runs at once, so keep the battery power within your supply fuse.

### Octopus Power Down (saving sessions)

In the smart charge blueprint's **Octopus Power Down** section, pick the Power Down calendar (`calendar.octopus_energy_…_octoplus_power_down`, on during sessions you've joined). When a joined session is within 18 hours:

- the overnight target is at least the **session level** (default 60%) if the session comes before the next off-peak;
- during the day the battery is held at that level (depth of discharge floor);
- at the **top-up time** (default 2 h before), if it is still below, it is charged from the grid just enough to reach it by the start;
- when the session starts, any top-up stops and the normal depth of discharge returns, so the house runs from the battery.

### Ohme — tell the charger the car's battery level

The Ohme can't read the car's battery level, so Intelligent Octopus may plan far more charging than needed. [`ohme_car_soc_sync.yaml`](blueprints/automation/MrEcosse/ohme_car_soc_sync.yaml) copies the car's level (e.g. Polestar battery charge level) into the Ohme's state of charge input when the car is plugged in — only if the car itself reports being connected (e.g. Polestar charger connection status), so another car isn't given the wrong level. Optionally keeps it updated while plugged in. Press Run on the automation to sync now. **Charge target check (optional):** if the car's charge target (which its API can't change) differs from the Ohme's target while plugged in, your phones get a notification with a button that sets the Ohme to match.

### Control charging off (fixed Eco slot)

If you can't control charging from Home Assistant (for example the slot is wiped whenever the mode changes), turn **Control charging** off and keep the inverter in Eco with a fixed charge slot. The blueprint then never changes the operation mode, still stops the car draining the battery during the day, and the nightly notification (marked PLAN ONLY) shows the target it would have set, which helps you choose the slot's charge level for the season.

### Helpers to create

- Number — *normal depth of discharge* (0–100, filled in automatically)
- Number — *overnight target SOC* (0–100)

## Savings report — how it works

Runs nightly (and catches up after a restart). Per day, from long-term statistics:

- House use = import + solar + battery out − export − battery in − diversion loads
- Would have cost = house use × your standard rate
- Actually cost = import cost − export payments (− diverted energy × optional gas-equivalent value)
- Reported for yesterday and the last 7, 30 and 365 days, with self-sufficiency and a projected yearly saving.

**Extra storage analysis** (last 30 days, hourly): peak-rate power bought while the battery was already at its reserve (only the part a battery could supply within its discharge limit), the yearly saving and payback for 2.5–10 kWh more usable storage (charged from whichever is cheaper: lost export payments or the cheap rate), and days where exported solar could have covered all grid use.

Notifications go to the Home Assistant bell and, optionally, to companion app devices.

## Limitations

- Forecast.Solar's free tier is hourly, so short dips average out.
- The target is set once at the start of off-peak.
- Power limits are applied per hour, so short spikes within an hour (kettle plus oven) aren't seen.
- Written for tariffs with a flat peak rate. See [docs/roadmap.md](docs/roadmap.md) for time-varying tariffs and other ideas.
