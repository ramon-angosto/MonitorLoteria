from __future__ import annotations

import logging
from copy import deepcopy

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import config_validation as cv

from .const import (
    CONF_AMOUNT,
    CONF_GAME,
    CONF_NUMBERS,
    DEFAULT_GAME,
    DOMAIN,
    GAME_NAVIDAD,
    GAME_NINO,
    TICKET_PRICE_EUR
)

_LOGGER = logging.getLogger(__name__)


class LoteriaConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Config flow for Lotería Monitor."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize internal state for the flow."""
        super().__init__()
        self.game: str = DEFAULT_GAME
        self.numbers: list[dict] = []

    @staticmethod
    def async_get_options_flow(config_entry: config_entries.ConfigEntry) -> config_entries.OptionsFlow:
        """Return the options flow handler."""
        return LoteriaOptionsFlowHandler(config_entry)

    async def async_step_user(self, user_input: dict | None = None) -> FlowResult:
        """Step 1: select lottery type."""
        if user_input is not None:
            self.game = user_input.get(CONF_GAME, DEFAULT_GAME)
            return await self.async_step_add_number()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_GAME, default=DEFAULT_GAME): vol.In(
                        {
                            GAME_NAVIDAD: "🎄 Lotería de Navidad",
                            GAME_NINO: "👶 Lotería del Niño",
                        }
                    ),
                }
            ),
        )

    async def async_step_add_number(self, user_input: dict | None = None) -> FlowResult:
        """Repeatable step to add a lottery number."""
        errors: dict[str, str] = {}

        if user_input is not None:
            numero = str(user_input.get("numero", "")).strip()
            amount = float(user_input.get(CONF_AMOUNT, 1))

            if not numero:
                errors["numero"] = "numero_vacio"
            elif not numero.isascii() or not numero.isdigit():
                errors["numero"] = "numero_invalido"
            elif len(numero) != 5:
                errors["numero"] = "numero_length"
            else:
                self.numbers = [n for n in self.numbers if n["numero"] != numero]
                self.numbers.append({"numero": numero, CONF_AMOUNT: amount})

            if not errors:
                return await self.async_step_add_another()

        return self.async_show_form(
            step_id="add_number",
            data_schema=vol.Schema(
                {
                    vol.Required("numero"): cv.string,
                    vol.Required(CONF_AMOUNT, default=TICKET_PRICE_EUR): vol.All(vol.Coerce(float), vol.Range(min=0.01)),
                }
            ),
            errors=errors,
            description_placeholders={"números_añadidos": str(len(self.numbers))},
        )

    async def async_step_add_another(self, user_input: dict | None = None) -> FlowResult:
        """Ask if user wants to add another number."""
        if user_input is not None:
            if user_input.get("add_another"):
                return await self.async_step_add_number()

            if not self.numbers:
                return self.async_abort(reason="no_numbers")

            return self.async_create_entry(
                title=f"Lotería {self.game.capitalize()}",
                data={CONF_GAME: self.game, CONF_NUMBERS: self.numbers},
            )

        return self.async_show_form(
            step_id="add_another",
            data_schema=vol.Schema({vol.Required("add_another", default=True): cv.boolean}),
            description_placeholders={"count": str(len(self.numbers)), "game": self.game.capitalize()},
        )


class LoteriaOptionsFlowHandler(config_entries.OptionsFlowWithReload):
    """Options flow to add/remove monitored lottery numbers."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialize options flow state."""
        self._entry = config_entry
        base_numbers = config_entry.options.get(CONF_NUMBERS, config_entry.data.get(CONF_NUMBERS, []))
        self._numbers: list[dict] = deepcopy(base_numbers) if isinstance(base_numbers, list) else []
        self._removed: list[str] = []

    async def async_step_init(self, user_input: dict | None = None) -> FlowResult:
        """Main options step: optionally remove numbers and decide whether to add new ones."""
        current_labels = [f'{n.get("numero","?????")} ({n.get(CONF_AMOUNT,1)}€)' for n in self._numbers]
        remove_map = {str(n.get("numero")): lbl for n, lbl in zip(self._numbers, current_labels, strict=False)}

        if user_input is not None:
            to_remove = user_input.get("remove_numbers", [])
            add_more = bool(user_input.get("add_more", True))

            if to_remove:
                self._removed = list(to_remove)
                self._numbers = [n for n in self._numbers if str(n.get("numero")) not in self._removed]

            if add_more:
                return await self.async_step_add_number()

            return self._finish()

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Optional("remove_numbers"): cv.multi_select(remove_map),
                    vol.Required("add_more", default=True): cv.boolean,
                }
            ),
            description_placeholders={
                "count": str(len(self._numbers)),
                "game": str(self._entry.data.get(CONF_GAME, DEFAULT_GAME)).capitalize(),
            },
        )

    async def async_step_add_number(self, user_input: dict | None = None) -> FlowResult:
        """Step to add a number in options flow (repeatable)."""
        errors: dict[str, str] = {}

        if user_input is not None:
            numero = str(user_input.get("numero", "")).strip()
            amount = float(user_input.get(CONF_AMOUNT, TICKET_PRICE_EUR))

            if not numero:
                errors["numero"] = "numero_vacio"
            elif not numero.isascii() or not numero.isdigit():
                errors["numero"] = "numero_invalido"
            elif len(numero) != 5:
                errors["numero"] = "numero_length"
            else:
                # Avoid duplicates: update amount if number already exists
                found = False
                for n in self._numbers:
                    if str(n.get("numero")) == numero:
                        n[CONF_AMOUNT] = amount
                        found = True
                        break
                if not found:
                    self._numbers.append({"numero": numero, CONF_AMOUNT: amount})

            if not errors:
                return await self.async_step_add_another()

        return self.async_show_form(
            step_id="add_number",
            data_schema=vol.Schema(
                {
                    vol.Required("numero"): cv.string,
                    vol.Required(CONF_AMOUNT, default=TICKET_PRICE_EUR): vol.All(vol.Coerce(float), vol.Range(min=0.01)),
                }
            ),
            errors=errors,
            description_placeholders={"números_añadidos": str(len(self._numbers))},
        )

    async def async_step_add_another(self, user_input: dict | None = None) -> FlowResult:
        """Ask if user wants to add another number."""
        if user_input is not None:
            if user_input.get("add_another"):
                return await self.async_step_add_number()
            return self._finish()

        return self.async_show_form(
            step_id="add_another",
            data_schema=vol.Schema({vol.Required("add_another", default=True): cv.boolean}),
            description_placeholders={
                "count": str(len(self._numbers)),
                "game": str(self._entry.data.get(CONF_GAME, DEFAULT_GAME)).capitalize(),
            },
        )

    def _finish(self) -> FlowResult:
        """Persist options."""
        return self.async_create_entry(
            title="",
            data={CONF_NUMBERS: self._numbers},
        )
