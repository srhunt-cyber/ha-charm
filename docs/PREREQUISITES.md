# CHaRM prerequisites — installation checklist

CHaRM is a **Home Assistant custom integration**, not a replacement for
device integrations, the Channels DVR server, or the Channels client apps.
Pair and test your television/streamer devices **in Home Assistant before**
configuring CHaRM. The base TV remote does **not** require an Echo, Nabu Casa,
ADB or the optional MQTT companion.

## Base TV control — required

1. **Home Assistant** with a functioning custom-integrations installation
   (tested against the HA Core 2026.11 family). Make a backup before installing.
2. A working **Channels DVR** setup and the **Channels app already installed
   and usable** on each supported Apple TV or Android TV/Google TV streamer
   or smart television you want to control. CHaRM does not set up your DVR,
   or install its clients. CHaRM can retrieve the lineup from a reachable configured DVR server.
3. The **appropriate Home Assistant playback-device integration**, already
   paired and exposing a working media player **and remote**:
   - [Apple TV](https://www.home-assistant.io/integrations/apple_tv/) for
     tvOS clients, with its `media_player.*` and `remote.*`.
   - [Android TV Remote](https://www.home-assistant.io/integrations/androidtv_remote/)
     for Android TV/Google TV boxes and supported TVs, with its
     `media_player.*` and `remote.*`.
   - [Sony Bravia TV](https://www.home-assistant.io/integrations/braviatv/)
     is an optional alternative for supported built-in Sony TV control;
     use CHaRM's Sony direct remote profile only when its remote entity
     actually comes from that integration.
   - A separate **physical TV** integration (LG webOS, Sony, etc.) may be
     configured for power feedback, plus a **receiver/audio** integration
     for volume where applicable. These are required only if you want
     CHaRM to control those separate devices. The TV's network and
     standby/HDMI-CEC behavior vary by model.
4. A stable network path between Home Assistant and each device. On Android
   TV/Google TV, CHaRM also uses the **Channels client-local HTTP API
   (TCP port 57000)** on the box or TV running Channels. Enter that
   *client's* private IP, not the DVR server IP.

**Important:** A Google Cast/Chromecast `media_player` does **not** replace
the Android TV Remote `media_player`. A Chromecast **with Google TV** can
run Channels; a cast-only Chromecast with no installed Channels app cannot
act as this integration's Android TV client.

## Network preparation — strongly recommended

Reserve each device's LAN IP in your router's DHCP settings (sometimes called fixed IP or DHCP reservation). This keeps addresses stable without manually assigning static addresses on the devices. If you use manually assigned addresses instead, avoid DHCP pool conflicts.

| Device | What to record |
| --- | --- |
| Channels DVR server | Reachable hostname or IP; TCP 8089 |
| Android / Google TV Channels client | Private LAN IP; TCP 57000 for Channels and the authorized ADB connection |
| Apple TV Channels client | Stable LAN IP for DVR client mapping and compatible extended transport controls |
| Physical TV and AVR | Stable IP if their HA integrations use IP control |

Home Assistant must be able to reach these devices across any VLAN or trusted VPN used. DVR connectivity from the streaming app alone does not establish HA-to-client connectivity. If an address changes, update the corresponding HA integration and CHaRM client configuration or mapping as needed.

## Android app launching — required for CHaRM Android rooms

Install Home Assistant's separate
[**Android Debug Bridge** integration](https://www.home-assistant.io/integrations/androidtv/)
(**ADB**; HA integration domain `androidtv`) for every Android / Google TV room. Normal navigation and power may work even when app launching requires ADB. CHaRM supports an ADB
`remote.*` or compatible `media_player.*` as a launcher, while continuing
to use the **normal Android TV Remote** integration for D-pad keys.

- Enable Developer options (often Settings → About → repeatedly select Build), then enable network debugging on the **Android TV/Google TV device** according to its OS version. Accept Home Assistant's debugging authorization prompt. See the [Android setup guide](ANDROID_TV_SETUP.md).
- ADB authorization from another computer or a separate monitoring service
  does **not** automatically authorize Home Assistant.
- Do **not** expose ADB port 5555, or the Channels app's client API port
  57000, to the public Internet. Use trusted local connectivity.

**ADB is required for full CHaRM Android / Google TV functionality, not for Apple TV.** Without ADB, some devices require manually opening Channels before tuning works. Existing rooms remain usable until their settings are edited. Do not configure an ADB
remote as CHaRM's normal navigation remote.

## Alexa voice control — two separate Home Assistant integrations

The following are needed for CHaRM's **tested household Alexa scenes and
per-Echo voice routing**. Neither is needed for basic TV remote control.

1. [**Home Assistant Cloud (Nabu Casa) with Amazon Alexa**](https://www.home-assistant.io/cloud/alexa/)
   — connects Alexa to Home Assistant and lets you **expose CHaRM's scene
   entities** to Alexa. Enable Alexa in Home Assistant's voice-assistant
   configuration, link the appropriate Alexa account, choose which CHaRM
   scenes to expose, and allow Alexa to discover them. The separate manual
   [Alexa Smart Home skill](https://www.home-assistant.io/integrations/alexa.smart_home/)
   is a possible non-Cloud route, but this alpha's guided/tested setup uses
   Nabu Casa.
2. [**Alexa Devices**](https://www.home-assistant.io/integrations/alexa_devices/)
   — separately connects the physical Echo devices to Home Assistant
   and provides **`event.*_voice_event` entities**. CHaRM uses those
   events to determine **which Echo heard the voice request**, so it can
   route a household scene to the right TV. Select the *event entities*,
   not Echo media players, in each CHaRM room. This is the HA **Alexa
   Devices** integration, not the third-party Alexa Media Player add-on.

**Both parts play different roles:** Nabu Casa/Alexa makes the scene
callable **from Alexa**, while Alexa Devices provides **source-Echo
attribution**. Installing one does not provide the other's function.

Once the integrations are working:
- Open the single **CHaRM Household** configuration and enable
  **Publish CHaRM Alexa scenes**. A household favorite automatically
  contributes one stable-name scene; a TV-specific favorite can supply
  an alternate channel number for that room.
- Assign each room's Alexa Devices `event.*_voice_event` entities and
  explicitly enable **Live Alexa voice control** for that room. Unassigned
  Echos cannot be guessed safely.
- Expose the CHaRM scenes via Home Assistant Cloud/Alexa, run Alexa device
  discovery if necessary, and configure any desired Alexa Routines.
  CHaRM creates Home Assistant scenes, but cannot guarantee automatic
  Amazon-side discovery or create all Alexa Routines for you.

**Alexa privacy:** CHaRM uses voice-event timing for attribution and
should never need your spoken command transcripts or Alexa passwords.

## Optional monitoring extras

The independent [Channels Android MQTT companion](ANDROID_COMPANION.md)
can enhance sidebar now-playing information and provide device monitoring.
It is **not required** for tuning, power, Apple TV, Android TV, or Alexa scenes.
An existing MQTT broker is needed only if you choose that companion.

## Quick verification before CHaRM setup

In Home Assistant's **Developer Tools → States**, confirm the streamer
`media_player.*`, normal `remote.*`, optional TV/receiver entities, and
(if you use Alexa voice) each Echo's `event.*_voice_event` all exist.
For ADB, confirm the separate Android Debug Bridge entity is authorized,
then verify it can open the installed Channels package. Test each room's
power and remote keys directly before asking CHaRM to combine them.

Continue with [CHaRM alpha installation](ALPHA_INSTALL.md).
