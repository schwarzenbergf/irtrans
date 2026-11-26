"""Adds config flow for IRTrans."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

# import async_timeout
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers.selector import (  # pylint: disable=ungrouped-imports
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

# from homeassistant.components.sensor import (
#      PLATFORM_SCHEMA,
# )
from .const import (
    CONF_HOST,
    CONF_PORT,
    DEBUG,
    DOMAIN,
    GETREMOTES0,
    GETVER,
    NAME,
    TIMEOUT,
)

_LOGGER: logging.Logger = logging.getLogger(__package__)

# PLATFORM_SCHEMA = vol.All(
#     PLATFORM_SCHEMA.extend(
#         {
#             vol.Required("host", default=CONF_HOST): TextSelector(
#                 TextSelectorConfig(
#                     type=TextSelectorType.TEXT,
#                 ),
#             ),
#             vol.Required("port", default=CONF_PORT): TextSelector(
#                 TextSelectorConfig(type=TextSelectorType.NUMBER)
#             )
#         }
#     )
#     # extra_validation_checks,
# )


class IRTransFlowHandler(config_entries.ConfigFlow, domain=DOMAIN):
    """Config flow for IRTrans."""

    CONNECTION_CLASS = config_entries.CONN_CLASS_LOCAL_POLL

    def __init__(self) -> None:
        """Initialize."""
        self._errors = {}
        self.entry = None

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        """Handle a flow initialized by the user."""
        self._errors = {}
        if DEBUG:
            _LOGGER.debug("Config Flow User Input: %s", user_input)
        # Uncomment the next 2 lines if only a single instance of the integration is allowed:
        # if self._async_current_entries():
        #     return self.async_abort(reason="single_instance_allowed")

        if user_input is not None:
            # valid = await self._test_host(user_input["host"], user_input["port"])
            valid = await self.check_irtrans(user_input["host"], user_input["port"])
            if valid:
                return self.async_create_entry(title=NAME, data=user_input)

            self._errors["host"] = "Connect Error"
            return await self._show_config_form()

        user_input = {}
        # Provide defaults for form
        user_input[CONF_HOST] = "nnn.nnn.nnn.nnn"
        user_input[CONF_PORT] = "21000"

        return await self._show_config_form()

    async def _show_config_form(self):
        """Show the configuration form to edit host/port data."""
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required("host", default=CONF_HOST): TextSelector(
                        TextSelectorConfig(
                            type=TextSelectorType.TEXT,
                        ),
                    ),
                    vol.Required("port", default=CONF_PORT): TextSelector(
                        TextSelectorConfig(type=TextSelectorType.NUMBER)
                    ),
                }
            ),
            errors=self._errors,
        )

    @staticmethod
    async def _ask(reader, writer, msg: str) -> list[str]:
        """Send one ASCII command and return its reply line split on blanks."""
        writer.write(msg.encode())
        await writer.drain()
        if DEBUG:
            _LOGGER.debug("IRTRansFlowHandler->%s has been sent", msg.strip())
        line = await reader.readline()
        return line.decode(errors="replace").split()

    async def check_irtrans(self, host, port):
        """Check availability of IRTrans device."""
        try:
            async with asyncio.timeout(TIMEOUT):
                if DEBUG:
                    _LOGGER.debug("User Input: %s : %s", host, port)

                reader, writer = await asyncio.open_connection(host, port)
                msg = "ASCI"
                writer.write(msg.encode())
                await asyncio.sleep(1)
                if DEBUG:
                    _LOGGER.debug("IRTRansFlowHandler->ASCI has been sent")
                try:
                    data = await self._ask(reader, writer, GETVER)
                    if DEBUG:
                        _LOGGER.debug("IRTrans Version: %s :", data)
                    if len(data) > 1 and data[1] == "VERSION":
                        return True
                    if len(data) > 1 and "RESULT" in data[1]:
                        # irserver daemon: it has no "ver" command, so check
                        # that it answers a remote list request instead
                        data = await self._ask(reader, writer, GETREMOTES0)
                        if DEBUG:
                            _LOGGER.debug("irserver remote list: %s :", data)
                        return len(data) > 1 and data[1] == "REMOTELIST"
                    return False
                finally:
                    writer.close()
                    await writer.wait_closed()
        except TimeoutError as tout:
            _LOGGER.error(
                "Timeout while waiting for IRTrans connection - %s : %s (%s)",
                host,
                port,
                tout,
            )
            return False
        except Exception as exception:  # pylint: disable=broad-except  # noqa: BLE001
            _LOGGER.error("Cannot connect to - %s : %s", host + ":" + port, exception)
            return False
