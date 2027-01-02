# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

---

## [1.7.1] - 2027-01-02

No functional changes since 1.7.0.

### Added
- README in Italian.

### Changed
- New logo and icon.
- Installation instructions updated for the Home Assistant Marketplace.

---

## [1.7.0] - 2027-01-02

Find out what caused an overload, tune the threshold on your real consumption, and get short announcements on smart speakers. Includes everything from the 1.5.0 beta, which had no stable release.

### Added

**AvoidBlackout panel in the sidebar**
- **Log**: every overload with its probable cause, the devices that were on and their power, what was turned off (or failed to turn off) and the power curve. Filter by period, cause and outcome. Keeps the last 300 overloads, with the power curve for the 100 most recent.
- **Possible blackout**: if Home Assistant goes down suddenly during an overload, the log says so after the restart.
- **Statistics**: number of overloads, time over the threshold, most frequent causes, most shed loads and a day × hour map. Click a cause to see its overloads.
- **Priority**: drag devices to change the shedding order, with live power and the "manual restore only" option.
- **Thresholds**: drag the threshold over the last 24 hours of consumption and see how many times AvoidBlackout would have stepped in.
- Everyone can view the panel, only administrators can change settings.

**Notifications**
- **Smart speakers** (Configure → Smart speakers): media players or notify entities that read short sentences.
- **Custom texts** (Configure → Notification texts): one per event, separate for speakers and other channels, with placeholders such as `{name}` and `{cause}`.
- Shedding notifications include the probable cause.

**Configuration, card and automations**
- **Devices to observe** (Configure → General): devices that are never turned off but are considered when looking for the cause, e.g. the oven.
- The card shows the last overload and its cause, with a link to the log.
- `cause`, `cause_entity_id` and `cause_power` in the `load_shed` and `overload_ended` events; `last_overload` attribute on the status sensor.

### Changed
- **Home Assistant 2024.12.0 or later is required** (the integration already used newer APIs).
- Changing the order of managed devices no longer reloads the integration.

### Fixed
- Devices whose power sensor reports kW were considered idle and never shed. They may start being shed after this update.
- Missing icons on the status sensor and on the card's "Automatic restore disabled" line.

---

## [1.4.1] - 2026-12-28

### Changed
- The notifications blueprint moved to `blueprints/automation/avoidblackout/` in the repository root. It is not installed with the integration: the README now has an import link.
- Blueprint texts translated into English. It now requires Home Assistant 2024.10 or later.

### Fixed
- Blueprint: in test mode the notification title is marked with "(TEST)".

### Security
- Card: the `threshold`, `attempts` and `needed_power` attributes are no longer inserted into the HTML unescaped.

---

## [1.4.0] - 2026-12-15

