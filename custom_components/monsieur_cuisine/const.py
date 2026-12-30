"""Konstanten der Monsieur-Cuisine-Integration."""
from datetime import timedelta

DOMAIN = "monsieur_cuisine"

# Anmeldung (Tecpal-Sitzung aus dem Lidl-Login)
CONF_JWT = "jwt"
CONF_USER_ID = "user_id"
CONF_COMPANION_APP_ID = "companion_app_id"
CONF_LIDL_REFRESH_TOKEN = "lidl_refresh_token"
CONF_REFRESH_TOKEN = "refresh_token"  # alt (v1), nur zur Abwärtskompatibilität

UPDATE_INTERVAL = timedelta(minutes=15)

# Konto-Daten (Einkaufsliste, Wochenplaner) – ändern sich selten, daher
# ruhiger Abruf.
DATA_ACCOUNT = "account"
ACCOUNT_UPDATE_INTERVAL = timedelta(minutes=30)
# Wochenplaner-Vorschaufenster (Tage ab heute) für den Zustand des Kalenders.
# Die API erlaubt höchstens ~1 Monat Spanne, deshalb unter 31 bleiben.
PLANNER_WINDOW_DAYS = 30

# Live-Status über gRPC (Push, kein Abruf-Intervall)
DATA_LIVE = "live"
# Nur dieses Modell liefert einen Rahmen, den wir deuten können.
LIVE_MODEL = "MC3.0"
# Wiederverbinden mit wachsender Wartezeit (Sekunden)
LIVE_RETRY_START = 5
LIVE_RETRY_MAX = 300
# Nach so langer Stille gilt der Live-Status als veraltet (das Gerät schaltet
# sich selbst ab, dann kommt einfach nichts mehr).
LIVE_STALE_AFTER = timedelta(minutes=10)
# Kommt so lange keine Meldung, bauen wir den Strom mit frischem Token neu auf.
# Sicherheitsnetz zusätzlich zum Keepalive: fängt den Fall ab, dass die
# Verbindung zwar lebt, der Dienst aber nach langer Geräte-Pause nichts mehr
# schickt. Großzügig gewählt, damit ein ruhender Strom nicht ständig neu
# aufgebaut wird.
LIVE_WATCHDOG = timedelta(minutes=15)

SERVICE_SEND_RECIPE = "send_recipe"
SERVICE_LIST_RECIPES = "list_recipes"
SERVICE_GET_RECIPE = "get_recipe"
SERVICE_UPDATE_RECIPE = "update_recipe"
SERVICE_SUGGEST_CHANGE = "suggest_recipe_change"
SERVICE_DELETE_RECIPE = "delete_recipe"
SERVICE_SHOPPING = "add_to_shopping_list"
ATTR_INSTRUCTION = "instruction"
ATTR_ADD_SETTINGS = "add_settings"
ATTR_URL = "url"
ATTR_RECIPE = "recipe"
ATTR_TEXT = "text"
# Alles in einem: Link, Rezepttext oder freier Wunsch ("etwas mit Kürbis für 2")
ATTR_REQUEST = "request"
ATTR_SHOPPING = "add_to_shopping_list"
MAX_TEXT_INPUT = 20000
# Fehler als Antwort {"error": …} statt als Ausnahme (für Skripte)
ATTR_RETURN_ERRORS = "return_errors"
ATTR_RECIPE_ID = "recipe_id"
ATTR_DRY_RUN = "dry_run"
# KI-Aufgaben (ai_task.*), die der Reihe nach versucht werden, wenn eine Seite
# kein lesbares Rezept enthält. Ohne Angabe wird keine KI benutzt.
ATTR_AI_TASK = "ai_task"
AI_TIMEOUT = 900  # langsame Modelle brauchen für ein langes Rezept mehrere Minuten
# Dieselbe Auswahl dauerhaft in den Optionen des Eintrags
CONF_AI_TASK = "ai_task"
# Jedes neue Rezept in zwei Versionen: für die Maschine und klassisch von Hand
CONF_TWO_VERSIONS = "two_versions"
# Video zum Rezept aufheben, damit man es später noch ansehen kann
CONF_KEEP_VIDEO = "keep_video"
CONF_MEALS = "meal_calendar"  # für Mahlzeiten ohne Rezept
SERVICE_GET_PLAN = "get_meal_plan"
SERVICE_PLAN_MEAL = "plan_meal"
SERVICE_UNPLAN_MEAL = "unplan_meal"

