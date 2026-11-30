"""Constants for irtrans."""

# Base component constants
NAME = "IRTrans"
DOMAIN = "irtrans"
DOMAIN_DATA = f"{DOMAIN}_data"
VERSION = "1.42"
ATTRIBUTION = ""
ISSUE_URL = "https://github.com/custom-components/irtrans/issues"
DEBUG = True

# Icons
ICON = "mdi:remote"

# Device classes

# Platforms
SENSOR = "sensor"
INFRARED = "infrared"
PLATFORMS = [SENSOR, INFRARED]

# Configuration and options
CONF_ENABLED = "enabled"
CONF_HOST = "nnn.nnn.nnn.nnn"
CONF_PORT = "21000"  # default IRTrans port
# Selects ASCII mode, sent once as the first 4 bytes of a connection (no newline).
# irserver would otherwise put the first 4 bytes in front of a later command.
ASCII_MODE = "ASCI"
GETVER = "Aver\n"  # Get firmware version from IRTrans
# The irserver software daemon (Linux/Windows) has no "ver" command and answers
# "Aver" with "RESULT ASCII Format Error". It is used with this command instead
# to check that the server is there (it exists on both device and daemon).
GETREMOTES0 = "Agetremotes 0\n"
IRSERVER_FIRMWARE = "irserver (software daemon)"
TIMEOUT = 40  # 10 is for slower systems too less
# Seconds to wait before each reconnect attempt, the last value is repeated
RECONNECT_DELAYS = (1, 5, 15, 30, 60)
# A connection that lasted this many seconds resets the delays above
STABLE_CONNECTION = 60
REPLY_TIMEOUT = 5  # seconds to wait for IRTrans to answer a single request

# Defaults
DEFAULT_NAME = DOMAIN


STARTUP_MESSAGE = f"""
-------------------------------------------------------------------
{NAME}
Version: {VERSION}
This is a custom integration!
If you have any issues with this you need to open an issue here:
{ISSUE_URL}
-------------------------------------------------------------------
"""

SERVICES_YAML = """send_irtrans_ir_command_&remote&:
  name: Send IRTrans IR Command
  description: Send for "&remote&" Remote an IR command
  target:
  fields:
    remote:
      name: Remote
      description: "&remote&"
      required: true
      selector:
        select:
          options:
            - "&remote&"
    ir_cmd:
      name: IR Command
      description: IR Command to send to "&remote&"
      required: true
      example: "vol+"
      selector:
        select:
          options:
&commands&
    led:
      name: LED
      description: Which LED to use for transmitting IR Command
      required: false
      example: "i"
      selector:
        select:
          options:
            - "i"
            - "e"
            - "b"
            - "1"
            - "2"
            - "3"
            - "4"
            - "5"
            - "6"
            - "7"
            - "8"
    bus:
      name: BUS
      description: The IRTrans Ethernet module that you want to send the command
      required: false
      example: "0"
      selector:
        select:
          options:
            - "0"
            - "1"
            - "2"
            - "3"
            - "4"
            - "5"
            - "6"
            - "7"
            - "8"
    mask:
      name: MASK
      description: This sets the net mask that chooses the modules connected through the IRTrans Serial Bus
      required: false
      example: "256"
      selector:
        number:
          min: 0
          max: 65535
          mode: box
"""

ICONS_JSON = '\t\t\t"send_irtrans_ir_command_&remote&": "mdi:remote"'
