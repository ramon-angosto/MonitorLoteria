"""Lottery sensors with one shared download per draw."""
from __future__ import annotations

import logging
from decimal import Decimal
from typing import Any


from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    CONF_AMOUNT, CONF_GAME, CONF_NUMBERS, DOMAIN,
    EVENT_PRIZE, GAME_NAVIDAD, PRIZE_STATES, TICKET_PRICE_EUR,
)
from .coordinator import DrawCoordinator
from .draw import participation

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensors from config entry (options override data)."""
    data = entry.data
    game = data.get(CONF_GAME, GAME_NAVIDAD)

    coordinator = hass.data[DOMAIN][entry.entry_id]
    numbers_data = entry.options.get(CONF_NUMBERS, data.get(CONF_NUMBERS, []))
    entities: list[LotterySensor] = []

    if isinstance(numbers_data, list):
        for item in numbers_data:
            if isinstance(item, dict):
                numero = str(item.get("numero", "")).strip()
                amount = float(item.get(CONF_AMOUNT, 1))
            else:
                numero = str(item).strip()
                amount = 1.0

            if not numero:
                continue

            entities.append(
                LotterySensor(
                    game=game,
                    number=numero,
                    amount=amount,
                    coordinator=coordinator,
                )
            )

    if entities:
        async_add_entities(entities)
        _LOGGER.info("Created %d lottery sensors (%s).", len(entities), game)
    else:
        _LOGGER.warning("No lottery numbers configured for game=%s.", game)


class LotterySensor(CoordinatorEntity[DrawCoordinator], SensorEntity, RestoreEntity):
    """One participation in a shared draw."""

    _attr_native_unit_of_measurement = "€"

    def __init__(
        self,
        game: str,
        number: str,
        amount: float,
        coordinator: DrawCoordinator,
    ) -> None:
        super().__init__(coordinator)
        self._game = game
        self._amount = float(amount)

        self._number_5 = number.zfill(5)

        self._attr_name = f"Lotería {game.capitalize()} {self._number_5}"
        # Stable unique_id: independent from entry_id, so options edits don't break it
        self._attr_unique_id = f"{DOMAIN}_{game}_{self._number_5}"

        self._attr_native_value: int | float | None = None
        self._source_url = f"https://www.rtve.es/loterias/loteria-{game}/buscador/"
        self._had_prize = False
        self._last_year = None
        self._state_label = "pendiente"
        self._prize_per_decimo = None
        self._prize_per_euro = None

    @property
    def device_info(self) -> DeviceInfo:
        name = "Lotería de Navidad" if self._game == GAME_NAVIDAD else "Lotería del Niño"
        return DeviceInfo(
            identifiers={(DOMAIN, self._game)},
            name=name,
            manufacturer="Europa Press / RTVE",
            model=name,
            configuration_url=self._source_url,
        )

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "number": self._number_5,
            "game": self._game,
            "amount_played": self._amount,
            "state_label": self._state_label,
            "prize_per_decimo": self._prize_per_decimo,
            "prize_per_euro": self._prize_per_euro,
            "source_url": self._source_url,
            "last_error": None,
            "draw_year": self._last_year,
            "draw_status": self.coordinator.data[1],
        }

    def _classify_state(self, prize_per_decimo: int) -> str:
        """Classify prize state based on prize per décimo."""
        if prize_per_decimo <= 0:
            return "sin_premio"
        if prize_per_decimo == TICKET_PRICE_EUR:
            return "reintegro"
        if prize_per_decimo < 20000:
            return "premio_medio"
        return "premio_gordo"

    def _maybe_fire_prize_event(
        self,
        prize_total: Decimal,
        prize_per_decimo: int,
        prize_per_euro: float,
    ) -> None:
        """
        Fire an event when the prize crosses from <=0/None to >0.
        This lets users build notifications without hardcoding entity_ids.
        """
        crossed = not self._had_prize and prize_total > 0
        self._had_prize = prize_total > 0
        if not crossed:
            return

        self.hass.bus.async_fire(
            EVENT_PRIZE,
            {
                "game": self._game,
                "number": self._number_5,
                "amount_played": self._amount,
                "prize_total": float(prize_total),
                "prize_per_decimo": prize_per_decimo,
                "prize_per_euro": prize_per_euro,
                "entity_id": self.entity_id,
                "source_url": self._source_url,
            },
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        previous = await self.async_get_last_state()
        if previous and previous.attributes.get("draw_year") == self.coordinator.data[0]:
            self._last_year = self.coordinator.data[0]
            self._had_prize = bool(previous.attributes.get("prize_per_decimo"))
        self._apply_result()

    @callback
    def _handle_coordinator_update(self) -> None:
        if self.coordinator.last_update_success:
            self._apply_result()
        super()._handle_coordinator_update()

    def _apply_result(self) -> None:
        year, status, draw = self.coordinator.data
        if year != self._last_year:
            self._last_year = year
            self._had_prize = False
        if draw is None:
            self._attr_native_value = self._prize_per_decimo = self._prize_per_euro = None
            self._state_label = status
            self._attr_icon = "mdi:clover"
            return
        prize = draw.prize(int(self._number_5))
        self._prize_per_decimo = prize
        self._prize_per_euro = prize / TICKET_PRICE_EUR
        total = participation(self._amount, prize)
        self._attr_native_value = float(total)
        self._state_label = self._classify_state(prize) if prize or draw.complete else status
        self._attr_icon = PRIZE_STATES.get(self._state_label, {}).get("icon", "mdi:clover")
        self._maybe_fire_prize_event(total, prize, self._prize_per_euro)
