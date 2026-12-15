<div align="center">

<img src="logo.png" alt="AvoidBlackout Logo" width="120"/>

# AvoidBlackout ⚡

**Smart Power Manager for Home Assistant**

Protect your home from circuit breaker trips — automatically.

[![HACS Badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg?style=for-the-badge)](https://github.com/hacs/integration)
![HA](https://img.shields.io/badge/Home%20Assistant-2024.1+-blue.svg?style=for-the-badge)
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
- **Smart Debounce** — Prevents false shutdowns caused by momentary power spikes.
- **Automatic Restore** — Shed loads are turned back on automatically, either after a fixed time or *smartly* when there is enough headroom. Built-in anti-flapping protection.
- **Persistent** — The list of shed loads survives Home Assistant restarts.
- **Live Configuration** — Change threshold and debounce directly from your dashboard. Changes apply instantly, no restart needed.
- **Premium Card** — A beautiful Lovelace card to monitor status and restore loads with one tap.
- **Smart Notifications** — Included Blueprint for instant alerts on your phone or smart speaker.
- **Test Mode** — Simulate shedding logic without actually turning anything off.
- **Multilingual** — Full Italian 🇮🇹 and English 🇬🇧 support.

---

## 📦 Installation via HACS

1. Open **HACS** in Home Assistant.
2. Go to **Integrations** → click the three-dot menu (top right).
3. Select **Custom Repositories**.
4. Paste this repository URL and select category `Integration`.
5. Click **Download** and restart Home Assistant.

---

## ⚙️ Configuration

After installation, add the integration from **Settings → Devices & Services**:

1. Search for **AvoidBlackout**.
2. **Power Sensors** — Select one or more power sensors (W). If you select multiple, their values are summed (useful for multiple clamp meters).
3. **Threshold** — Set your contracted power limit (e.g. `3300` for a 3 kW contract).
4. **Debounce** — Seconds to wait before acting after the threshold is exceeded.
5. **Priority Order** — Select which devices to manage and in what order they will be turned off.
6. **Automatic Restore** — Choose how shed loads come back (see below).

Later, **Configure** opens a menu with *General*, *Automatic restore* and *Reorder device priority*.

> 💡 **Threshold and Debounce can be changed at any time** — either from the integration settings or directly via the dedicated dashboard entities (see [Exposed Entities](#-exposed-entities)). Changes are applied in real time without restarting the integration.

### 🔁 Automatic restore

Loads are restored **in reverse order** (the last one turned off — i.e. the most important — comes back first), one at a time.

| Mode | Behaviour |
|------|-----------|
| **Off** | Manual restore only (`avoidblackout.restore_loads` or the device itself). Default for existing installations. |
| **Timed** | After *Restore delay* minutes, the load is turned back on if consumption is below the threshold. |
| **Smart** *(default for new installations)* | The load is turned back on when `consumption + load power + safety margin ≤ threshold` holds for *Stable headroom time* seconds. |

| Option | Default | Description |
|--------|---------|-------------|
| Minimum off time | 180 s | A load is never turned back on earlier (protects compressors and heat pumps). |
| Restore delay | 10 min | Timed mode only. |
| Safety margin | 200 W | Smart mode only. |
| Stable headroom time | 60 s | Smart mode only. |
| Maximum attempts | 3 | If a restored load is shed again within 5 minutes, it counts as a failed attempt and the wait doubles (5, 10, 20 min…). After this many failures, automatic restore is suspended for that load. |
| Manual restore only | — | Per-device checkboxes. These loads are shed normally but **never turned back on automatically** (e.g. a bathroom heater or a hob you do not want to come back on while you are away). |

The load power is read from a power sensor on the **same device** as the switch (auto-discovered). If there is none, it is estimated from the drop in total consumption right after shedding.

Turning a shed load back on yourself removes it from the list: AvoidBlackout will not touch it again until the next overload.

The list of shed loads is saved to disk and reloaded after a restart. Loads that are already on, or no longer managed, are dropped; restore times keep counting from the original shed time.

---

## 🔌 Exposed Entities

The integration automatically creates the following entities under the **AvoidBlackout PowerManager** device.

### 🔢 Number Entities (configurable from the dashboard)

| Entity | Description | Unit | Range |
|--------|-------------|------|-------|
| `number.avoidblackout_max_threshold` | Maximum power threshold. Change it to update the limit in real time. | W | 100 – 10,000 |
| `number.avoidblackout_debounce_time` | Wait time before the integration acts. Change it to update the delay in real time. | s | 5 – 300 |

The `number` entities are **bidirectionally synced** with the integration settings: changing the value from either side updates the other automatically.

You can add them to your dashboard as standard cards, or use them in automations to dynamically adjust the threshold and debounce (e.g. based on time of day).

**Example YAML card:**

```yaml
type: entities
title: AvoidBlackout — Configuration
entities:
  - entity: number.avoidblackout_max_threshold
  - entity: number.avoidblackout_debounce_time
```

### 📊 Sensor Entities (read-only)

| Entity | Description |
|--------|-------------|
| `sensor.avoidblackout_status` | System state (`monitoring`, `waiting`, `shedding`) with detailed attributes |

**Status sensor attributes:**

| Attribute | Description |
|-----------|-------------|
| `total_power` | Current total power draw (W) |
| `threshold` | Active power threshold (W) |
| `is_over_threshold` | `true` if power exceeds the threshold |
| `shutdown_entities` | List of devices currently turned off by the integration |
| `shed_loads` | Details of each shed load: name, power, shed time, failed restore attempts, manual-only flag |
| `restore` | Next automatic restore: mode, next load, expected time (`eta`) or required headroom (`needed_power`) |
| `managed_entities_count` | Number of managed devices |
| `test_mode` | `true` if test mode is active |
| `stale_sensors` | Power sensors currently `unavailable`/`unknown`: their last known value is used instead of 0 W |

---

## 🃏 Lovelace Card

The card is registered automatically. To add it to your dashboard, pick it from the card picker or paste this YAML:

```yaml
type: custom:avoidblackout-card
entity: sensor.avoidblackout_status
name: "Energy Monitor"  # Optional
```

<div align="center">
<img src="assets/animation.gif" alt="Card Animation" width="500"/>
</div>

---

## 🔔 Notifications & Blueprint

A Blueprint is included to simplify creating automations that alert you when a load-shedding event begins:

1. Go to **Settings → Automations & Scenes → Blueprints**.
2. Find **Load Shedding Notification (AvoidBlackout)**.
3. Click **Create Automation**.
4. Select the status sensor and your notification service (e.g. `notify.mobile_app_your_phone`).

For more advanced automations, use the `is_over_threshold` attribute as a template trigger:

```yaml
triggers:
  - trigger: template
    value_template: "{{ state_attr('sensor.avoidblackout_status', 'is_over_threshold') }}"
```

---

## 🛠️ Services

| Service | Description |
|---------|-------------|
| `avoidblackout.restore_loads` | Turns shed devices back on immediately (all, or the given `entity_id`). |
| `avoidblackout.reset_history` | Forgets shed devices **without** turning them back on. |
| `avoidblackout.simulate_overload` | Forces a shedding cycle — useful for testing automations. Requires **Test Mode** to be active. |

---

## 🌍 Languages

| Language | Status |
|----------|--------|
| 🇮🇹 Italiano | ✅ Supported |
| 🇬🇧 English | ✅ Supported |

---

## 📄 Changelog

**v1.1.3** — Fixed "Custom element doesn't exist" error on startup by adding `frontend` and `http` dependencies.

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
- [@MazzMat](https://github.com/MazzMat) — unavailable sensor handling, test mode and config flow fixes, development environment and test suite ([#1](https://github.com/davpirelli/AvoidBlackout/pull/1)); automatic restore of shed loads ([#2](https://github.com/davpirelli/AvoidBlackout/pull/2))

Contributions are welcome: open an issue or a pull request.

---

<div align="center">

Made with ❤️ for the Home Assistant community.

*If you find this project useful, please leave a ⭐ on GitHub or [buy me a coffee](https://www.buymeacoffee.com) ☕*

</div>
