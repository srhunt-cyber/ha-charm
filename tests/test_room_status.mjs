import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";

const source = readFileSync(new URL("../custom_components/charm/frontend/charm-panel.js", import.meta.url), "utf8");
let Panel;
runInNewContext(source, {
  HTMLElement: class {
    attachShadow() {
      this.shadowRoot = { addEventListener() {} };
      return this.shadowRoot;
    }
  },
  customElements: {
    define(name, type) {
      assert.equal(name, "charm-house-panel");
      Panel = type;
    },
  },
  Date,
});
assert.ok(Panel, "Frontend must register CHaRM component");

function mkRoom(id, type = "android_tv", is_on = true) {
  return { id, type, is_on, streamer_media: `media_player.${id}`, streamer_remote: `remote.${id}` };
}
function entity(state, attributes = {}) {
  return { state, attributes };
}
function check(states, room) {
  const panel = new Panel();
  panel._hass = { states };
  return panel._roomStatus(room);
}

{
  const room = mkRoom("kitchen", "android_tv", false);
  const states = {
    [room.streamer_media]: entity("playing", { app_name: "Channels" }),
    [room.streamer_remote]: entity("on", { current_activity: "com.getchannels.dvr.app.beta" }),
    "sensor.kitchen_tivo_mqtt_playback": entity("playing", {
      channel: "WGN 9.1", program_title: "Morning News",
    }),
  };
  assert.deepEqual(
    JSON.parse(JSON.stringify(check(states, room))),
    { power: "OFF", detail: "TV off" },
    "TiVo buffering after panel power-off must not show as active TV"
  );
  room.is_on = true;
  assert.deepEqual(
    JSON.parse(JSON.stringify(check(states, room))),
    { power: "ON", detail: "WGN 9.1 · Morning News" }
  );
  states["sensor.kitchen_tivo_mqtt_playback"].state = "paused";
  assert.equal(check(states, room).detail, "Paused · WGN 9.1 · Morning News");

  // Explicit Android launcher wins over potentially stale Channels media info.
  states[room.streamer_remote].attributes.current_activity = "com.google.android.tvlauncher";
  assert.equal(check(states, room).detail, "Android Home");
  // An unavailable bridge must not keep showing the last program.
  states[room.streamer_remote].attributes.current_activity = "com.getchannels.dvr.app.beta";
  states["sensor.kitchen_tivo_mqtt_playback"].state = "unavailable";
  assert.equal(check(states, room).detail, "Channels");
}

{
  const room = mkRoom("family", "apple_tv", true);
  const states = {
    [room.streamer_media]: entity("playing", {
      app_name: "Hulu", media_title: "The Bear", media_artist: "Composer",
    }),
  };
  assert.equal(check(states, room).detail, "Hulu · The Bear · Composer");
  assert.equal(check({}, room).detail, "No playback details");
}
{
  const room = mkRoom("bar", "integrated_android_tv", true);
  const states = {
    [room.streamer_media]: entity("playing", {
      app_id: "com.netflix.ninja", media_title: "A Documentary",
    }),
  };
  assert.equal(check(states, room).detail, "Netflix · A Documentary");
}
{
  // Room name can include a descriptor while MQTT device ID remains "master".
  const room = mkRoom("master_bedroom", "android_tv", true);
  const states = {
    [room.streamer_media]: entity("playing", { app_name: "Channels" }),
    "sensor.master_tivo_mqtt_playback": entity("playing", {
      channel_number: "6073", program_title: "Breaking News",
    }),
  };
  assert.equal(check(states, room).detail, "6073 · Breaking News");
  room.is_on = null;
  assert.equal(check(states, room).power, "UNKNOWN");
}
{
  // An ADB media_player can supplement Android TV Remote metadata, but its
  // presence does not override an explicit non-Channels foreground activity.
  const room = mkRoom("bedroom", "android_tv", true);
  room.android_adb_media_entity = "media_player.bedroom_adb";
  const states = {
    [room.streamer_media]: entity("on", {}),
    [room.streamer_remote]: entity("on", {}),
    "media_player.bedroom_adb": entity("playing", {
      app_id: "com.netflix.ninja", media_title: "Sample Episode",
    }),
  };
  assert.equal(check(states, room).detail, "Netflix · Sample Episode");
  states[room.streamer_remote].attributes.current_activity = "com.google.android.tvlauncher";
  assert.equal(check(states, room).detail, "Android Home");
}
{
  const panel = new Panel();
  const slow = {
    parentElement: { clientWidth: 100 },
    scrollWidth: 300,
    classList: { classes: [], add(name) { this.classes.push(name); } },
    style: {
      values: {},
      setProperty(k,v) { this.values[k] = v; },
      set animationDelay(v) { this.values.delay = v; },
    },
  };
  const short = {
    ...slow,
    scrollWidth: 75,
    classList: { classes: [], add(name) { this.classes.push(name); } },
    style: { setProperty() { throw new Error("short title should not scroll"); } },
  };
  panel.shadowRoot.querySelectorAll = () => [slow, short];
  panel._setupStatusTickers();
  assert.deepEqual(slow.classList.classes, ["scrolling"]);
  assert.equal(slow.style.values["--ticker-travel"], "-203px");
  assert.deepEqual(short.classList.classes, []);
}

console.log("CHaRM room sidebar status tests passed");
