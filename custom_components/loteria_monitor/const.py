from __future__ import annotations

from datetime import timedelta

DOMAIN = "loteria_monitor"

CONF_NUMBERS = "numbers"
CONF_GAME = "game"
CONF_AMOUNT = "amount"

GAME_NAVIDAD = "navidad"
GAME_NINO = "nino"

DEFAULT_GAME = GAME_NAVIDAD
DEFAULT_SCAN_INTERVAL = timedelta(minutes=5)

# Price of a "décimo" (ticket) in euros
TICKET_PRICE_EUR = 20

# Event fired when a prize is detected (crosses from <=0/None to >0)
EVENT_PRIZE = f"{DOMAIN}_prize"

PRIZE_STATES = {
    "sin_premio": {"icon": "mdi:close-circle", "color": "#f44336"},
    "reintegro": {"icon": "mdi:cash-refund", "color": "#ff9800"},
    "premio_medio": {"icon": "mdi:star-half-full", "color": "#2196f3"},
    "premio_gordo": {"icon": "mdi:star", "color": "#ffeb3b"},
}