### Added
- **Notifications** ([#3](https://github.com/davpirelli/AvoidBlackout/pull/3), thanks @MazzMat): `notify.*` entities, legacy notify services (e.g. the Companion app) and a single Home Assistant persistent notification, updated on every event and dismissed once all loads are restored. Optional notification on restore. Italian and English messages listing the shed loads.
- Bus events `avoidblackout_load_shed`, `avoidblackout_load_restored` (with `source`: `automatic`, `manual`, `external`), `avoidblackout_overload_started`, `avoidblackout_overload_ended` and `avoidblackout_restore_blocked`. The legacy `powermanager_load_shedding` event is still fired.
- Device triggers for the same events, available in the automation editor.
- Readable logbook entries linked to the affected load.
- New entities: `sensor.avoidblackout_shed_loads`, `binary_sensor.avoidblackout_overload`, `event.avoidblackout_activity`, `select.avoidblackout_restore_mode`.
- Card: per-load power, time since shed, failed attempts, "manual only" flag and a **Turn on** button; next restore countdown or required headroom; separate **Restore all** and **Forget** buttons.
- "Notifications" step in the config flow and in the options menu.

### Changed
- Persistent notification and notification on restore are **on by default**, also for existing installations. They can be turned off from Configure → Notifications.
- All entities are grouped under the "AvoidBlackout PowerManager" device. Existing `entity_id`s are kept.
- Number entities write to the options and changes apply live; a full reload happens only when sensors, managed devices or test mode change.
- Services without `entry_id` apply to every instance (previously only the first one). Service names and descriptions moved to the translations.
- Blueprint updated to the `triggers:` syntax, with the list of shed loads.
- `notify` and `persistent_notification` added to `after_dependencies`.

### Fixed
- The card's single "Restore" button only forgot the shed loads without turning them on; it is replaced by separate **Restore all** and **Forget** buttons.

---

## [1.3.0] - 2026-12-15

### Added
- **Automatic restore of shed loads** ([#2](https://github.com/davpirelli/AvoidBlackout/pull/2), thanks @MazzMat), with three modes:
  - `off`: manual restore only. Default for existing installations, so nothing changes on upgrade.
  - `timed`: restores a load after a delay (default 10 min) if consumption is below the threshold.
  - `smart`: restores a load when `consumption + load power + margin ≤ threshold` holds for a stable time (default 200 W, 60 s). Default for new installations.
- Restore rules: one load at a time in LIFO order, minimum off time (default 180 s, protects compressors and heat pumps), at least 30 s between restores.
- Anti-flapping: a load shed again within 5 minutes counts as a failed attempt and the wait doubles; after N failures (default 3) automatic restore is suspended for that load.
- Per-device "Manual restore only" flag: the load is shed normally but never turned back on automatically.
- Load power read from the power sensor on the same device; otherwise estimated from the drop in total consumption after shedding (fallback 1000 W).
- Shed loads list persisted to `.storage/avoidblackout.<entry_id>` and restored after a Home Assistant restart.
- New `avoidblackout.restore_loads` service: turns shed loads back on immediately (all, or the given `entity_id`).
- Status sensor attributes `shed_loads`, `restore` and `entry_id`.
- "Automatic restore" step in the config flow; the options flow is now a menu (General / Automatic restore / Reorder).

### Changed
- `PowerManager` rewritten: debounce uses Home Assistant timers, `shedding` is an explicit state, and the manager returns to `monitoring` right after the last shed.
- A shed load turned back on manually is removed from the list, without counting as a failed attempt. A load turned off manually is never added.
- Restore settings apply live, without reloading the integration.

### Fixed
- The coordinator now starts before the manager: previously the initial check never ran because `coordinator.data` was still `None`.
- `reset_history` documentation: it forgets shed loads **without** turning them back on (behaviour unchanged).

---

## [1.2.4] - 2026-12-15

### Changed
- Maintenance release for the Home Assistant Marketplace submission, created after a successful validation run. CI uses `actions/checkout` v5.

---

## [1.2.3] - 2026-12-15

### Added
- MIT `LICENSE` file.
- GitHub workflow running the HACS action and hassfest on every push, pull request and nightly.
- Contributors section in the README.

### Fixed
- `hacs.json`: removed the `domain` and `render_readme` keys, no longer allowed.
- `manifest.json`: keys sorted as required by hassfest.
- Declared `CONFIG_SCHEMA` (configuration from the UI only).
- Brand icon resized to 256×256, with a 512×512 `icon@2x.png`.

---

## [1.2.2] - 2026-12-15

### Fixed
- **Unavailable/unknown power sensors** ([#1](https://github.com/davpirelli/AvoidBlackout/pull/1), thanks @MazzMat): the last known value is used instead of 0 W, so an ongoing overload is no longer missed. New `stale_sensors` attribute; no decisions until at least one sensor has reported a value.
- Test mode: devices already shed in the current cycle are skipped instead of picking the first device again.
- Config flow: the confirmation summary is now shown.
- Threshold and debounce accept any integer (step 1 W / 1 s) and are stored as integers.
- Status sensor `threshold` attribute updates immediately after a change from the number entity.

### Changed
- Card registration moved to a helper that runs once per Home Assistant start.
- Added a development environment (`dev/`) and a pytest suite (`tests/`).

---

## [1.2.1] - 2026-05-12

### Fixed
- The card is also registered as a Lovelace dashboard resource, loaded before the dashboard renders, to fix "Custom element doesn't exist: avoidblackout-card" on refresh.

---

## [1.2.0] - 2026-05-12

### Added
- Idle devices are skipped during load shedding: the power sensor of each managed device is auto-discovered through its device, and devices drawing less than 10 W are not turned off. Devices without a power sensor keep the previous behaviour.

---

## [1.1.5] - 2026-05-12

### Fixed
- `ll-rebuild` is dispatched after `customElements.define`, so Lovelace rebuilds cards that failed on the first render.

---

## [1.1.4] - 2026-05-12

### Fixed
- The card's static path is always registered with the async API (`async_register_static_paths`), fixing "Custom element not found" after a dashboard refresh.

---

## [1.1.3] - 2026-03-09

### Fixed
- Added `frontend` and `http` to `manifest.json` dependencies to fix "Custom element doesn't exist: avoidblackout-card" error caused by a race condition during Home Assistant startup.
- Aligned JS version parameter in `__init__.py` with the actual manifest version.

---

## [1.1.0] - 2026-02-19

### Added
- New `number` entities (`max_threshold`, `debounce_time`) to configure the integration live from the HA dashboard, without restarting.
- `update_threshold()` and `update_debounce()` methods on `PowerManager` to apply changes at runtime without a full reload.
- Smart listener in `__init__.py`: applies threshold/debounce changes in real time; performs a full reload only when power sensors or managed devices change.
- New `reorder` step in `OptionsFlow`: allows drag-and-drop style reordering of managed devices via dropdown slots (`pos_0`, `pos_1`, …).
- "Reorder devices" toggle in the options form to access the new reorder step.
- IT/EN translations for the new `number` entities.
- Generic `invalid_input` error message in `strings.json`.
- README: added documentation on the `is_over_threshold` automation trigger and a new section on live threshold configuration via the dashboard.

### Fixed
- Options flow validation now shows the correct specific error for each field (sensors, threshold, debounce, devices) instead of the generic `invalid_input` message.

---

## [1.0.6] - 2026-02-18

### Added
- Images and initial translations added to the integration.
- Card (`avoidblackout-card.js`) updated and registered for HA frontend caching.
- `hacs.json` and `manifest.json` configured for HACS compatibility.
- Comprehensive `README.md` with setup and usage instructions for the card and blueprint.
- Blueprints moved to the correct location for HACS discovery.

---

## [1.0.0] - 2026-02-17

### Added
- Initial release of the AvoidBlackout integration.
- Power monitoring via configurable power sensor entities.
- Automatic load shedding when power exceeds the configured threshold.
- Configurable debounce time to avoid flapping.
- Test mode to simulate actions without actually turning off devices.
- Config flow and options flow for full UI-based setup.
- Status sensor (`sensor.avoidblackout_status`) with `is_over_threshold` attribute for automations.
- `reset_history` service to clear the history of turned-off devices.

---

[Unreleased]: https://github.com/davpirelli/avoidblackout/compare/v1.1.3...HEAD
[1.1.3]: https://github.com/davpirelli/avoidblackout/compare/v1.1.0...v1.1.3
[1.1.0]: https://github.com/davpirelli/avoidblackout/compare/v1.0.6...v1.1.0
[1.0.6]: https://github.com/davpirelli/avoidblackout/compare/v1.0.0...v1.0.6
[1.0.0]: https://github.com/davpirelli/avoidblackout/releases/tag/v1.0.0
