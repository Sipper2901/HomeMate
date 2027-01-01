"""Navne, der bruges flere steder."""

DOMAIN = "barmate"
PANEL_URL = "barmate"
STATIC_URL = "/barmate_static"
STORAGE_KEY = DOMAIN
PHOTO_KEY = f"{DOMAIN}.photos"
STORAGE_VERSION = 1
SIGNAL = f"{DOMAIN}_changed"
EVENT_DRINK_MADE = f"{DOMAIN}_drink_made"
EVENT_LOW = f"{DOMAIN}_running_low"
EVENT_WISH = f"{DOMAIN}_wish_added"
