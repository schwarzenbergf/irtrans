[![hacs][hacsbadge]][hacs]
[![Community Forum][forum-shield]][forum]
[![License][license-shield]](LICENSE)
![Github release latest](https://img.shields.io/github/v/tag/schwarzenbergf/irtrans?style=for-the-badge)
![Project Maintenance][maintenance-shield]
![irtrans](/custom_components/irtrans/images/logo.png)

# iRTrans
_Component to integrate with [irtrans](http://www.irtrans.de/en/shop/lan.php)._

**This component will set up the following platforms.**

Platform | Description
-- | --
`irtrans` | Sensor - Show content from iRTrans LAN device
`event`  | Device triggers and `irtrans_event` events for (learned) remote buttons
`service` | Action for each Remote to send IR commands

***

## Requirements
iRTrans appliances are devices which are able to send and receive (and to learn) IR (infrared) signals.
For more details see [here](http://www.irtrans.de/en/shop/lan.php).
This integration supports only so called `LAN` devices (which have an Ethernet or WiFi connection).
It works with devices that have their own IR Database. Devices without one can be used through the iRTrans `irserver` software (Linux/Windows), see [Using irserver](#using-irserver).
Learning of IR signals is not (yet) supported. There are good [applications](http://www.irtrans.de/en/download/) from iRTrans GmbH to do this.

## How it works
The communication with the iRTrans device follows [these API rules](https://www.irtrans.de/download/Docs/iRTrans%20TCP%20ASCII%20Interface_EN.pdf).

The basic procedure works as follows:

After successfully connected to an iRTrans device the configuration is read from the device. In the first step all the IR Remotes are fetched. In the second step for each Remote all available commands are read. Remotes and associated commands (buttons) are then stored as attributes of the Sensor entity, which will be created as representation of the iRTrans device.

![irtrans_sensor](/custom_components/irtrans/images/irtrans_sensor.png)
<sub>In this example 6 remotes (denon, dvbt2 ...) with their associated commands have been fetched from the iRTrans device.</sub>

**Sending IR commands**

For each Remote an action will be created with the following naming convention:

send_irtrans_ir_command_*remote_name*

where *remote_name* is the name of a (learned) IR Remote. You can try it in `Developer Tools` --> `Actions`: choose `Send IRTrans IR Command` for the Remote, pick the `IR Command` and press `Perform action`. `LED`, `BUS` and `MASK` are optional. The result is shown in the `last_response` attribute of the Sensor.

`Automations` can also be used to fire IR commands. Here is an example for an `Automation Action`:

```yaml
actions:
  - action: irtrans.send_irtrans_ir_command_lgsmarttv
    data:
      ir_cmd: vol+
```
No target and no `remote` are needed (since v1.45). Older automations which still contain `remote` and a target keep working.

There are many UI (lovelace) cards for Remote senders/receivers available. Here is one example, how to assign an action to a button of such a Remote card.
The [Generic Remote Control Card](https://github.com/dimagoltsman/generic-remote-control-card.git) allows individual configuration for each button of a Remote:

```yaml
type: custom:generic-remote-control-card
name: LG TV
remote_template: simple
buttons:
  power:
    call: irtrans.send_irtrans_ir_command_lgsmarttv
    data:
      ir_cmd: onoff
```
In this example the name of the card is `LG TV`, the button to use is `power`, the Remote name is `lgsmarttv` and the assigned command is `onoff`.

**Listening to IR commands**

Only IR commands which are known (learned) by the iRTrans device are recognised.

The easiest way to react to a button is a device trigger (since v1.44): in the automation editor choose `Add trigger` --> `Device`, select the iRTrans device and pick the button from the list, e.g. `"lgsmarttv: vol+" pressed`. If you learn new buttons on the iRTrans device, reload the integration or restart Home Assistant to see them in the list.

Every recognised button press also fires an `irtrans_event`, which can be used as a trigger as well:

```yaml
triggers:
  - trigger: event
    event_type: irtrans_event
    event_data:
      remote: lgsmarttv
      button: vol+
```

***

## Installation
### Install with HACS/Marketplace (recommended)

[HACS/Marketplace](https://community.home-assistant.io/t/custom-component-hacs) can be used to install this integration. Just search for iRTrans and install it directly from HACS/Marketplace. HACS/Marketplace will keep track of updates and you can easily upgrade iRTrans to latest version.
If iRTrans is not (yet) available when using the `Explore & Download Repositories` in the HACS/Marketplace page use the menu (three dots) in the upper right corner to add a `Custom Repository` : https://github.com/schwarzenbergf/irtrans.git .

![Add Custom Repository](/custom_components/irtrans/images/add2hacs.png)

After adding this [repository](https://github.com/schwarzenbergf/irtrans.git) and adding iRTrans to HACS/Marketplace (`Explore & Download Repositories`) do not forget to restart HA.

### Install manually

1. Install this integration by creating a `custom_components` folder in the same folder as your configuration.yaml, if it doesn't already exist.
2. Create another folder `irtrans` in the `custom_components` folder. Copy all files from [irtrans](/custom_components/irtrans) into the `irtrans` folder. Do not copy files from master branch, download latest release (.zip) from [here](https://github.com/schwarzenbergf/irtrans/releases) and copy the content of `custom_components/irtrans/` to the a/m irtrans folder.

### Configuration is done in the UI

After installing iRTrans (and the required restart of HA), add iRTrans to HA via

`Settings` --> `Devices & Services`.

Just use `Add Integration` button and search for iRTrans. Fill in `Host Address` & `Port` (default 21000) of the iRTrans device (or of the computer running `irserver`) and you are done.

![Config](/custom_components/irtrans/images/config_ui.png)

### Using irserver

For iRTrans devices without IR Database the iRTrans `irserver` software (Linux/Windows) can store the remotes. Enter the address of the computer running `irserver` and its port (default 21000) instead of the device address. The integration detects `irserver` automatically and shows it as `IRTrans irserver (software daemon)`.

- `irserver` has no version command, so its log shows a harmless `ASCII Format Error` for `ver` when Home Assistant connects.
- If `irserver` doesn't recognise any button presses from your remotes, check whether `Always RAW Mode` is switched on for the device (in `irclient`: `Status` --> your device --> `IR Settings`, option 14). With RAW Mode on, `irserver` can't match the received signals to normally learned buttons. Switching it off solved this for one user, see [#196](https://github.com/schwarzenbergf/irtrans/issues/196) for the steps. Note the Wake-on-LAN warning there before saving device settings.

<!---->


### Contributions are welcome!

If you want to contribute to this please read the [Contribution guidelines](CONTRIBUTING.md)

***
[license-shield]: https://img.shields.io/github/license/schwarzenbergf/irtrans?style=for-the-badge
[beta-shield]: https://img.shields.io/github/v/release/schwarzenbergf/irtrans?include_prereleases&style=for-the-badge
[irtrans]: https://github.com/custom-components/irtrans
[commits]: https://github.com/custom-components/irtrans/commits/master
[hacs]: https://github.com/custom-components/hacs
[hacsbadge]: https://img.shields.io/badge/HACS-Custom-orange.svg?style=for-the-badge
[irtransimg]: ![irtrans](/custom_components/irtrans/irtrans/logo.png)
[forum-shield]: https://img.shields.io/badge/community-forum-brightgreen.svg?style=for-the-badge
[forum]: https://community.home-assistant.io/
[maintenance-shield]: https://img.shields.io/badge/maintainer-%40schwarzenbergf-blue.svg?style=for-the-badge
[user-profile]: https://github.com/schwarzenbergf

