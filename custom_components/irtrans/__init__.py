"""Custom integration to integrate irtrans with Home Assistant.

For more details about this integration, please refer to
https://github.com/custom-components/irtrans
"""

import asyncio
from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import Event, callback
from homeassistant.core_config import Config, HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
import homeassistant.helpers.entity_registry as er
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import IRTransAPI, IRTransCon
from .const import (
    DEBUG,
    DOMAIN,
    PLATFORMS,
    RECONNECT_DELAYS,
    STABLE_CONNECTION,
    STARTUP_MESSAGE,
    TIMEOUT,
)
from .device_trigger import async_get_triggers

# from asyncio import timeout
# from homeassistant.helpers import entity_registry
# from homeassistant.helpers.trigger import TriggerInfo, TriggerData
# from homeassistant.helpers.template import device_entities, device_id

SCAN_INTERVAL = timedelta(seconds=300)

_LOGGER: logging.Logger = logging.getLogger(__package__)


async def async_setup(hass: HomeAssistant, config: Config):  # pylint: disable=unused-argument
    """Set up this integration using YAML is not supported."""
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up this integration using UI."""

    if hass.data.get(DOMAIN) is None:
        hass.data.setdefault(DOMAIN, {})
        _LOGGER.info(STARTUP_MESSAGE)

    if DEBUG:
        _LOGGER.debug(
            "->async_setup_entry:Config Entry data (async_setup_entry) %s :", entry.data
        )

    coordinator = IRTransDataUpdateCoordinator(hass, entry)
    # await coordinator.async_config_entry_first_refresh()
    await coordinator.async_refresh()

    if not coordinator.last_update_success:
        raise ConfigEntryNotReady

    hass.data[DOMAIN][entry.entry_id] = coordinator

    async def _async_stop(event: Event) -> None:
        """Close the connection when Home Assistant stops."""
        await coordinator.async_shutdown()

    entry.async_on_unload(
        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, _async_stop)
    )
    # if entry.data.get("host"):
    #     MyVars.host = entry.data["host"]
    # if entry.data.get("port"):
    #     MyVars.port = entry.data["port"]

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    entry.async_on_unload(entry.add_update_listener(async_reload_entry))

    # config_entry = hass.config_entries.async_entries(DOMAIN)[0]

    # my_device_id = device_id(hass, NAME)
    #  entities = device_entities(hass, my_device_id)

    # _LOGGER.debug(
    #     "entry --> %s ",
    #     entry,
    # )

    entity_registry = er.async_get(hass)
    my_device_id = None
    for entity in entity_registry.entities.values():
        # _LOGGER.debug(
        #     "entity --> %s ",
        #     entity,
        # )
        if (
            entity.unique_id == entry.entry_id
        ):  # Replace with appropriate matching logic
            my_device_id = entity.device_id
            break

    if not my_device_id:
        _LOGGER.error("Device ID could not be determined for the integration")
        return False

    entities = [
        entity.entity_id
        for entity in entity_registry.entities.values()
        if entity.device_id == my_device_id
    ]
    triggers = await async_get_triggers(hass, my_device_id)

    if DEBUG:
        _LOGGER.debug(
            "async_setup_entry--> %s / %s / %s",
            my_device_id,
            triggers,
            entities,
        )
    # Tr_Info: TriggerInfo = (DOMAIN, "irtrans_event", True, None, None)

    # await async_attach_trigger(
    #     hass,
    #     {CONF_ENTITY_ID: "sensor.irtrans_sensor", CONF_TYPE: "remote_pressed"},
    #     "call-service",
    #     Tr_Info,
    # )

    return True


class IRTransDataUpdateCoordinator(DataUpdateCoordinator):
    """Class to manage fetching data from the API."""

    def __init__(self, hass: HomeAssistant, entry) -> None:
        """Initialize."""
        if DEBUG:
            _LOGGER.debug("IRTransDataUpdateCoordinator")
        self.platforms = []
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=SCAN_INTERVAL,
            always_update=True,
        )
        self.api = IRTransAPI(hass, entry, self)
        self.api_conn = IRTransCon
        self.entry = entry
        self._device = None
        self._reconnect_task: asyncio.Task | None = None
        self._reconnect_attempts = 0
        self._connected_at: float | None = None
        self._connecting = False
        self._closing = False

        if DEBUG:
            _LOGGER.debug(
                "hass cfg entry(IRTransDataUpdateCoordinator): %s:%s",
                self.api.data["host"],
                self.api.data["port"],
            )

    @callback
    def handle_connection_lost(self) -> None:
        """Reconnect after the connection was lost unexpectedly."""
        if self._closing or self.hass.is_stopping:
            return
        if self._connecting:
            # _connect() fails and whoever called it retries
            return
        if self._reconnect_task is not None and not self._reconnect_task.done():
            return
        _LOGGER.warning("Connection to IRTrans lost, reconnecting")
        if (
            self._connected_at is not None
            and self.hass.loop.time() - self._connected_at >= STABLE_CONNECTION
        ):
            self._reconnect_attempts = 0
        self._reconnect_task = self.entry.async_create_background_task(
            self.hass, self._reconnect(), "irtrans reconnect"
        )

    async def _reconnect(self) -> None:
        """Try to reconnect, with increasing delays, until it works."""
        while self.api_conn.trans_port is None:
            delay = RECONNECT_DELAYS[
                min(self._reconnect_attempts, len(RECONNECT_DELAYS) - 1)
            ]
            self._reconnect_attempts += 1
            await asyncio.sleep(delay)
            if self._closing or self.hass.is_stopping:
                return
            # The regular refresh may have reconnected in the meantime
            if self.api_conn.trans_port is None:
                await self.async_refresh()
        _LOGGER.info("Reconnected to IRTrans")

    async def async_shutdown(self) -> None:
        """Stop reconnecting and refreshing, then close the connection."""
        self._closing = True
        if self._reconnect_task is not None:
            self._reconnect_task.cancel()
            await asyncio.gather(self._reconnect_task, return_exceptions=True)
            self._reconnect_task = None
        await super().async_shutdown()
        self.api_conn.drop_connection()

    async def _connect(self) -> None:
        """Connect and read the remotes, drop the connection if this fails."""
        connected = False
        self._connecting = True
        try:
            await self.api.init_and_listen(self.api.data["host"], self.api.data["port"])
            await asyncio.sleep(1)
            resp = await self.api.api_irtrans()
            if DEBUG:
                _LOGGER.debug("async_update_data after irtrans: %s", resp)
            if not resp or self.api_conn.trans_port is None:
                raise UpdateFailed("Could not read remotes/commands from IRTrans")
            connected = True
            self._connected_at = self.hass.loop.time()
        finally:
            self._connecting = False
            if not connected:
                # Also when cancelled or timed out, so the next attempt starts fresh
                self.api_conn.drop_connection()

    async def _async_update_data(self):
        """Update data via library."""
        if DEBUG:
            _LOGGER.debug("--- _async_update_data called --- ")
        try:
            async with asyncio.timeout(TIMEOUT):
                # Start listening to IR Remote commands
                if self.api_conn.trans_port is None:
                    if DEBUG:
                        _LOGGER.debug(
                            "Listener is not running, starting now (DataUpdateCoordinator) ... "
                        )
                    await self._connect()

                # Listener is already running, just get Version to see if still connected
                # (irserver daemon has no version command, see api.keepalive)
                if self.api_conn.trans_port is not None:
                    await self.api.keepalive()
                    if DEBUG:
                        _LOGGER.debug("Keepalive sent (_async_update_data)")
                return self.api_conn.mycfg

            # Note: asyncio.TimeoutError and aiohttp.ClientError are already
            # handled by the data update coordinator.
        except UpdateFailed:
            raise
        except OSError as exception:
            # Device not reachable (includes timeouts). Home Assistant logs this
            # once, not again for every reconnect attempt.
            raise UpdateFailed(f"Cannot connect to IRTrans: {exception}") from exception
        except Exception as exception:
            _LOGGER.error(
                "Something really wrong happened (_async_update_data)! - %s", exception
            )
            raise UpdateFailed from exception


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""

    if DEBUG:
        _LOGGER.debug("--- async_unload_entry called ---")
    # Closes the connection and makes sure no new one is opened
    await hass.data[DOMAIN][entry.entry_id].async_shutdown()

    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    hass.data[DOMAIN].pop(entry.entry_id)

    # Remove the "send IR command" actions, they are added again on setup
    for service in list(hass.services.async_services_for_domain(DOMAIN)):
        if service.startswith("send_irtrans_ir_command_"):
            hass.services.async_remove(DOMAIN, service)

    if DEBUG:
        _LOGGER.debug("async_unload_entry->unloaded: %s ", unloaded)
        _LOGGER.debug("async_unload_entry->hass.data: %s ", hass.data[DOMAIN])
    if DEBUG:
        _LOGGER.debug("async_unload_entry->hass.data: %s ", hass.data[DOMAIN])

    return unloaded


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload config entry."""
    if DEBUG:
        _LOGGER.debug("--- async_reload_entry called ---")
    await async_setup_entry(hass, entry)


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    return {
        "entry_data": entry.data,
        "data": entry.runtime_data.data,
    }
