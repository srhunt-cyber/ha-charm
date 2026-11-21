"""Constants used by CHaRM."""

DOMAIN = "charm"
PLATFORMS = ["remote"]

CONF_NAME = "name"
CONF_STREAMER_TYPE = "streamer_type"
CONF_STREAMER_MEDIA = "streamer_media"
CONF_STREAMER_REMOTE = "streamer_remote"
CONF_TV_ENTITY = "tv_entity"
CONF_AUDIO_ENTITY = "audio_entity"
CONF_POWER_MODE = "power_mode"
CONF_UNAVAILABLE_IS_OFF = "unavailable_is_off"

STREAMER_APPLE = "apple_tv"
STREAMER_ANDROID = "android_tv"
STREAMER_TYPES = (STREAMER_APPLE, STREAMER_ANDROID)

POWER_OBSERVED = "observed"
POWER_INFERRED = "inferred"
POWER_HYBRID = "hybrid"
POWER_MODES = (POWER_OBSERVED, POWER_INFERRED, POWER_HYBRID)

SERVICE_POWER_ON = "power_on"
SERVICE_POWER_OFF = "power_off"
SERVICE_SEND_KEY = "send_key"
SERVICE_VOLUME_UP = "volume_up"
SERVICE_VOLUME_DOWN = "volume_down"
SERVICE_MUTE = "mute"
ATTR_ROOM = "room"
ATTR_KEY = "key"
