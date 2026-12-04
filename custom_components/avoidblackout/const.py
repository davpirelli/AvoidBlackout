"""Costanti per l'integrazione AvoidBlackout - PowerManager."""

# Dominio dell'integrazione
DOMAIN = "avoidblackout"

# Configuration keys
CONF_POWER_SENSORS = "power_sensors"
CONF_MAX_THRESHOLD = "max_threshold"
CONF_DEBOUNCE_TIME = "debounce_time"
CONF_MANAGED_ENTITIES = "managed_entities"
CONF_TEST_MODE = "test_mode"

# Ripristino automatico
CONF_RESTORE_MODE = "restore_mode"
CONF_RESTORE_DELAY = "restore_delay"  # minuti (modalità a tempo)
CONF_MIN_OFF_TIME = "min_off_time"  # secondi (tutte le modalità)
CONF_RESTORE_MARGIN = "restore_margin"  # Watt (modalità intelligente)
CONF_RESTORE_STABLE_TIME = "restore_stable_time"  # secondi (modalità intelligente)
CONF_RESTORE_MAX_ATTEMPTS = "restore_max_attempts"
# Carichi che non vengono mai riaccesi automaticamente (es. stufette, fornelli)
CONF_MANUAL_RESTORE_ONLY = "manual_restore_only"

RESTORE_MODE_OFF = "off"
RESTORE_MODE_TIMED = "timed"
RESTORE_MODE_SMART = "smart"
RESTORE_MODES = [RESTORE_MODE_OFF, RESTORE_MODE_TIMED, RESTORE_MODE_SMART]

# Default values
DEFAULT_THRESHOLD = 3500  # Watt
DEFAULT_DEBOUNCE = 30  # secondi
DEFAULT_TEST_MODE = False
DEFAULT_RESTORE_MODE = RESTORE_MODE_SMART  # per nuove installazioni
DEFAULT_RESTORE_MODE_LEGACY = RESTORE_MODE_OFF  # entry create prima del ripristino automatico
DEFAULT_RESTORE_DELAY = 10  # minuti
DEFAULT_MIN_OFF_TIME = 180  # secondi: protegge compressori/pompe
DEFAULT_RESTORE_MARGIN = 200  # Watt
DEFAULT_RESTORE_STABLE_TIME = 60  # secondi
DEFAULT_RESTORE_MAX_ATTEMPTS = 3

# Event names
EVENT_LOAD_SHEDDING = "powermanager_load_shedding"

# State machine states
STATE_MONITORING = "monitoring"
STATE_SHEDDING = "shedding"
STATE_WAITING = "waiting"
STATE_TEST_MODE = "test_mode"

# Attributi per verificare sensori di potenza validi
POWER_UNIT_OF_MEASUREMENT = "W"

# Soglia minima in Watt sotto la quale un dispositivo è considerato "non in uso"
# e viene saltato durante il load shedding (evita di spegnere device a 0W mentre
# device successivi nella lista priorità stanno consumando).
DEVICE_IDLE_POWER_THRESHOLD = 10

# Potenza stimata di un carico quando non c'è un sensore dedicato e non è stato
# possibile misurare il calo del consumo totale dopo lo sgancio.
DEFAULT_UNKNOWN_LOAD_POWER = 1000  # Watt
# Secondi dopo lo sgancio in cui si misura il calo del consumo totale
POWER_DROP_MEASURE_DELAY = 10

# Ripristino: intervallo di valutazione e anti-flapping
RESTORE_TICK_INTERVAL = 5  # secondi
RESTORE_MIN_GAP = 30  # secondi minimi tra due ripristini consecutivi
FLAP_WINDOW = 300  # secondi: se ri-sganciato entro questa finestra = tentativo fallito
RESTORE_BACKOFF_BASE = 300  # secondi, raddoppia a ogni tentativo fallito

# Persistenza
STORAGE_VERSION = 1
STORAGE_KEY = "avoidblackout.{}"

# Service names
SERVICE_SIMULATE_OVERLOAD = "simulate_overload"
SERVICE_RESET_HISTORY = "reset_history"
SERVICE_RESTORE_LOADS = "restore_loads"

# Error messages keys
ERROR_INVALID_POWER_SENSORS = "invalid_power_sensors"
ERROR_NO_DEVICES_SELECTED = "no_devices_selected"
ERROR_THRESHOLD_INVALID = "threshold_invalid"
ERROR_DEBOUNCE_INVALID = "debounce_invalid"
ERROR_CANNOT_CONNECT = "cannot_connect"
ERROR_UNKNOWN = "unknown"

# Info messages
INFO_SETUP_COMPLETE = "Setup complete"
INFO_TEST_MODE_ACTIVE = "Test mode active"
INFO_LOAD_SHEDDING_TRIGGERED = "Load shedding triggered"

# Limiti validazione
MIN_THRESHOLD = 100  # Watt
MAX_THRESHOLD = 10000  # Watt
MIN_DEBOUNCE = 5  # secondi
MAX_DEBOUNCE = 300  # secondi
THRESHOLD_STEP = 1  # Watt
DEBOUNCE_STEP = 1  # secondi

# Domini dei dispositivi gestibili
MANAGED_DOMAINS = ["switch", "light"]
