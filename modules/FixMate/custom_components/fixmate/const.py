"""Navne, der bruges flere steder."""

DOMAIN = "fixmate"
PANEL_URL = "fixmate"
STATIC_URL = "/fixmate_static"
STORAGE_KEY = DOMAIN
STORAGE_VERSION = 1
FILES = "fixmate"  # mappen i /config med kvitteringer og manualer
SIGNAL = f"{DOMAIN}_changed"
EVENT_DONE = f"{DOMAIN}_task_done"
TAG = "fixmate-"  # starten på det, der står i et mærke
DONE = "FIXMATE_DONE:"
LATER = "FIXMATE_LATER:"
CHECKED = "FIXMATE_CHECKED_"  # bilen er synet
SWAPPED = "FIXMATE_SWAPPED_"  # de andre hjul er sat på. Hjulene, der skal på, står først
KEEP = "FIXMATE_KEEP:"  # abonnementet skal fortsætte
HOME = "FIXMATE_HOME:"  # det udlånte er kommet tilbage
