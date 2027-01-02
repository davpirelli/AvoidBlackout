<div align="center">

<img src="logo.png" alt="AvoidBlackout Logo" width="120"/>

# AvoidBlackout ⚡

**Smart Power Manager for Home Assistant**

Protect your home from circuit breaker trips — automatically.

**English** · [Italiano](README.it.md)

[![Marketplace](https://img.shields.io/badge/Home%20Assistant-Marketplace-41BDF5.svg?style=for-the-badge)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=davpirelli&repository=AvoidBlackout&category=integration)
![HA](https://img.shields.io/badge/Home%20Assistant-2024.12+-blue.svg?style=for-the-badge)
![License](https://img.shields.io/badge/license-MIT-green.svg?style=for-the-badge)

</div>

---

**AvoidBlackout** is a smart Home Assistant integration that monitors your home's real-time power consumption and automatically sheds non-essential loads before your circuit breaker trips. Set your power threshold, define which devices to turn off first, and let the integration handle the rest.

<div align="center">

| Normal State | Shedding Active |
|:---:|:---:|
| <img src="assets/card.png" alt="Card Preview" width="340"/> | <img src="assets/card-carichi-off.png" alt="Card Offload" width="340"/> |

</div>

---

## ✨ Features

- **Active Protection** — Monitors power sensors and steps in before the breaker trips.
- **Priority Management** — You decide the order in which devices are turned off.
- **Overload Log** — See what was on, what caused each overload and what was turned off, in a dedicated sidebar panel.
- **Smart Debounce** — Prevents false shutdowns caused by momentary power spikes.
- **Automatic Restore** — Shed loads are turned back on automatically, either after a fixed time or *smartly* when there is enough headroom. Built-in anti-flapping protection.
- **Notifications** — Direct notifications (Companion app, any `notify` entity or service, Home Assistant notification) telling you exactly which loads were shed or restored.
- **Automation-friendly** — Device triggers ("Load shed", "Load restored", …), an event entity, an overload binary sensor and a shed-loads sensor for your own automations.
- **Live Configuration** — Change threshold, debounce and restore mode from your dashboard. Changes apply instantly, no restart needed.
- **Premium Card** — Shows shed loads with power and time, the next restore countdown, and lets you restore loads with one tap.
- **Persistent** — The list of shed loads survives Home Assistant restarts.
- **Test Mode** — Simulate shedding logic without actually turning anything off.
- **Multilingual** — Full Italian 🇮🇹 and English 🇬🇧 support.

---

## 📦 Installation

AvoidBlackout is in the Home Assistant **Marketplace**, included since Home Assistant 2026.11.

1. Go to **Settings → Marketplace** and search for **AvoidBlackout**, or [open it directly](https://my.home-assistant.io/redirect/marketplace_repository/?owner=davpirelli&repository=AvoidBlackout&category=integration).
2. Select **Install**.
3. Restart Home Assistant if asked.

On earlier versions (2024.12 or later), search for **AvoidBlackout** in **HACS**, select **Download** and restart Home Assistant.

---

## ⚙️ Configuration

After installation, add the integration from **Settings → Devices & Services**:

1. Search for **AvoidBlackout**.
2. **Power Sensors** — Select one or more power sensors (W). If you select multiple, their values are summed (useful for multiple clamp meters).
3. **Threshold** — Set your contracted power limit (e.g. `3300` for a 3 kW contract).
4. **Debounce** — Seconds to wait before acting after the threshold is exceeded.
5. **Priority Order** — Select which devices to manage and in what order they will be turned off.
   Optionally pick **Devices to observe**: devices that are never turned off (oven, hob…) but can cause an overload.
6. **Automatic Restore** — Choose how shed loads come back (see below).
7. **Notifications** — Choose where to send notifications (optional).

Later, **Configure** opens a menu with *General*, *Automatic restore*, *Notifications*, *Smart speakers*, *Notification texts* and *Reorder device priority*.

> 💡 If a power sensor becomes `unavailable`, its last known value is used, so consumption is never under-estimated.

### 🔁 Automatic restore

Loads are restored **in reverse order** (the last one turned off — i.e. the most important — comes back first), one at a time.

| Mode | Behaviour |
|------|-----------|
| **Off** | Manual restore only (card button or `avoidblackout.restore_loads`). Default for existing installations. |
| **Timed** | After *Restore delay* minutes, the load is turned back on if consumption is below the threshold. |
| **Smart** *(default)* | The load is turned back on when `consumption + load power + safety margin ≤ threshold` holds for *Stable headroom time* seconds. |

| Option | Default | Description |
|--------|---------|-------------|
| Minimum off time | 180 s | A load is never turned back on earlier (protects compressors and heat pumps). |
| Restore delay | 10 min | Timed mode only. |
| Safety margin | 200 W | Smart mode only. |
| Stable headroom time | 60 s | Smart mode only. |
| Maximum attempts | 3 | If a restored load is shed again within 5 minutes, it counts as a failed attempt and the wait doubles (5, 10, 20 min…). After this many failures, automatic restore is suspended for that load and you get notified. |
| Manual restore only | — | Per-device checkboxes. These loads are shed normally but **never turned back on automatically** (e.g. a bathroom heater or a hob you do not want to come back on while you are away). Restore them from the card or the device. |

The load power is read from a power sensor on the **same device** as the switch (auto-discovered). If there is none, it is estimated from the drop in total consumption right after shedding.

Turning a shed load back on yourself removes it from the list: AvoidBlackout will not touch it again until the next overload.

### 📋 Panel and overload log

The **AvoidBlackout** panel in the sidebar has four tabs:

- **Log** — one entry per overload: probable cause, devices that were on with their power, loads turned off, power curve. Filter by period, cause and outcome.
- **Statistics** — most frequent causes, most shed loads, time over the threshold and a day × hour map, for the period you choose.
- **Priority** — drag devices to change the shedding order and mark the ones to restore manually. Only administrators can change it.
- **Thresholds** — drag the threshold over the consumption of the last 24 hours and see how many times AvoidBlackout would have stepped in. Only administrators can change it. Requires the power sensors to be in the Home Assistant history (`recorder`).

<div align="center">

| Log | Statistics |
|:---:|:---:|
| <img src="assets/panel-log.png" alt="Overload log with probable cause, active devices and power curve" width="400"/> | <img src="assets/panel-statistics.png" alt="Statistics: causes, shed loads and day by hour map" width="400"/> |
| **Priority** | **Thresholds** |
| <img src="assets/panel-priority.png" alt="Shedding priority with drag handles and live power" width="400"/> | <img src="assets/panel-thresholds.png" alt="Draggable threshold over the last 24 hours of consumption" width="400"/> |

</div>

The **probable cause** is the last increase in consumption without which you would have stayed below the threshold. Names and watts are precise for devices with a power sensor; a device without one gets an estimate, and anything else is reported as an *unmonitored device*. Add your large consumers to **Devices to observe** (Configure → General) for better results.

If Home Assistant goes down suddenly during an overload, the entry is marked **Possible blackout** after the restart. If the breaker trips before the power sensor reports the peak, there is nothing to record.

### 🔔 Notifications

From **Configure → Notifications** you can pick any combination of:

- **Notify entities** (`notify.*`, new style),
- **Notify services** such as `notify.mobile_app_my_phone` (Companion app) or `notify.alexa_media_…`,
- a **Home Assistant notification** (persistent, updated in place and dismissed once every load is restored),
- whether to also notify on **restore**.

**Smart speakers** (**Configure → Smart speakers**) get their own short sentences, e.g. *"Oven turned off, consumption is too high."* Pick media players (Google, Sonos, Alexa Media Player…) or notify entities that speak; the right method is used for each. Media players other than Alexa Media Player also need a voice engine (`tts.*`).

**Custom texts** (**Configure → Notification texts**) replace the defaults, separately for speakers and for the other channels. Leave a field empty to keep the default.

| Event | Placeholders |
|-------|--------------|
| Turned off | `{name}` `{power}` `{total}` `{threshold}` `{cause}` `{shed_loads}` |
| Turned back on | `{name}` `{total}` `{threshold}` `{shed_loads}` |
| Restore suspended | `{name}` `{attempts}` |

Example message: *"Turned off Oven (1800 W). Consumption 3650 W, threshold 3300 W. Probable cause: Hob (+1500 W). Shed loads: Dryer, Oven."*

---

## 🔌 Exposed Entities

All entities belong to the **AvoidBlackout PowerManager** device.

| Entity | Description |
|--------|-------------|
| `sensor.avoidblackout_status` | System state (`monitoring`, `waiting`, `shedding`) with detailed attributes (used by the card). |
| `sensor.avoidblackout_shed_loads` | Number of shed loads. Attributes: `names` (e.g. `"Dryer, Oven"`), `entity_ids`, `loads` (power, time, attempts), `shed_power`, `restore`. |
| `binary_sensor.avoidblackout_overload` | `on` while consumption is above the threshold. |
| `event.avoidblackout_activity` | Fires on every `load_shed`, `load_restored`, `overload_started`, `overload_ended`, `restore_blocked`. |
| `select.avoidblackout_restore_mode` | Restore mode (`off`, `timed`, `smart`), changeable live. |
| `number.avoidblackout_max_threshold` | Maximum power threshold (W), changeable live. |
| `number.avoidblackout_debounce_time` | Debounce time (s), changeable live. |

**Status sensor attributes:** `total_power`, `threshold`, `is_over_threshold`, `shutdown_entities`, `shed_loads`, `restore` (next load, ETA or required headroom), `managed_entities_count`, `test_mode`, `last_overload`, `stale_sensors`, `entry_id`.

---

## 🤖 Automations

### Device triggers

In the automation editor choose **Device → AvoidBlackout PowerManager** and pick one of:
*Load shed*, *Load restored*, *Overload started*, *Overload ended*, *Automatic restore suspended*.
The trigger data contains the load name and the full list of shed loads:

```yaml
actions:
  - action: notify.mobile_app_my_phone
    data:
      message: >
        Turned off {{ trigger.event.data.name }}.
        Shed loads: {{ trigger.event.data.shed_loads | join(', ') }}
```

### Events

| Event | When |
|-------|------|
| `avoidblackout_load_shed` | A load was turned off |
| `avoidblackout_load_restored` | A load was turned back on (`source`: `automatic`, `manual`, `external`) |
| `avoidblackout_overload_started` / `avoidblackout_overload_ended` | Consumption crossed the threshold |
| `avoidblackout_restore_blocked` | Automatic restore suspended for a load |
| `powermanager_load_shedding` | Legacy event, kept for compatibility |

Event data: `entity_id`, `name`, `power`, `total_power` (`total_before` on shedding: consumption that caused it), `threshold`, `shed_loads`, `shed_entities`, `attempts`, `cause` / `cause_entity_id` / `cause_power` (on `load_shed` and `overload_ended`), `test_mode`, `entry_id`, `device_id`.

### Logbook

Every event gets a readable entry in the logbook (*Activity*), linked to the load it concerns, e.g.
*"Oven — shed by AvoidBlackout (1800 W): consumption 3400 W, threshold 3300 W"*.
For a logbook card on your dashboard, target the **managed loads** and `binary_sensor.avoidblackout_overload`:

```yaml
type: logbook
title: AvoidBlackout
target:
  entity_id:
    - binary_sensor.avoidblackout_overload
    - switch.oven
    - switch.washing_machine
```

### Blueprint

The optional **AvoidBlackout Notifications** blueprint notifies on shedding (and optionally restore) with the list of shed loads. It is not installed with the integration, import it with this link:

[![Import the blueprint into Home Assistant](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fdavpirelli%2FAvoidBlackout%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Favoidblackout%2Fload_shedding_notification.yaml)

---

## 🃏 Lovelace Card

The card is registered automatically. Pick it from the card picker or paste this YAML:

```yaml
type: custom:avoidblackout-card
entity: sensor.avoidblackout_status
name: "Energy Monitor"  # Optional
```

It shows every shed load with its power and how long ago it was turned off, a **Turn on** button per load, the next automatic restore (countdown or required headroom), **Restore all** and **Forget**.

<div align="center">
<img src="assets/animation.gif" alt="Card Animation" width="500"/>
</div>

---

## 🛠️ Services

| Service | Description |
|---------|-------------|
| `avoidblackout.restore_loads` | Turns shed loads back on immediately (all, or the given `entity_id`). |
| `avoidblackout.reset_history` | Forgets shed loads **without** turning them back on. |
| `avoidblackout.simulate_overload` | Forces a shedding cycle — useful for testing automations. Requires **Test Mode**. |

All services accept an optional `entry_id`; by default they apply to every AvoidBlackout instance.

---

## 🌍 Languages

| Language | Status |
|----------|--------|
| 🇮🇹 Italiano | ✅ Supported |
| 🇬🇧 English | ✅ Supported |

---

## 📄 Changelog

**v1.7.0** — Sidebar panel with overload log, statistics, drag & drop priority and visual thresholds; smart speakers; custom notification texts.

See [CHANGELOG.md](CHANGELOG.md) for the full version history.

## 🧑‍💻 Development

A local Home Assistant test instance with a simulated electrical system lives in `dev/`:

```bash
docker compose -f dev/docker-compose.yml up -d
```

Tests run in Docker:

```bash
docker build -f dev/Dockerfile.test -t avoidblackout-tests dev && docker run --rm -v "$PWD":/app avoidblackout-tests
```

## 🤝 Contributors

- [@davpirelli](https://github.com/davpirelli) — author and maintainer
- [@MazzMat](https://github.com/MazzMat) — unavailable sensor handling, test mode and config flow fixes, development environment and test suite ([#1](https://github.com/davpirelli/AvoidBlackout/pull/1)); automatic restore of shed loads ([#2](https://github.com/davpirelli/AvoidBlackout/pull/2)); notifications, device triggers, new entities, logbook and card ([#3](https://github.com/davpirelli/AvoidBlackout/pull/3))

Contributions are welcome: open an issue or a pull request.

---

<div align="center">

Made with ❤️ for the Home Assistant community.

*If you find this project useful, please leave a ⭐ on GitHub or [buy me a coffee](https://buymeacoffee.com/davpirelli) ☕*

</div>