# Küchengeräte: je Gerät ein Untereintrag mit den Entitäten, die es bedienen
SUBENTRY_APPLIANCE = "appliance"
CONF_KIND = "kind"
CONF_NAME = "name"
CONF_TEMPERATURE = "temperature_entity"
CONF_TIME = "time_entity"
CONF_START = "start_entity"
CONF_WORDS = "words"
CONF_PLUG = "plug_entity"          # zum Neustarten, wenn das Gerät nicht erreichbar ist
CONF_METER = "power_entity"        # verhindert den Neustart, während es arbeitet
CONF_MACHINE_PLUG = "machine_plug"
CONF_MACHINE_METER = "machine_power"
SERVICE_WAKE = "wake_machine"
CONF_MODE = "mode_entity"          # Wasserkocher: eigener Modus zum Aufkochen
CONF_PANTRY = "pantry_list"        # Vorrat (todo.*), Fälligkeit = Ablaufdatum
SERVICE_SUGGEST_RECIPES = "suggest_recipes"
SERVICE_ADD_TO_PANTRY = "add_to_pantry"
SERVICE_READ_PHOTO = "read_pantry_photo"
SERVICE_GET_SHELF = "get_shelf_life"
SERVICE_SET_SHELF = "set_shelf_life"
CONF_FRIDGE_CAMERA = "fridge_camera"  # Bild aus dem Kühlschrank (camera.* oder image.*)
ATTR_PHOTOS = "photos"
DATA_PHOTOS = "photos"
PHOTO_PATH = f"/api/{DOMAIN}/photo"
MAX_PHOTO_BYTES = 15_000_000
MAX_PHOTOS = 6
DATA_STOCK = "stock"
ATTR_CATALOG = "catalog"
DATA_CATALOG = "catalog_cache"
APPLIANCE_NAMES = {"air_fryer": ("Heißluftfritteuse", "Air fryer"), "kettle": ("Wasserkocher", "Kettle"),
                   "oven": ("Backofen", "Oven"), "other": ("Küchengerät", "Appliance")}
SERVICE_APPLIANCE = "set_appliance"
MAX_VIDEO_BYTES = 200_000_000
ATTR_SELECTED = "selected"
SERVICE_CREATE_VERSIONS = "create_versions"
SERVICE_REFRESH_PICTURES = "refresh_pictures"
DATA_EXTRAS = "extras"
PICTURE_PATH = f"/api/{DOMAIN}/picture"
# Adresse des optionalen Video-Dienstes (video-helper/), der Bildunterschrift
# und gesprochenen Text eines Kurzvideos liefert
CONF_VIDEO_HELPER = "video_helper"
# Spracherkennung (stt.*) für Videos, in denen das Rezept nur gesprochen wird
CONF_STT = "stt_entity"
# KI mit Bilderkennung für Videos, in denen das Rezept nur eingeblendet wird
CONF_VISION = "vision_ai"
# Einkaufsliste (todo.*), auf die Zutaten auf Wunsch kommen
CONF_SHOPPING = "shopping_list"
DATA_FRAMES = "frames"
VIDEO_HOSTS = ("instagram.com", "tiktok.com", "youtube.com", "youtu.be")
VIDEO_TIMEOUT = 300
# Ersatzbild: Ohne Bild zeigt das Gerät ein Rezept nicht an
DEFAULT_IMAGE_FILE = "default-recipe.jpg"

# Dashboard-Karte, wird mit der Integration ausgeliefert
CARD_FILE = "monsieur-cuisine-recipes-card.js"
CARD_URL = f"/{DOMAIN}/{CARD_FILE}"
DATA_CARD_REGISTERED = "card_registered"

EVENT_RECIPE_SENT = f"{DOMAIN}_recipe_sent"
EVENT_RECIPE_FAILED = f"{DOMAIN}_recipe_failed"
# Rezepte in Arbeit
DATA_JOBS = "jobs"
ATTR_BACKGROUND = "background"  # sofort antworten, Fortschritt steht im Sensor
ATTR_JOB_ID = "job_id"
SERVICE_RETRY = "retry_job"
SERVICE_REMOVE_JOB = "remove_job"

# Login über den Browser-Helfer:
# Die Empfangs-Adresse, an die der Helfer den `code` schickt.
CALLBACK_PATH = f"/api/{DOMAIN}/callback"
# Ablage für laufende Login-Vorgänge (flow_id -> Sicherheits-Token)
DATA_FLOW_TOKENS = "flow_tokens"
# Flow-IDs, bei denen der Abschluss-Schritt schon betreten wurde. Nötig, weil
# Dialog und Empfangs-Adresse ihn beide aufrufen könnten: wer zuerst drin ist,
# beansprucht ihn, der andere hält sich still raus.
DATA_FLOW_FINISHING = "flow_finishing"
# Merker, dass die Empfangs-Adresse (HTTP-View) registriert ist
DATA_VIEW_REGISTERED = "view_registered"

# Cookidoo (Thermomix-Rezepte): Sitzungs-Cookie, das der Browser-Helfer
# (oder manuell) hinterlegt, weil Cookidoo keinen einfachen Passwort-Login
# bietet, sondern einen vollen OAuth2/OIDC-Flow über einen externen Anbieter.
CONF_COOKIDOO_COOKIE = "cookidoo_cookie"
CONF_COOKIDOO_COOKIE_UPDATED = "cookidoo_cookie_updated"
CONF_COOKIDOO_TOKEN = "cookidoo_token"
# Empfangs-Adresse für den Cookidoo-Cookie (Browser-Helfer -> HA).
# Pfad enthält Entry-ID und ein zufälliges Token, damit nicht irgendwer im
# Netz beliebige Cookies unterschieben kann (siehe cookidoo_http.py).
COOKIDOO_COOKIE_PATH = f"/api/{DOMAIN}/cookidoo_cookie"
DATA_COOKIDOO_VIEW_REGISTERED = "cookidoo_view_registered"
# Cookidoo-Hosts, auf denen der hinterlegte Cookie mitgeschickt wird.
COOKIDOO_HOSTS = ("cookidoo.de", "cookidoo.com", "cookidoo.international")
