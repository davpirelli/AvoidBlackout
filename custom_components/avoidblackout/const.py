"""Costanti per l'integrazione AvoidBlackout - PowerManager."""

# Dominio dell'integrazione
DOMAIN = "avoidblackout"

# Configuration keys
CONF_POWER_SENSORS = "power_sensors"
CONF_MAX_THRESHOLD = "max_threshold"
CONF_DEBOUNCE_TIME = "debounce_time"
CONF_MANAGED_ENTITIES = "managed_entities"
CONF_TEST_MODE = "test_mode"
# Dispositivi non sganciabili ma osservati per capire la causa dei sovraccarichi
CONF_OBSERVED_ENTITIES = "observed_entities"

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

# Notifiche
CONF_NOTIFY_ENTITIES = "notify_entities"  # entità notify.* (nuovo stile)
CONF_NOTIFY_SERVICES = "notify_services"  # servizi legacy, es. notify.mobile_app_iphone
CONF_NOTIFY_PERSISTENT = "notify_persistent"
CONF_NOTIFY_ON_RESTORE = "notify_on_restore"

# Smart speaker: ricevono frasi brevi, adatte alla lettura ad alta voce
CONF_SPEAKER_ENTITIES = "speaker_entities"  # media_player.* o notify.*
CONF_SPEAKER_SERVICES = "speaker_services"  # servizi notify legacy
CONF_TTS_ENTITY = "tts_entity"  # motore vocale per i media_player

# Testi personalizzati: evento -> segnaposto ammessi. Le chiavi di configurazione
# sono message_<evento> e speaker_message_<evento>; vuoto = testo predefinito.
MESSAGE_PLACEHOLDERS = {
    "shed": ("name", "power", "total", "threshold", "cause", "shed_loads"),
    "restored": ("name", "total", "threshold", "shed_loads"),
    "blocked": ("name", "attempts"),
}
MESSAGE_PREFIX = "message_"
SPEAKER_MESSAGE_PREFIX = "speaker_message_"

# Default values
DEFAULT_THRESHOLD = 3500  # Watt
DEFAULT_DEBOUNCE = 30  # secondi
DEFAULT_TEST_MODE = False
DEFAULT_RESTORE_MODE = RESTORE_MODE_SMART  # per nuove installazioni
DEFAULT_RESTORE_MODE_LEGACY = RESTORE_MODE_OFF  # entry create prima della 1.3.0
DEFAULT_RESTORE_DELAY = 10  # minuti
DEFAULT_MIN_OFF_TIME = 180  # secondi: protegge compressori/pompe
DEFAULT_RESTORE_MARGIN = 200  # Watt
DEFAULT_RESTORE_STABLE_TIME = 60  # secondi
DEFAULT_RESTORE_MAX_ATTEMPTS = 3
DEFAULT_NOTIFY_PERSISTENT = True
DEFAULT_NOTIFY_ON_RESTORE = True

# Event names (bus HA)
EVENT_LOAD_SHEDDING = "powermanager_load_shedding"  # legacy, mantenuto per compatibilità
EVENT_LOAD_SHED = "avoidblackout_load_shed"
EVENT_LOAD_RESTORED = "avoidblackout_load_restored"
EVENT_OVERLOAD_STARTED = "avoidblackout_overload_started"
EVENT_OVERLOAD_ENDED = "avoidblackout_overload_ended"
EVENT_RESTORE_BLOCKED = "avoidblackout_restore_blocked"

# Tipi evento "brevi" usati da event entity e device trigger
EVENT_TYPE_LOAD_SHED = "load_shed"
EVENT_TYPE_LOAD_RESTORED = "load_restored"
EVENT_TYPE_OVERLOAD_STARTED = "overload_started"
EVENT_TYPE_OVERLOAD_ENDED = "overload_ended"
EVENT_TYPE_RESTORE_BLOCKED = "restore_blocked"

EVENT_TYPE_TO_BUS = {
    EVENT_TYPE_LOAD_SHED: EVENT_LOAD_SHED,
    EVENT_TYPE_LOAD_RESTORED: EVENT_LOAD_RESTORED,
    EVENT_TYPE_OVERLOAD_STARTED: EVENT_OVERLOAD_STARTED,
    EVENT_TYPE_OVERLOAD_ENDED: EVENT_OVERLOAD_ENDED,
    EVENT_TYPE_RESTORE_BLOCKED: EVENT_RESTORE_BLOCKED,
}
EVENT_TYPES = list(EVENT_TYPE_TO_BUS)

# Dispatcher signal per entità che seguono lo stato del manager
SIGNAL_EVENT = "avoidblackout_event_{}"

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

# Registro dei sovraccarichi
LOG_STORAGE_KEY = "avoidblackout.{}.overload_log"
LOG_MAX_EPISODES = 300  # servono alle statistiche
LOG_MAX_CHARTS = 100  # solo i più recenti conservano il grafico
LOG_MAX_SAMPLES = 240  # punti del grafico per episodio
LOG_CAUSE_WINDOW = 180  # secondi prima del superamento in cui cercare la causa
LOG_ANALYSIS_TIME = 120  # secondi dopo il superamento in cui la causa può cambiare
LOG_BUFFER_TIME = 600  # secondi di storico tenuti in memoria
LOG_MERGE_WINDOW = 30  # secondi: un nuovo superamento entro questo tempo è lo stesso episodio
LOG_TAIL_TIME = 30  # secondi di grafico dopo il rientro
LOG_SAVE_INTERVAL = 5  # secondi tra i salvataggi durante un sovraccarico
LOG_MIN_RISE = 50  # Watt: aumenti inferiori sono ignorati

# Storico del consumo mostrato accanto alle soglie
HISTORY_HOURS = 24
# Secondi. Non oltre MIN_DEBOUNCE: la stima degli interventi conta mezzo intervallo
# per i superamenti parziali, che da soli non devono mai bastare a far intervenire.
HISTORY_BUCKET = 5

OUTCOME_OPEN = "open"
OUTCOME_RESOLVED = "resolved"
OUTCOME_STOPPED = "stopped"  # HA o integrazione fermati regolarmente
OUTCOME_INTERRUPTED = "interrupted"  # spegnimento improvviso: possibile blackout

ACTION_SHED = "shed"
ACTION_SHED_FAILED = "shed_failed"

# Service names
SERVICE_SIMULATE_OVERLOAD = "simulate_overload"
SERVICE_RESET_HISTORY = "reset_history"
SERVICE_RESTORE_LOADS = "restore_loads"

# Error messages keys
ERROR_INVALID_POWER_SENSORS = "invalid_power_sensors"
ERROR_NO_DEVICES_SELECTED = "no_devices_selected"
ERROR_THRESHOLD_INVALID = "threshold_invalid"
ERROR_DEBOUNCE_INVALID = "debounce_invalid"
ERROR_TTS_REQUIRED = "tts_required"
ERROR_INVALID_PLACEHOLDER = "invalid_placeholder"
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
THRESHOLD_STEP = 1  # Watt (qualsiasi valore intero)
DEBOUNCE_STEP = 1  # secondi

# Domini dei dispositivi gestibili
MANAGED_DOMAINS = ["switch", "light"]
# Domini osservabili (oltre ai sensori di potenza)
OBSERVED_DOMAINS = ["switch", "light", "climate", "water_heater", "fan", "humidifier"]
OFF_STATES = ("off", "unknown", "unavailable")

# Nome del device virtuale
DEVICE_NAME = "AvoidBlackout PowerManager"
