"""Direct prize categories for the Christmas draw."""
from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_NUMBERS, DOMAIN, GAME_NAVIDAD
from .draw import CATEGORIES, category_progress


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    if coordinator.game != GAME_NAVIDAD:
        return
    numbers = entry.options.get(CONF_NUMBERS, entry.data.get(CONF_NUMBERS, []))
    tickets = set()
    for item in numbers:
        value = str(item.get("numero", "") if isinstance(item, dict) else item).strip()
        if value.isascii() and value.isdigit() and len(value) <= 5:
            tickets.add(value.zfill(5))
    async_add_entities(
        CategorySensor(coordinator, entry.entry_id, key, tickets) for key in CATEGORIES
    )


class CategorySensor(CoordinatorEntity, BinarySensorEntity):
    """On when every winning number in the category has been published."""

    def __init__(self, coordinator, entry_id, key, tickets):
        super().__init__(coordinator)
        self.key = key
        self.tickets = tickets
        self._attr_unique_id = f"{entry_id}_navidad_{key}"
        label = CATEGORIES[key][0]
        self._attr_name = f"Navidad {label} {'completos' if key.endswith('s') else 'publicado'}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, GAME_NAVIDAD)})

    @property
    def extra_state_attributes(self):
        year, status, draw = self.coordinator.data
        return {
            "category": self.key,
            "draw_year": year,
            "draw_status": status,
            **category_progress(self.key, draw, self.tickets),
        }

    @property
    def is_on(self):
        progress = self.extra_state_attributes
        return progress["drawn"] == progress["total"]

    @property
    def icon(self):
        return "mdi:check-circle-outline" if self.is_on else "mdi:timer-sand"
