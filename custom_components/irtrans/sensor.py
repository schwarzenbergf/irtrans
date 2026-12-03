"""Sensor platform for irtrans."""

import logging
from pathlib import Path

import aiofiles
import voluptuous as vol

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant as HomeAssistantType, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv

from .api import IRTransAPI, IRTransCon

# from homeassistant.helpers.template import device_id, device_entities
# from homeassistant.helpers import device_registry as dr
from .const import DEBUG, DEFAULT_NAME, DOMAIN, ICON, ICONS_JSON, SENSOR, SERVICES_YAML
from .entity import IRTransEntity

# from .device_trigger import async_get_triggers, async_attach_trigger


_LOGGER: logging.Logger = logging.getLogger(__package__)

PARALLEL_UPDATES = 0

SEND_SERVICE_PREFIX = "send_irtrans_ir_command_"

# "remote" and a target are no longer needed: each action knows its remote
# from its name, and there is only one IRTrans connection. Both are still
# accepted, so existing automations keep working.
SEND_SCHEMA = vol.Schema(
    {
        vol.Optional("remote"): cv.string,
        vol.Required("ir_cmd"): cv.string,
        vol.Optional("led"): cv.string,
        vol.Optional("bus"): cv.string,
        vol.Optional("mask"): vol.Coerce(int),
        **cv.ENTITY_SERVICE_FIELDS,
    }
)


def _send_handler(hass: HomeAssistantType, entry_id: str, remote: str):
    """Return the action handler that sends IR commands for one remote."""

    async def _async_send(call: ServiceCall) -> None:
        coordinator = hass.data.get(DOMAIN, {}).get(entry_id)
        if coordinator is None:
            raise HomeAssistantError("IRTrans is not loaded")
        data = call.data
        result = await coordinator.api.send_ir_remote_cmd(
            data.get("remote", remote),
            data["ir_cmd"],
            data.get("led"),
            data.get("bus"),
            data.get("mask"),
        )
        if DEBUG:
            _LOGGER.debug("IRTRANS IR COMMAND: %s: %s", dict(data), result)
        # Show the result in the sensor's last_response attribute right away
        coordinator.async_update_listeners()

    return _async_send


async def async_setup_entry(HomeAssistant, entry, async_add_devices):
    """Do setup sensor platform."""

    coordinator = HomeAssistant.data[DOMAIN][entry.entry_id]

    async_add_devices([IRTransSensor(HomeAssistant, coordinator, entry)])

    if DEBUG:
        _LOGGER.debug(
            "IRTRANS Sensor platform setup: %s",
            " ".join(IRTransCon.mycfg["devices"]),
        )

    custom_components_path = HomeAssistant.config.path("custom_components")
    yaml_file_path = Path(custom_components_path) / DEFAULT_NAME / "services.yaml"
    icons_file_path = Path(custom_components_path) / DEFAULT_NAME / "icons.json"

    _LOGGER.debug("Creating services.yaml & icons.json")

    yaml_file = await aiofiles.open(
        yaml_file_path,
        "w",
        encoding="utf-8",
    )
    icons_file = await aiofiles.open(
        icons_file_path,
        "w",
        encoding="utf-8",
    )
    s_icons = '{\n\t"services": {\n'
    await icons_file.write(s_icons)

    # my_device_id = device_id(hass, NAME)
    # entities = device_entities(hass, my_device_id)

    if DEBUG:
        _LOGGER.debug("Number of Remotes: %i", len(IRTransCon.mycfg["devices"]))

    cnt = len(IRTransCon.mycfg["devices"]) - 1
    for remote in IRTransCon.mycfg["devices"]:
        if remote == "last_response":
            break
        cnt -= 1
        # create services.yaml for this service
        s_yaml = SERVICES_YAML.replace("&remote&", remote)
        # s_yaml = s_yaml.replace("&device_id", my_device_id)
        c_yaml = "            - "
        cmd_yaml = ""
        commands = IRTransCon.mycfg["devices"][remote]
        for cmd in commands:
            cmd_yaml = c_yaml + '"' + cmd + '"\n' + cmd_yaml
        s_yaml = s_yaml.replace("&commands&", cmd_yaml)
        # if DEBUG:
        #     _LOGGER.debug("services.yaml: %s", s_yaml)
        await yaml_file.write(s_yaml)
        # create icons.json file for this service
        s_icons = ICONS_JSON.replace("&remote&", remote)
        if cnt > 0:
            s_icons = s_icons + ",\n"
        await icons_file.write(s_icons)

        HomeAssistant.services.async_register(
            DOMAIN,
            SEND_SERVICE_PREFIX + remote,
            _send_handler(HomeAssistant, entry.entry_id, remote),
            schema=SEND_SCHEMA,
        )
    await yaml_file.close()
    s_icons = "\n\t}\n}"

    await icons_file.write(s_icons)
    await icons_file.close()

    if DEBUG:
        _LOGGER.debug("Finished writing services.yaml & icons.json")


class IRTransSensor(IRTransEntity, SensorEntity):
    """irtrans Sensor class."""

    def __init__(self, HomeAssistant, coordinator, entry) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, entry)

        # self.coordinator = coordinator
        # self.entry = entry
        self.api = IRTransAPI(HomeAssistant, entry, coordinator)

    async def async_update(self):
        """Retrieve latest state."""
        if DEBUG:
            _LOGGER.debug("Sensor: retrieve latest state %s:", IRTransCon.mycfg)
        self._state = IRTransCon.mycfg["irtrans"]
        return self._state

    @property
    def should_poll(self):
        """Should poll."""
        return True

    @property
    def state(self):
        """Return the state of the sensor."""
        return self._state

    @property
    def name(self):
        """Return the name of the sensor."""
        return f"{DEFAULT_NAME}_{SENSOR}"

    @property
    def native_value(self):
        """Return the native value of the sensor."""
        return self.coordinator.data.get("irtrans")

    @property
    def extra_state_attributes(self):
        """Return entity specific state attributes."""
        # Add last response to mycfg["devices"], it will be show up in the attributes of the sensor entity
        attr = self.coordinator.data.get("devices")
        attr.update({"last_response": IRTransCon.mycfg["ircmd"]})
        return attr
        # return self.coordinator.data.get("devices")

    @property
    def icon(self):
        """Return the icon of the sensor."""
        return ICON
