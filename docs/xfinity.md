# Native Xfinity Stream (a40)

Enable Xfinity in Household settings and add favorites from Browse channels > Xfinity. Sign into the app on every device. Android requires the room's ADB entity. Apple TV uses native media_player.play_media. Alexa labels use the Xfinity suffix.

For local and regional channels, open the signed-in Xfinity Stream website, use browser Developer Tools > Network, reload live listings, copy the JSON response of the channelmap request from xtvapi.cloudtv.comcast.net, and paste it into the Xfinity import field. Only normalized identifiers, names and numbers are stored. Do not share the raw response publicly. National starter IDs are observed, not a guarantee of entitlement.

Verified Android: `xtv://live/ESPN/7642769970651506105/ESPND` with explicit LaunchActivity and `--activity-clear-top`. Verified Apple TV: `xtv://watch/7642769970651506105/7606236790691034117?client=tvOS`. CNN works with SD and HD station IDs. The native interfaces are not publicly supported APIs; app updates may change them. Android package/activity was verified on TiVo Stream 4K; other devices remain to be validated. Native tuning reports dispatch, not independent playback verification.
