"""Device triggers for IRTrans: one trigger per learned remote button."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components.device_automation import DEVICE_TRIGGER_BASE_SCHEMA
from homeassistant.components.homeassistant.triggers import event as event_trigger
from homeassistant.const import (
    CONF_DEVICE_ID,
    CONF_DOMAIN,
    CONF_EVENT,
    CONF_PLATFORM,
    CONF_TYPE,
)
from homeassistant.core import CALLBACK_TYPE, HomeAssistant
from homeassistant.helpers import config_validation as cv, device_registry as dr
from homeassistant.helpers.trigger import TriggerActionType, TriggerInfo
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN

TRIGGER_TYPE = "remote_pressed"
EVENT_TYPE = "irtrans_event"
CONF_SUBTYPE = "subtype"
CONF_REMOTE = "remote"
CONF_BUTTON = "button"

# The buttons aren't checked against the device here, so automations still
# load when the device is offline or a button has been removed from it.
TRIGGER_SCHEMA = DEVICE_TRIGGER_BASE_SCHEMA.extend(
    {
        vol.Required(CONF_TYPE): TRIGGER_TYPE,
        vol.Required(CONF_SUBTYPE): cv.string,
        vol.Required(CONF_REMOTE): cv.string,
        vol.Required(CONF_BUTTON): cv.string,
    }
)


def _learned_buttons(hass: HomeAssistant, device_id: str) -> dict[str, list[str]]:
    """Return {remote: [buttons]} as read from the IRTrans device."""
    device = dr.async_get(hass).async_get(device_id)
    if device is None:
        return {}
    # Newer Home Assistant versions (2026.12+) have one config entry per device
    # and deprecate config_entries. Older versions only have config_entries.
    if hasattr(device, "config_entry_id"):
        entry_ids = [device.config_entry_id]
    else:
        entry_ids = device.config_entries
    for entry_id in entry_ids:
        coordinator = hass.data.get(DOMAIN, {}).get(entry_id)
        if coordinator is None or not coordinator.data:
            continue
        devices = coordinator.data.get("devices") or {}
        # The sensor also stores "last_response" in this dict, so keep lists only
        return {
            remote: buttons
            for remote, buttons in devices.items()
            if isinstance(buttons, list)
        }
    return {}


async def async_get_triggers(
    hass: HomeAssistant, device_id: str
) -> list[dict[str, Any]]:
    """List one trigger for every learned button of every remote."""
    return [
        {
            CONF_PLATFORM: "device",
            CONF_DEVICE_ID: device_id,
            CONF_DOMAIN: DOMAIN,
            CONF_TYPE: TRIGGER_TYPE,
            # Shown in the automation editor as: "<remote>: <button>" pressed
            CONF_SUBTYPE: f"{remote}: {button}",
            CONF_REMOTE: remote,
            CONF_BUTTON: button,
        }
        for remote, buttons in _learned_buttons(hass, device_id).items()
        for button in buttons
    ]


async def async_attach_trigger(
    hass: HomeAssistant,
    config: ConfigType,
    action: TriggerActionType,
    trigger_info: TriggerInfo,
) -> CALLBACK_TYPE:
    """Run the automation when irtrans_event reports this remote and button."""
    return await event_trigger.async_attach_trigger(
        hass,
        event_trigger.TRIGGER_SCHEMA(
            {
                event_trigger.CONF_PLATFORM: CONF_EVENT,
                event_trigger.CONF_EVENT_TYPE: EVENT_TYPE,
                event_trigger.CONF_EVENT_DATA: {
                    CONF_REMOTE: config[CONF_REMOTE],
                    CONF_BUTTON: config[CONF_BUTTON],
                },
            }
        ),
        action,
        trigger_info,
        platform_type="device",
    )
