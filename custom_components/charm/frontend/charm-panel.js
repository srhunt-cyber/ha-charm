/* CHaRM alpha: responsive whole-house remote, no Lovelace YAML required.
 * Uses Home Assistant's panel `hass` object and read-only charm/rooms WS API.
 */
class CharmHousePanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
    this._rooms = [];
    this._selected = "";
    this._digits = "";
    this._loading = false;
    this._error = "";
    this._timer = null;
    this._keypadTimer = null;
    this._pending = new Map();
    this._tuneSeq = new Map();
    this._appsOpen = false;
    // Mobile starts at the room-status list, then drills into controls.
    // Desktop always displays both the room rail and remote.
    this._mobileView = "rooms";
    this._household = { interface_mode: "auto", configured: false };
    this._navigationInitialized = false;
    this._lastInterfaceMode = null;
    this._advancedOpen = false;
    this._roomReadFailureAt = null;
    this._lastMarkup = null;
    this._interacting = false;
    this._editor = null;
    this._editTarget = "household";
    this._editDraft = [];
    this._editMode = "custom";
    this._editGroup = "favorites";
    this._editSearch = "";
    this._editError = "";
    this._editBusy = false;
    this._autoVoice = true;
    this._resume = () => { if (!document.hidden) this._loadRooms(); };
    this.shadowRoot.addEventListener("pointerdown", () => { this._interacting = true; });
    for (const type of ["pointerup", "pointercancel"]) {
      this.shadowRoot.addEventListener(type, () => { this._interacting = false; });
    }
    this.shadowRoot.addEventListener("click", (event) => { this._interacting = false; this._click(event); });
    this.shadowRoot.addEventListener("change", (event) => this._change(event));
    this.shadowRoot.addEventListener("input", (event) => this._input(event));
    this.shadowRoot.addEventListener("keydown", (event) => {
      if (event.key === "Enter" && event.target?.dataset?.channelInput !== undefined) {
        event.preventDefault();
        this._send("tune", { channel: this._resolveKeypadChannel(this._digits) });
      }
    });
  }

  set hass(hass) {
    this._hass = hass;
    // Avoid replacing a focused channel-entry input during frequent HA updates.
    if (this.isConnected && !this._editor && !this.shadowRoot.querySelector("[data-channel-input]:focus")) {
      this._render();
    }
  }

  set narrow(value) { this._narrow = Boolean(value); }
  set panel(value) { this._panel = value; }

  connectedCallback() {
    document.addEventListener("visibilitychange", this._resume);
    window.addEventListener("pageshow", this._resume);
    this._render();
    this._loadRooms();
    this._timer = setInterval(() => this._loadRooms(), 3000);
  }

  disconnectedCallback() {
    document.removeEventListener("visibilitychange", this._resume);
    window.removeEventListener("pageshow", this._resume);
    clearInterval(this._timer);
    this._timer = null;
    this._clearKeypadTimer();
  }

  _clearKeypadTimer() {
    if (this._keypadTimer !== null) clearTimeout(this._keypadTimer);
    this._keypadTimer = null;
  }

  _resolveKeypadChannel(raw) {
    const typed = String(raw ?? "").trim();
    const room = this._room();
    // TiVo-like OTA major channel entry. Preserve an explicitly configured
    // integer favorite, which may represent a cable/IPTV channel.
    if (!room || room.type === "apple_tv" || !/^[0-9]{1,2}\.?$/.test(typed)) {
      return typed;
    }
    const major = typed.endsWith(".") ? typed.slice(0, -1) : typed;
    const number = Number(major);
    if (number < 2 || number > 69) return typed;
    const exactFavorite = (room.favorites || []).some(fav => fav.number === major);
    if (exactFavorite && !typed.endsWith(".")) return major;
    return major + ".1";
  }

  _scheduleKeypadTune() {
    this._clearKeypadTimer();
    const room = this._room();
    if (!room || room.type === "apple_tv" || !room.android_api_configured) return;
    const digits = this._digits;
    if (!/^[0-9]{1,2}\.?$/.test(digits)) return;
    const n = Number(digits.endsWith(".") ? digits.slice(0, -1) : digits);
    if (n < 2 || n > 69) return;
    const roomId = room.id;
    // Short OTA-style entries auto-tune after no more digits arrive.
    // Longer cable/IPTV numbers always require Enter or Tune LIVE.
    this._keypadTimer = setTimeout(() => {
      this._keypadTimer = null;
      if (this._selected !== roomId || this._digits !== digits) return;
      this._send("tune", { channel: this._resolveKeypadChannel(digits) });
    }, 3000);
  }

  _escape(value) {
    return String(value ?? "").replace(/[&<>"']/g, (char) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[char]);
  }

  async _loadRooms() {
    if (!this._hass || this._loading || document.hidden) return;
    this._loading = true;
    try {
      const result = await this._hass.callWS({ type: "charm/rooms" });
      this._rooms = result.rooms || [];
      this._household = result.household || {
        interface_mode: "auto", configured: false
      };
      const mode = ["auto", "single", "nested"].includes(
        this._household.interface_mode
      ) ? this._household.interface_mode : "auto";
      // Apply household landing preference only on first load or when
      // that preference changes, never on every three-second refresh.
      // Otherwise periodic polling would throw the user out of a remote.
      if (!this._navigationInitialized || mode !== this._lastInterfaceMode) {
        this._mobileView = mode === "single" ||
          (mode === "auto" && this._rooms.length <= 1)
          ? "remote" : "rooms";
        this._navigationInitialized = true;
        this._lastInterfaceMode = mode;
      }
      if (!this._rooms.some((room) => room.id === this._selected)) {
        this._selected = this._rooms[0]?.id || "";
        this._digits = "";
      }
      // Preserve command failures so polling does not immediately hide them.
      this._roomReadFailureAt = null;
    } catch (error) {
      if (this._roomReadFailureAt === null) this._roomReadFailureAt = Date.now();
      console.debug("CHaRM room refresh failed", error);
    } finally {
      this._loading = false;
      // Don't drop keyboard focus while a user types a channel number.
      if (!this._editor && !this.shadowRoot.querySelector("[data-channel-input]:focus")) this._render();
    }
  }

  _room() {
    return this._rooms.find((room) => room.id === this._selected);
  }

  _firstText(attrs, ...keys) {
    for (const key of keys) {
      const v = attrs?.[key];
      if (typeof v !== "string") continue;
      const str = v.trim();
      if (str && !["unknown", "unavailable", "none", "null"].includes(str.toLowerCase())) {
        return str;
      }
    }
    return "";
  }

  _appLabel(raw) {
    const value = String(raw || "").trim();
    const lower = value.toLowerCase();
    if (!value) return "";
    if (lower === "channels" || lower === "channels beta"
        || lower.startsWith("com.getchannels.dvr")) return "Channels";
    if (["com.google.android.tvlauncher", "com.google.android.apps.tv.launcherx",
         "com.android.tv.launcher", "launcher"].includes(lower)) return "Android Home";
    const known = {
      "com.netflix.ninja": "Netflix",
      "com.google.android.youtube.tv": "YouTube",
      "com.amazon.amazonvideo.livingroom": "Prime Video",
      "com.disney.disneyplus": "Disney+",
      "com.hulu.livingroomplus": "Hulu",
      "com.wbd.stream": "Max",
    };
    if (known[lower]) return known[lower];
    return /^(com|org|net)\.[a-z0-9_.]+$/i.test(value) ? "" : value;
  }

  _tivoPlaybackSensor(room) {
    if (room.type !== "android_tv") return null;
    const key = String(room.id || "").replace(/-/g, "_");
    // MQTT's default_entity_id uses its configured device ID. Allow the
    // first word for room names such as "Master Bedroom"/"Florence Studio".
    for (const id of new Set([key, key.split("_")[0]])) {
      const state = this._hass?.states?.[`sensor.${id}_tivo_mqtt_playback`];
      if (state && !["unknown", "unavailable"].includes(state.state)) return state;
    }
    return null;
  }

  _roomIcon(room) {
    // A room's own Home Assistant icon picker takes priority. New/legacy
    // rooms without an icon get an intelligible generic fallback instead
    // of exposing household-specific configuration requirements.
    const configured = typeof room?.room_icon === "string"
      ? room.room_icon.trim() : "";
    if (/^[a-z][a-z0-9_-]*:[a-z0-9_-]+$/i.test(configured)) {
      return configured;
    }
    const name = String(room?.name || room?.id || "")
      .toLowerCase().replaceAll("_", " ");
    if (/\b(kitchen|pantry)\b/.test(name)) return "mdi:chef-hat";
    if (/\b(bar|lounge)\b/.test(name)) return "mdi:glass-cocktail";
    if (/\b(guest|bedroom|master|sleeping)\b/.test(name)) return "mdi:bed-outline";
    if (/\b(walkout|patio|porch|outdoor|deck)\b/.test(name)) return "mdi:door-open";
    if (/\b(media|theater|theatre|cinema)\b/.test(name)) return "mdi:theater";
    if (/\b(family|living|den)\b/.test(name)) return "mdi:sofa-outline";
    if (/\b(office|study)\b/.test(name)) return "mdi:desk";
    return "mdi:television";
  }

  _roomStatus(room) {
    const power = room.is_on === true ? "ON" :
      room.is_on === false ? "OFF" : "UNKNOWN";
    // TiVo's Channels client can keep buffering for hours after the LG
    // panel turns OFF. Hide old metadata whenever TV power is known OFF.
    if (power === "OFF") return { power, detail: "TV off" };

    const states = this._hass?.states || {};
    const media = states[room.streamer_media];
    const remote = states[room.streamer_remote];
    const attrs = media?.attributes || {};
    const adbEntity = room.android_adb_media_entity || "";
    const adbMedia = adbEntity.startsWith("media_player.") ? states[adbEntity] : null;
    const adbAttrs = adbMedia?.attributes || {};
    const activity = this._firstText(remote?.attributes, "current_activity");
    const appId = this._firstText(adbAttrs, "app_id") ||
      this._firstText(attrs, "app_id");
    const appName = this._firstText(adbAttrs, "app_name", "source") ||
      this._firstText(attrs, "app_name", "source");
    // Prefer explicit Android foreground activity over stale app metadata.
    // ADB media_player (if configured) supplements standard remote metadata.
    const isApple = room.type === "apple_tv";
    const foreground = !isApple && activity ? activity : (appName || appId);
    const customChannelsId = String(room.channels_app_package || "").trim();
    // The package selector supports custom installed Channels identifiers.
    // Recognize only the actually observed foreground app, never stale
    // background media metadata if Android TV Remote reports a launcher.
    const app = customChannelsId && foreground === customChannelsId
      ? "Channels"
      : (!isApple && activity
        ? (this._appLabel(activity) || "Android app")
        : (this._appLabel(foreground) ||
          this._appLabel(appName) || this._appLabel(appId)));
    const channels = app === "Channels";
    const mediaTitle = this._firstText(
      attrs, "media_title", "media_series_title", "media_channel"
    ) || this._firstText(
      adbAttrs, "media_title", "media_series_title", "media_channel"
    );
    const artist = this._firstText(attrs, "media_artist") ||
      this._firstText(adbAttrs, "media_artist");

    if (app === "Android Home") return { power, detail: "Android Home" };
    if (channels) {
      const sensor = this._tivoPlaybackSensor(room);
      if (sensor && ["playing", "paused"].includes(sensor.state)) {
        const channel = this._firstText(
          sensor.attributes, "channel", "channel_name", "channel_number"
        );
        const program = this._firstText(sensor.attributes, "program_title");
        const parts = [channel, program].filter(Boolean);
        if (parts.length) {
          return {
            power,
            detail: (sensor.state === "paused" ? "Paused · " : "") +
              parts.join(" · "),
          };
        }
      }
    }
    if (mediaTitle) {
      const suffix = artist && !mediaTitle.includes(artist) ? " · " + artist : "";
      return { power, detail: (app ? app + " · " : "") + mediaTitle + suffix };
    }
    if (app) return { power, detail: app };
    if (media?.state === "playing") {
      return { power, detail: "Playing · details unavailable" };
    }
    if (media?.state === "paused") return { power, detail: "Paused" };
    return { power, detail: power === "ON" ? "No playback details" : "TV state unconfirmed" };
  }

  _setupStatusTickers() {
    // Reuse one global animation phase to keep scroll positions smooth across
    // the panel's periodic 3-second refresh.
    const phaseSeconds = -((Date.now() % 16000) / 1000);
    for (const track of this.shadowRoot.querySelectorAll(".room-now-text")) {
      const viewport = track.parentElement;
      const overflow = track.scrollWidth - viewport.clientWidth;
      if (overflow > 3) {
        track.style.setProperty("--ticker-travel", `-${Math.ceil(overflow + 3)}px`);
        track.style.animationDelay = `${phaseSeconds}s`;
        track.classList.add("scrolling");
      }
    }
  }

  _button(label, action, value = "", extraClass = "", disabled = false, icon = "") {
    return '<button type="button" class="control ' + extraClass +
      '" data-action="' + this._escape(action) +
      '" data-value="' + this._escape(value) +
      '"' + (disabled ? " disabled" : "") + ">" + (icon ? '<ha-icon aria-hidden="true" icon="' + this._escape(icon) + '"></ha-icon>' : "") + '<span>' + this._escape(label) + "</span></button>";
  }

  async _send(action, values = {}) {
    const room = this._room();
    if (!room) return;
    if (this._hass?.connection?.connected === false || this._roomReadFailureAt !== null) {
      this._clearKeypadTimer();
      this._render();
      return;
    }
    // Transport/volume can always respond during a slow tune. Prevent only
    // duplicate power/app/guide requests while a room command is pending.
    const isTune = action === "tune" || action === "watch";
    const count = this._pending.get(room.id) || 0;
    if (count > 0 && !isTune &&
        ["power_on", "power_off", "guide", "channels_home", "launch_app"].includes(action)) return;
    this._clearKeypadTimer();
    if (action === "tune" && !/^\d{1,6}(\.\d{1,3})?$/.test(String(values.channel || ""))) {
      this._error = "Enter a channel number such as 2.1 or 6073.";
      this._render();
      return;
    }
    const seq = isTune ? (this._tuneSeq.get(room.id) || 0) + 1 : null;
    if (seq !== null) this._tuneSeq.set(room.id, seq);
    this._pending.set(room.id, count + 1);
    this._error = "";
    this._render();
    try {
      await this._hass.callService("charm", action, { room: room.id, ...values });
      if (action === "tune" && this._tuneSeq.get(room.id) === seq) this._digits = "";
    } catch (error) {
      // Superseded channel requests are expected when channel surfing.
      // Don't show an obsolete cancellation over the newer request.
      if (!isTune || this._tuneSeq.get(room.id) === seq) {
        if (this._hass?.connection?.connected === false || /connection lost/i.test(error.message || String(error))) {
          this._roomReadFailureAt ??= Date.now();
        } else {
          this._error = room.name + ": " + (error.message || String(error));
        }
      }
    } finally {
      const remaining = (this._pending.get(room.id) || 1) - 1;
      if (remaining > 0) this._pending.set(room.id, remaining);
      else this._pending.delete(room.id);
      await this._loadRooms();
      this._render();
    }
  }

  _click(event) {
    const button = event.target.closest("button");
    if (!button || button.disabled) return;
    if (button.dataset.room) {
      this._clearKeypadTimer();
      this._selected = button.dataset.room;
      this._mobileView = "remote";
      this._advancedOpen = false;
      this._appsOpen = false;
      this._digits = "";
      this._error = "";
      this._render();
      return;
    }
    const action = button.dataset.action;
    const value = button.dataset.value;
    if (!action) return;
    if (action.startsWith("editor-")) {
      this._editorAction(action, value);
      return;
    }
    if (action === "rooms-back") {
      this._mobileView = "rooms";
      this._clearKeypadTimer();
      this._error = "";
      this._render();
    } else if (action === "advanced-toggle") {
      this._advancedOpen = !this._advancedOpen;
      this._render();
    } else if (action === "append") {
      if (this._digits.length < 12) this._digits += value;
      this._scheduleKeypadTune();
      this._render();
    } else if (action === "clear") {
      this._clearKeypadTimer();
      this._digits = "";
      this._render();
    } else if (action === "backspace") {
      this._digits = this._digits.slice(0, -1);
      this._scheduleKeypadTune();
      this._render();
    } else if (action === "tune") {
      this._send("tune", { channel: value || this._resolveKeypadChannel(this._digits) });
    } else if (action === "key") {
      this._send("send_key", { key: value });
    } else if (action === "apps-toggle") {
      this._appsOpen = !this._appsOpen;
      this._render();
    } else if (action === "app") {
      this._appsOpen = false;
      this._send("launch_app", { app: value });
    } else if (action === "settings") {
      window.location.assign("/config/integrations/integration/charm");
    } else if (action === "menu") {
      this.dispatchEvent(new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true }));
    } else {
      this._send(action);
    }
  }

  _change(event) {
    if (event.target.dataset.autoVoice !== undefined) { this._autoVoice = event.target.checked; return; }
    if (event.target.dataset.editorField !== undefined) {
      const field = event.target.dataset.editorField;
      if (field === "target") { this._editTarget = event.target.value; this._resetDraft(); }
      if (field === "group") this._editGroup = event.target.value;
      if (field === "mode") this._editMode = event.target.value;
      this._renderEditor(); return;
    }
    if (event.target.dataset.appSelect !== undefined) {
      const app = event.target.value;
      if (app) this._send("launch_app", { app });
      event.target.selectedIndex = 0;
    }
  }

  _input(event) {
    if (event.target.dataset.editorField === "search") {
      this._editSearch = event.target.value;
      this._renderEditor(true); return;
    }
    if (event.target.dataset.channelInput !== undefined) {
      this._digits = event.target.value.trim();
      this._scheduleKeypadTune();
    }
  }


  _resetDraft() {
    const room = this._editor.rooms.find(r => r.id === this._editTarget);
    this._editDraft = (this._editTarget === "household" ? this._editor.household_favorites : room?.favorites || []).map(x => ({...x}));
    this._editMode = room?.mode || "custom";
  }

  async _editorAction(action, value) {
    if (this._editBusy) return;
    if (action === "editor-close") {
      this._editor = null; this._lastMarkup = null; this._render(); this._loadRooms(); return;
    }
    if (action === "editor-add") {
      const channel = this._editor.catalog?.channels?.find(c => c.number === value);
      if (channel && !this._editDraft.some(c => c.number === value) && this._editDraft.length < 100)
        this._editDraft.push({name: channel.name, number: channel.number});
      this._renderEditor(); return;
    }
    if (action === "editor-remove") {
      this._editDraft = this._editDraft.filter(c => c.number !== value);
      this._renderEditor(); return;
    }
    if (action === "editor-up" || action === "editor-down") {
      const n = this._editDraft.findIndex(c => c.number === value);
      const other = n + (action === "editor-up" ? -1 : 1);
      if (n >= 0 && other >= 0 && other < this._editDraft.length)
        [this._editDraft[n], this._editDraft[other]] = [this._editDraft[other], this._editDraft[n]];
      this._renderEditor(); return;
    }
    if (action === "editor-voice-pick") {
      const channel = this._editor.catalog?.channels?.find(c => c.number === value);
      if (channel) { this.shadowRoot.querySelector("[data-voice-name]").value = channel.name; this.shadowRoot.querySelector("[data-voice-number]").value = channel.number; }
      return;
    }
    if (action === "editor-import") {
      for (const c of this._editorResults()) {
        if (this._editDraft.length >= 100) break;
        if (!this._editDraft.some(f => f.number === c.number)) this._editDraft.push({name:c.name,number:c.number});
      }
      this._renderEditor(); return;
    }
    let request;
    if (action === "editor-open") request = {type:"charm/editor"};
    if (action === "editor-refresh") request = {type:"charm/editor", host:this.shadowRoot.querySelector("[data-dvr-host]").value.trim(), refresh:true};
    if (action === "editor-save") request = {type:"charm/save_favorites", target:this._editTarget, favorites:this._editDraft, mode:this._editMode, auto_voice:this._autoVoice};
    if (action === "editor-voice-add") request = {type:"charm/voice_channel", operation:"add", name:this.shadowRoot.querySelector("[data-voice-name]").value.trim(), number:this.shadowRoot.querySelector("[data-voice-number]").value.trim()};
    if (action === "editor-voice-remove") {
      if (!window.confirm("Remove this Alexa scene? Existing routines using it may stop working.")) return;
      request = {type:"charm/voice_channel",operation:"remove",key:value};
    }
    if (!request) return;
    this._editBusy = true; this._editError = "";
    try {
      this._editor = await this._hass.callWS(request);
      if (action === "editor-open" || action === "editor-save") this._resetDraft();
      if (action === "editor-open") { this._autoVoice = true; this._editTarget = "household"; this._resetDraft(); }
    } catch(error) {
      this._editError = error.message || String(error);
      if (!this._editor) { this._error = this._editError; this._render(); }
    } finally {
      this._editBusy = false;
      if (this._editor) this._renderEditor();
    }
    if (action === "editor-open" && this._editor?.host) {
      const current = this._editor;
      try {
        const refreshed = await this._hass.callWS({type:"charm/editor",refresh:true});
        if (this._editor === current) {
          this._editor = refreshed;
          this._renderEditor();
        }
      } catch (error) {
        if (this._editor === current) {
          this._editError = "DVR refresh failed; cached channels remain available: " + (error.message || String(error));
          this._renderEditor();
        }
      }
    }
  }

  _editorResults() {
    const catalog = this._editor?.catalog || {};
    const group = (catalog.collections || []).find(c => c.id === this._editGroup);
    const all = catalog.channels || [];
    const ordered = group ? group.numbers.map(n => all.find(c => c.number === n)).filter(Boolean)
      : this._editGroup === "favorites" ? all.filter(c => c.favorite) : all;
    const q = this._editSearch.trim().toLowerCase();
    return ordered.filter(c => [c.name,c.number,c.call_sign,c.source].join(" ").toLowerCase().includes(q));
  }

  _renderEditor(restoreFocus=false) {
    if (!this._editor) return;
    const e = this._editor, esc = x => this._escape(x);
    const options = (values, current) => values.map(([v,l]) => '<option value="' + esc(v) + '"' + (v === current ? " selected" : "") + '>' + esc(l) + '</option>').join("");
    const groups = e.catalog?.collections || [];
    const group = groups.find(c => c.id === this._editGroup);
    const results = this._editorResults();
    const chosen = new Set(this._editDraft.map(c => c.number));
    const btn = (label,action,value="",disabled=false) => '<button data-action="' + action + '" data-value="' + esc(value) + '"' + (disabled ? " disabled" : "") + '>' + esc(label) + '</button>';
    const cursor = restoreFocus ? this.shadowRoot.querySelector("[data-editor-field=search]")?.selectionStart : null;
    this.shadowRoot.innerHTML = `
      <style>
        :host{display:block;padding:16px;padding-top:calc(16px + env(safe-area-inset-top,0px));color:var(--primary-text-color);background:var(--primary-background-color);font-family:system-ui,sans-serif}
        *{box-sizing:border-box} .editor{max-width:1000px;margin:auto} .line{display:flex;align-items:center;gap:8px;flex-wrap:wrap}.line label{flex:1;min-width:140px}
        .pane{border:1px solid var(--divider-color);border-radius:14px;padding:14px;margin:12px 0;background:var(--card-background-color)}
        .columns{display:grid;grid-template-columns:1fr 1fr;gap:12px}.scroll{max-height:440px;overflow:auto}
        button,input,select{font:inherit;color:inherit;background:var(--secondary-background-color);border:1px solid var(--divider-color);border-radius:8px;padding:8px;min-height:40px}button{cursor:pointer}button:disabled{opacity:.45} input,select{width:100%;margin:4px 0} .row{display:flex;gap:7px;align-items:center;padding:7px 0;border-bottom:1px solid var(--divider-color)}.row span{flex:1;min-width:0}.row small{display:block;color:var(--secondary-text-color)}.row img{width:48px;height:30px;object-fit:contain}.row button{flex:none} h2,h3{margin:8px 0} .notice{color:var(--secondary-text-color);font-size:13px}.error{color:var(--error-color)} @media(max-width:720px){.columns{grid-template-columns:1fr}}
      </style>
      <div class="editor">
        <div class="line">${btn("← Remote","editor-close")}<h2>CHaRM channel setup</h2></div>
        ${this._editError ? '<p class="error">'+esc(this._editError)+'</p>':""}
        <div class="pane"><h3>Channels DVR server</h3><div class="line"><label>Hostname or LAN IP<input data-dvr-host value="${esc(e.host)}" placeholder="dvr.local"></label>${btn("Refresh lineup","editor-refresh")}</div><div class="notice">${esc(e.dvr_status || "Not connected")} · ${e.catalog?.channels?.length || 0} channels · ${e.catalog?.collections?.length || 0} collections. ${e.dvr_last_refresh ? "Last refreshed: "+esc(new Date(e.dvr_last_refresh).toLocaleString()) : ""} Port 8089 is automatic.</div></div>
        <div class="pane"><h3>Remote favorites</h3><label>Applies to<select data-editor-field="target">${options([["household","Household defaults"],...e.rooms.map(r=>[r.id,r.name])],this._editTarget)}</select></label>
        ${this._editTarget !== "household" ? '<label>Favorites mode<select data-editor-field="mode">'+options([["inherit","Inherit household"],["extend","Household + additional channels"],["custom","Custom list"]],this._editMode)+'</select></label>':""}
        <div class="columns"><div><h3>Browse channels</h3><select aria-label="Collection" data-editor-field="group">${options([["favorites","Channels DVR favorites"],["all","All visible channels"],...groups.map(g=>[g.id,g.name])],this._editGroup)}</select><input data-editor-field="search" placeholder="Search name, number, call sign or source" value="${esc(this._editSearch)}">
        ${group?.dynamic ? '<p class="notice">Dynamic collection: only explicit members shown; DVR category rules are not expanded.</p>':""}
        ${group?.unresolved ? '<p class="notice">'+group.unresolved+' unavailable or ambiguous members omitted.</p>':""}
        <div class="line">${btn("Import displayed","editor-import","",this._editMode==="inherit" && this._editTarget!=="household")}<span class="notice">${results.length} matching</span></div>
        <div class="scroll">${results.map(c=>'<div class="row">'+(c.logo?'<img loading="lazy" src="'+esc(c.logo)+'" alt="">':"")+'<span>'+esc(c.name)+' · '+esc(c.number)+'<small>'+esc([c.call_sign,c.source].filter(Boolean).join(" · "))+'</small></span>'+btn(chosen.has(c.number)?"Added":"Add","editor-add",c.number,chosen.has(c.number)||(this._editTarget!=="household"&&this._editMode==="inherit"))+(e.voice_enabled?btn("Voice","editor-voice-pick",c.number):"")+'</div>').join("")}</div></div>
        <div><h3>${this._editTarget==="household"?"Household favorites":this._editMode==="extend"?"Additional room favorites":this._editMode==="inherit"?"Stored custom favorites":"Custom room favorites"} (${this._editDraft.length}/100)</h3>${this._editTarget!=="household" && this._editMode!=="custom" ? '<details open><summary>Inherited household favorites ('+e.household_favorites.length+')</summary>'+e.household_favorites.map(c=>'<div>'+esc(c.name)+' · '+esc(c.number)+'</div>').join("")+'</details>':""}<p class="notice">In inherit mode the saved custom list is kept but not displayed.</p><div class="scroll">${this._editDraft.map((c,n)=>'<div class="row"><span>'+esc(c.name)+' · '+esc(c.number)+'</span>'+btn("↑","editor-up",c.number,n===0)+btn("↓","editor-down",c.number,n===this._editDraft.length-1)+btn("×","editor-remove",c.number)+'</div>').join("")}</div>${this._editTarget==="household" && e.voice_enabled ? '<label class="line"><input style="width:auto" type="checkbox" data-auto-voice '+(this._autoVoice?"checked":"")+' > Automatically create Alexa scenes for new household favorites</label>':""}${btn("Save remote favorites","editor-save")}</div></div></div>
        <div class="pane"><h3>Alexa channel scenes — independent</h3>${e.migration_missing?.length ? '<details><summary>Migration diagnostics ('+e.migration_missing.length+' historical identifiers)</summary><p>Existing registry entries are untouched; these mappings were not reconstructed.</p>'+e.migration_missing.map(k=>'<div>'+esc(k)+'</div>').join("")+'</details>':""}<p class="notice">Existing names and room mappings are preserved. Remote favorite changes never remove scenes. New aliases apply to all currently configured rooms.</p>
        ${e.voice_enabled ? '<div class="line"><label>Voice alias<input data-voice-name placeholder="Kansas City CBS"></label><label>Channel number<input data-voice-number placeholder="2.7"></label>'+btn("Add Alexa scene","editor-voice-add")+'</div><div class="scroll">'+e.voice.filter(v=>v.kind==="favorite").map(v=>'<div class="row"><span>'+esc(v.name)+'<small>'+esc(v.room_channels.map(([r,n])=>r+": "+n).join(" · "))+'</small></span>'+btn("Remove","editor-voice-remove",v.key)+'</div>').join("")+'</div>':'<p>Enable scene publishing in Household configuration to manage voice channels.</p>'}
        </div>
      </div>`;
    if (restoreFocus) {
      const input = this.shadowRoot.querySelector("[data-editor-field=search]");
      input?.focus(); if (cursor !== null) input?.setSelectionRange(cursor,cursor);
    }
  }

  _render() {
    if (!this._hass || this._editor) return;
    const room = this._room();
    const powered = room?.is_on === true ? "ON" :
      room?.is_on === false ? "OFF" : "UNKNOWN";
    const quality = room?.power_quality || "unknown";
    const busy = room ? (this._pending.get(room.id) || 0) > 0 : false;
    const isAndroidNoApi = room?.type === "android_tv" && !room.android_api_configured;
    const isExternalAndroid = room?.type === "android_tv";
    const state = room && this._hass.states[room.streamer_media];
    const sources = Array.isArray(state?.attributes?.source_list)
      ? state.attributes.source_list.filter((name) => typeof name === "string")
      : [];
    // Native <select> popups were destroyed by HA's frequent panel rerenders,
    // making long app lists impossible to scroll or select. Use a persistent
    // scrollable list of regular buttons instead.
    const favoriteButtons = room?.favorites?.map(fav => fav.logo
      ? '<button class="control favorite logo-favorite" data-action="tune" data-value="' + this._escape(fav.number) + '"' + (isAndroidNoApi ? " disabled" : "") + '><img src="' + this._escape(fav.logo) + '" alt="" loading="lazy"><span>' + this._escape(fav.name + " · " + fav.number) + '</span></button>'
      : this._button(fav.name + " · " + fav.number, "tune", fav.number, "favorite", isAndroidNoApi)
    ).join("") || "";
    const keys = [
      ["Back", "back", "dpad-back", "mdi:arrow-u-left-top"],
      ["Up", "up", "dpad-up", "mdi:chevron-up"],
      [isExternalAndroid ? "Android Home" : "Home", "home", "dpad-home", "mdi:home"],
      ["Left", "left", "dpad-left", "mdi:chevron-left"],
      ["Select", "select", "dpad-ok", "mdi:check-circle-outline"],
      ["Right", "right", "dpad-right", "mdi:chevron-right"],
      ["Down", "down", "dpad-down", "mdi:chevron-down"],
    ].map(([label, key, position, icon]) =>
      this._button(label, "key", key, position, false, icon)
    ).join("");
    const numberButtons = ["1","2","3","4","5","6","7","8","9",".","0","⌫"]
      .map((digit) => digit === "⌫"
        ? this._button("⌫", "backspace")
        : this._button(digit, "append", digit)).join("");

    const rooms = this._rooms.map((item) => {
      const status = this._roomStatus(item);
      const icon = this._roomIcon(item);
      return '<button type="button" class="room ' +
        (item.id === this._selected ? "selected" : "") +
        '" data-room="' + this._escape(item.id) +
        '" title="' + this._escape(item.name) + '">' +
        '<span class="room-main">' +
        '<span class="room-icon" aria-hidden="true"><ha-icon icon="' +
        this._escape(icon) + '"></ha-icon></span>' +
        '<span class="room-content">' +
        '<span class="room-heading"><span class="room-name">' +
        this._escape(item.name) + '</span>' +
        '<span class="room-power ' + status.power.toLowerCase() +
        '"><span class="room-dot"></span>' +
        status.power + '</span></span>' +
        '<span class="room-now-viewport" title="' +
        this._escape(status.detail) + '">' +
        '<span class="room-now-text">' +
        this._escape(status.detail) +
        '</span></span></span></span></button>';
    }).join("");

    const channelStatus = room && ["tuning", "error"].includes(room.tune_status)
      ? '<div class="hint" role="status">' + this._escape(room.tune_status === "tuning" ? "Tuning live channel…" : room.tune_detail || "Unable to tune") + "</div>" : "";

    const currentStatus = room ? this._roomStatus(room) : null;
    const platformLabel = room?.type === "apple_tv" ? "Apple TV"
      : room?.type === "integrated_android_tv"
        ? "Built-in Android / Google TV" : "Android / Google TV";
    const featuredApps = [
      { match: /^channels$/i, label: "Channels", brand: "channels" },
      { match: /^netflix$/i, label: "NETFLIX", brand: "netflix" },
      { match: /^(prime video|amazon prime video)$/i, label: "Prime Video", brand: "prime" },
      { match: /^(apple tv\+?|tv)$/i, label: "Apple TV", brand: "apple" },
    ].map(app => ({ ...app, name: room?.type === "apple_tv"
      ? sources.find(name => app.match.test(name.trim()))
      : ({ channels: "Channels", netflix: "Netflix", prime: "Prime Video", apple: "Apple TV" })[app.brand] }))
      .filter(app => app.name);
    const featuredTiles = featuredApps.map(app =>
          '<button type="button" class="app-tile" data-action="app" data-value="' +
          this._escape(app.name) + '" aria-label="Open ' + this._escape(app.name) + '" title="Open ' + this._escape(app.name) + '">' +
          '<span class="app-brand ' + app.brand + '">' +
          this._escape(app.label) + '</span></button>'
        ).join("");
    const appPicker = room?.type === "apple_tv" && sources.length
      ? '<button type="button" class="control app-toggle" data-action="apps-toggle" aria-expanded="' +
        this._appsOpen + '">' + (this._appsOpen ? "Hide" : "Browse") +
        ' installed apps (' + sources.length + ') ' +
        (this._appsOpen ? "▴" : "▾") + '</button>' +
        (this._appsOpen
          ? '<div class="app-list" data-app-list role="group" aria-label="Installed Apple TV apps">' +
            sources.map((name) => this._button(name, "app", name, "app-choice")).join("") +
            '</div>'
          : "")
      : "";
    const playbackState = room && this._tivoPlaybackSensor(room)?.state || state?.state;
    const playing = playbackState === "playing";
    const oldAppScroll = this.shadowRoot.querySelector("[data-app-list]")?.scrollTop || 0;
    const markup = `
      <style>
        :host {
          display:block; min-height:100%; padding:18px; box-sizing:border-box;
          background:var(--primary-background-color); color:var(--primary-text-color);
          font-family:var(--paper-font-body1_-_font-family,system-ui,sans-serif);
        }
        * { box-sizing:border-box; }
        button { font:inherit; color:inherit; cursor:pointer; touch-action:manipulation; }
        button:focus-visible, input:focus-visible {
          outline:3px solid var(--primary-color,#039be5); outline-offset:2px;
        }
        button:disabled { opacity:.42; cursor:not-allowed; }
        header {
          max-width:1120px; margin:0 auto 16px;
          display:flex; justify-content:space-between; align-items:center; gap:12px;
        }
        header h1 { margin:0; font-size:clamp(21px,3vw,27px); font-weight:750; letter-spacing:-.025em; }
        .header-subtitle { margin-top:2px; }
        .muted,.hint { color:var(--secondary-text-color); font-size:13px; }
        .header-actions { display:flex; gap:8px; align-items:center; }
        .header-menu { display:none; padding:8px; }
        .manage-short { display:none; }
        .layout { max-width:1120px; margin:auto; display:grid;
          grid-template-columns:minmax(190px,250px) minmax(0,1fr);
          align-items:start; gap:16px; }
        .card {
          background:var(--card-background-color,var(--ha-card-background,#222));
          border:1px solid var(--divider-color,#8883);
          border-radius:20px; padding:18px;
          box-shadow:var(--ha-card-box-shadow,0 3px 15px #0000000c);
          min-width:0;
        }
        .room-rail { position:sticky; top:16px; max-height:calc(100vh - 112px);
          overflow-y:auto; }
        /* Single: remote first, room list on request. Nested: overview
           first, then rail + remote. Auto: responsive default layout. */
        .layout.mode-single.list-view,
        .layout.mode-single.detail-view,
        .layout.mode-nested.list-view { grid-template-columns:minmax(0,1fr); }
        .layout.mode-single.list-view .remote-stage,
        .layout.mode-nested.list-view .remote-stage { display:none; }
        .layout.mode-single.detail-view .room-rail { display:none; }
        .layout.mode-single.detail-view .mobile-back { display:inline-flex; }
        .layout.mode-single.list-view .room-rail,
        .layout.mode-nested.list-view .room-rail { position:static; max-height:none; }
        .layout.mode-single.list-view .sidebar,
        .layout.mode-nested.list-view .sidebar {
          display:grid;
          grid-template-columns:repeat(auto-fill,minmax(min(100%,210px),1fr));
          /* Equal height on *every* row, including short final rows. */
          grid-auto-rows:146px;
          align-items:stretch;
        }
        .layout.mode-single.list-view .room,
        .layout.mode-nested.list-view .room {
          height:100%; min-height:0; display:flex;
          flex-direction:column; justify-content:center;
          padding:17px;
        }
        .layout.mode-single.list-view .room-icon,
        .layout.mode-nested.list-view .room-icon {
          width:42px; height:42px; border-radius:13px;
        }
        .layout.mode-single.list-view .room-icon ha-icon,
        .layout.mode-nested.list-view .room-icon ha-icon {
          --mdc-icon-size:24px;
        }
        .layout.mode-auto.one-room { grid-template-columns:minmax(0,1fr); }
        .layout.mode-auto.one-room.detail-view .room-rail { display:none; }

        .rail-head { display:flex; align-items:center; justify-content:space-between;
          gap:8px; margin-bottom:12px; padding:0 2px; }
        .rail-head strong { font-size:14px; }
        .rail-head span { font-size:12px; color:var(--secondary-text-color); }
        .sidebar { display:flex; flex-direction:column; gap:8px; }
        .room {
          display:block; width:100%; min-width:0; text-align:left; padding:13px 12px;
          border-radius:13px; border:1px solid var(--divider-color,#8884);
          background:var(--secondary-background-color,#8881);
          transition:background .12s,border-color .12s;
        }
        .room-main { display:flex; align-items:center; gap:12px; min-width:0; }
        .room-icon {
          display:flex; align-items:center; justify-content:center;
          width:34px; height:34px; flex:none; border-radius:10px;
          background:var(--card-background-color,var(--ha-card-background,#8882));
          color:var(--primary-color,#039be5);
          border:1px solid var(--divider-color,#8883);
        }
        .room-icon ha-icon { --mdc-icon-size:20px; }
        .room-content { flex:1; min-width:0; }
        .room:hover { background:var(--primary-background-color); }
        .room.selected { border-color:var(--primary-color,#03a9f4);
          box-shadow:inset 3px 0 0 var(--primary-color,#03a9f4); }
        .room-heading { display:flex; justify-content:space-between;
          align-items:center; min-width:0; gap:7px; }
        .room-name { display:-webkit-box; -webkit-box-orient:vertical;
          -webkit-line-clamp:2; overflow:hidden; font-weight:680;
          min-width:0; overflow-wrap:anywhere; }
        .room-power { display:inline-flex; flex:none; align-items:center; gap:5px;
          font-size:10px; letter-spacing:.05em; font-weight:700;
          color:var(--secondary-text-color); }
        .room-dot { width:8px; height:8px; border-radius:50%; background:currentColor; }
        .room-power.on { color:var(--success-color,#279a59); }
        .room-power.off .room-dot { opacity:.45; }
        .room-now-viewport { display:block; min-width:0; width:100%;
          overflow:hidden; white-space:nowrap; margin-top:5px; line-height:1.45;
          color:var(--secondary-text-color); font-size:12px; }
        .room-now-text { display:inline-block; width:max-content; white-space:nowrap; }
        .room-now-text.scrolling { animation:room-now-ticker 16s ease-in-out infinite; }
        @keyframes room-now-ticker {
          0%,16% { transform:translateX(0); }
          62%,82% { transform:translateX(var(--ticker-travel)); }
          100% { transform:translateX(0); }
        }
        .error { max-width:1120px; margin:0 auto 12px; border-left:3px solid
          var(--error-color,#e53935); padding:12px; border-radius:8px;
          background:var(--secondary-background-color); font-weight:600; }
        .remote-stage { width:100%; }
        .room-topbar { display:flex; align-items:center; justify-content:space-between;
          flex-wrap:wrap; gap:10px; margin-bottom:14px; }
        .room-topbar h2 { font-size:22px; margin:0 0 3px; letter-spacing:-.02em; }
        .power-pill { border:1px solid var(--divider-color,#8885); border-radius:99px;
          padding:7px 11px; font-size:12px; font-weight:750; letter-spacing:.03em; }
        .power-pill.on { color:var(--success-color,#279a59); }
        .section-label { font-size:14px; font-weight:720; letter-spacing:.01em; margin:21px 0 9px; }
        .playback-card { display:flex; align-items:center; gap:13px; min-width:0;
          border:1px solid var(--divider-color,#8884); border-radius:16px;
          background:var(--secondary-background-color,#8881); padding:15px; }
        .playback-icon { display:grid; place-items:center; flex:none; width:43px; height:43px;
          border-radius:50%; background:var(--primary-color,#039be5); color:white;
          font-size:17px; }
        .playback-info { min-width:0; flex:1; }
        .playback-info strong { display:block; font-size:14px; margin-bottom:4px; }
        .playback-title { font-size:13px; color:var(--secondary-text-color);
          overflow-wrap:anywhere; line-height:1.45; }
        .control {
          min-height:46px; padding:12px 10px; border:1px solid var(--divider-color,#8885);
          border-radius:13px; background:var(--secondary-background-color,#8881);
          color:var(--primary-text-color); font-weight:650;
          transition:filter .12s,transform .09s;
        }
        .control:active,.app-tile:active { filter:brightness(.97); transform:scale(.985); }
        .control.primary { background:var(--primary-color,#039be5); color:white;
          border-color:var(--primary-color,#039be5); }
        .control.poweroff { border-color:var(--divider-color,#8885); }
        .power-grid,.transport,.utility-grid,.advanced-actions,.watch-grid { display:grid; gap:10px; }
        .power-grid { grid-template-columns:repeat(2,minmax(0,1fr)); margin-top:13px; }
        .power-grid .control { min-height:59px; }
        .transport { grid-template-columns:repeat(4,minmax(0,1fr)); }
        .transport .control { min-height:60px; font-size:24px; font-weight:500; }
        .level-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr));
          gap:12px; margin-top:12px; }
        .level-col { min-width:0; }
        .level-label { margin-bottom:6px; font-size:12px; font-weight:700;
          color:var(--secondary-text-color); }
        .level-stack { display:grid; gap:8px; }
        .level-stack .control { min-height:59px; text-align:left; padding-left:17px; }
        .utility-grid,.advanced-actions { grid-template-columns:repeat(2,minmax(0,1fr)); margin-top:12px; }
        .advanced-actions { grid-template-columns:1fr; }
        .utility-grid .control { min-height:54px; }
        .watch-grid { grid-template-columns:repeat(2,minmax(0,1fr)); margin-top:12px; }
        .watch-grid .control { min-height:52px; }
        .app-tiles { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px; }
        .app-tile { display:flex; min-height:105px; padding:13px; min-width:0;
          flex-direction:column; align-items:center; justify-content:center; gap:12px;
          border:1px solid var(--divider-color,#8885); border-radius:16px;
          background:var(--secondary-background-color,#8881);
          transition:filter .12s,transform .09s; }
        .app-tile .app-brand { font-size:19px; font-weight:850; letter-spacing:-.045em; }
        .app-brand.netflix { color:#e50914; text-transform:uppercase; font-size:16px; }
        .app-brand.prime { color:#02a8e6; }
        .app-caption { font-size:13px; font-weight:680; }
        .open-channels { width:100%; min-height:64px; }
        .app-toggle { display:block; width:100%; text-align:left; margin-top:9px; }
        .app-list { margin-top:7px; max-height:235px; overflow:auto; display:grid; gap:6px;
          border:1px solid var(--divider-color,#8884); border-radius:13px; padding:7px; }
        .app-choice { min-height:40px; text-align:left; font-weight:500; }
        .favorites { display:grid; grid-template-columns:repeat(auto-fill,minmax(132px,1fr)); gap:8px; }
        .favorite { text-align:left; font-size:13px; line-height:1.3; overflow-wrap:anywhere; }
        .advanced-actions .control { min-height:48px; }
        .advanced-panel { background:var(--secondary-background-color,#8881);
          border:1px solid var(--divider-color,#8884); border-radius:15px;
          padding:14px; margin-top:12px; }
        .advanced-grid { display:grid; grid-template-columns:minmax(0,1fr) minmax(180px,255px);
          gap:16px; }
        .navigation { display:grid; grid-template-columns:repeat(3,minmax(0,1fr));
          grid-template-areas:". up ." "left ok right" ". down ." "back . home";
          gap:7px; max-width:312px; margin:auto; }
        .navigation .control { min-height:54px; }
        .dpad-up { grid-area:up; } .dpad-left { grid-area:left; }
        .dpad-ok { grid-area:ok; border-radius:50%; }
        .dpad-right { grid-area:right; } .dpad-down { grid-area:down; }
        .dpad-back { grid-area:back; } .dpad-home { grid-area:home; }
        .android-home-row { text-align:center; margin-top:9px; }
        .android-home-row .control { font-size:13px; }
        .field { width:100%; padding:10px; margin:0 0 8px; border-radius:10px;
          background:var(--primary-background-color); border:1px solid var(--divider-color,#8886);
          color:inherit; font:inherit; }
        .number-grid { display:grid; grid-template-columns:repeat(3,1fr); gap:6px; }
        .number-grid .control { min-height:44px; }
        .number-actions { display:grid; grid-template-columns:1fr 1fr; gap:7px; margin-top:8px; }
        .hint { margin-top:9px; line-height:1.5; }
        .mobile-back { display:none; }
        .mobile-room-button { display:none; }
        .empty { text-align:center; padding:28px; }

        @media (max-width:780px) {
          :host { padding:10px; }
          header { margin-bottom:12px; }
          header h1 { font-size:22px; }
          .header-menu { display:inline-flex; min-width:43px; min-height:43px; align-items:center; justify-content:center; }
          .header-brand { flex:1; min-width:0; }
          .header-subtitle { display:none; }
          .manage-rooms { min-height:43px; }
          .manage-long { display:none; }
          .manage-short { display:inline; }
          .layout { display:block; }
          .layout.mobile-list .remote-stage { display:none; }
          .layout.mobile-detail .room-rail { display:none; }
          .layout.mode-auto.one-room.mobile-detail .room-rail { display:none; }
          .layout.mode-single.list-view .sidebar,
          .layout.mode-nested.list-view .sidebar {
            display:flex; flex-direction:column; gap:9px;
          }
          .layout.mode-single.list-view .room,
          .layout.mode-nested.list-view .room {
            height:auto; min-height:90px; padding:13px 12px;
          }
          .room-rail { position:static; max-height:none; overflow:visible; }
          .rail-head { margin-bottom:10px; }
          .room { min-height:70px; }
          .card { padding:14px; border-radius:17px; }
          .mobile-back { display:inline-flex; align-items:center;
            min-height:39px; margin-bottom:12px; }
          .mobile-room-button { display:block; }
          .remote-stage { padding:14px; }
          .room-topbar h2 { font-size:20px; }
          .transport .control { min-height:61px; padding:9px 3px; }
          .app-tile { min-height:100px; }
          .advanced-grid { grid-template-columns:1fr; }
          .advanced-actions { grid-template-columns:repeat(2,minmax(0,1fr)); }
          .navigation { max-width:280px; }
          .level-stack .control { padding-left:13px; }
        }
        @media (max-width:350px) {
          .room-topbar { align-items:start; }
          .app-tiles { grid-template-columns:1fr 1fr; }
          .level-grid { gap:7px; }
          .control { padding:10px 6px; }
        }
        @media (prefers-reduced-motion:reduce) {
          .room-now-text.scrolling { animation:none; }
          .control,.app-tile { transition:none; }
        }
        /* Compact, consistent touch targets. Native click preserves scroll gestures. */
        .control { min-height:44px; padding:8px; }
        .control ha-icon { --mdc-icon-size:22px; color:var(--primary-color,#039be5); margin-right:6px; }
        .control.primary ha-icon { color:white; }
        .power-grid,.transport,.utility-grid,.watch-grid,.app-tiles,.level-grid { gap:8px; }
        .power-grid .control,.level-stack .control,.utility-grid .control { min-height:46px; }
        .transport .control { min-height:44px; padding:6px; }
        .level-stack .control { padding-left:10px; }
        .app-tiles { grid-template-columns:repeat(3,minmax(0,1fr)); }
        .app-tile { min-height:52px; padding:6px; }
        .app-tile .app-brand { font-size:clamp(12px,3.6vw,16px); text-align:center; overflow-wrap:anywhere; }
        .app-brand.apple { color:var(--primary-text-color); }
        .section-label { margin:16px 0 8px; }
        .navigation { grid-template-areas:"back up home" "left ok right" "guide down live"; max-width:none; gap:8px; }
        .navigation .control { min-height:52px; display:flex; flex-direction:column; align-items:center; justify-content:center; font-size:12px; gap:2px; padding:4px; border-radius:13px; }
        .navigation .control ha-icon { margin:0; }
        .dpad-guide { grid-area:guide; } .dpad-live { grid-area:live; }
        .advanced-grid { grid-template-columns:minmax(0,1fr); }
        .layout.mode-auto.list-view .sidebar { grid-auto-rows:146px; }
        @media (max-width:780px) {
          :host { padding:12px; padding-top:calc(12px + env(safe-area-inset-top, 0px)); padding-bottom:calc(12px + env(safe-area-inset-bottom, 0px)); }
          .remote-stage { padding:12px; }
          .layout.mode-single.list-view .room,.layout.mode-nested.list-view .room { height:96px; min-height:96px; }
        }
        /* a25: keep the daily controls compact at every viewport width. */
        .room-topbar { flex-wrap:nowrap; gap:8px; margin-bottom:5px; }
        .room-heading-compact { flex:1; min-width:0; }
        .room-heading-compact h2 { overflow-wrap:anywhere; }
        .power-grid { flex:none; margin:0; gap:5px; }
        .power-grid .control { min-height:44px; padding:5px 8px; font-size:11px; white-space:nowrap; }
        .power-grid .control ha-icon { --mdc-icon-size:16px; margin-right:3px; }
        .compact-status { display:flex; align-items:center; gap:8px; min-height:22px; }
        .compact-detail { min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; font-size:12px; color:var(--secondary-text-color); }
        .app-tiles { grid-template-columns:repeat(4,minmax(0,1fr)); gap:5px; }
        .app-tile { min-height:52px; padding:4px 2px; border-radius:12px; }
        .app-tile .app-brand { font-size:clamp(9px,2.7vw,15px); letter-spacing:-.035em; white-space:nowrap; overflow-wrap:normal; }
        .app-brand.channels { color:var(--primary-color,#9463dc); }
        .transport { grid-template-columns:1fr 2fr 1fr; }
        .favorites { grid-template-columns:repeat(auto-fill,minmax(110px,1fr)); }
        .favorite { min-height:48px; text-align:center; padding:5px; font-size:12px; }
        .logo-favorite { display:flex; align-items:center; justify-content:center; flex-direction:column; gap:3px; min-height:68px; }
        .logo-favorite img { width:72px; max-width:100%; height:34px; object-fit:contain; }
        @media (max-width:780px) {
          .favorites { grid-template-columns:repeat(3,minmax(0,1fr)); }
          .mobile-back { margin-bottom:7px; }
          .section-label { margin:12px 0 6px; }
        }
      </style>
      <header>
        <button type="button" class="control header-menu" data-action="menu"
          aria-label="Open Home Assistant navigation" title="Home Assistant menu">☰</button>
        <div class="header-brand">
          <h1>CHaRM</h1>
          <div class="muted header-subtitle">Channels · whole-home remote</div>
        </div>
        <div class="header-actions">
          <button type="button" class="control" data-action="editor-open" aria-label="Edit channel favorites">★</button>
          <button type="button" class="control manage-rooms" data-action="settings"
            aria-label="Manage CHaRM configuration" title="Configure CHaRM rooms">
            <span class="manage-long">Configure rooms</span>
            <span class="manage-short">Setup</span> ⚙
          </button>
        </div>
      </header>
      ${this._roomReadFailureAt !== null && Date.now() - this._roomReadFailureAt >= 5000 ? '<div class="hint" role="status">Reconnecting to Home Assistant…</div>' : ""}
      ${this._error ? '<div class="error" role="alert">' + this._escape(this._error) + '</div>' : ""}
      <div class="layout ${this._mobileView === "rooms" ? "mobile-list list-view" : "mobile-detail detail-view"} mode-${this._household?.interface_mode || "auto"} ${this._rooms.length <= 1 ? "one-room" : ""}">
        <aside class="room-rail card" aria-label="Televisions">
          <div class="rail-head"><strong>Televisions</strong>
            <span>${this._rooms.length} rooms</span></div>
          <nav class="sidebar" aria-label="Select a television">
            ${rooms || '<div class="hint">No rooms yet. Add your first TV in Setup.</div>'}
          </nav>
        </aside>
        <section class="remote-stage card" aria-label="Selected TV controls">
          ${!room ? '<div class="empty"><h2>No rooms yet</h2><p>Add a TV from CHaRM configuration.</p></div>' : `
            <button type="button" class="control mobile-back" data-action="rooms-back"
              aria-label="Back to list of televisions">← All rooms</button>
            <div class="room-topbar">
              <div class="room-heading-compact">
                <h2>${this._escape(room.name)}</h2>
                <div class="muted">${this._escape(platformLabel)}</div>
              </div>
              <div class="power-grid" role="group" aria-label="TV power controls">
                ${this._button("ON","power_on","","primary",busy,"mdi:power")}
                ${this._button("OFF","power_off","","poweroff",busy,"mdi:power")}
              </div>
            </div>
            <div class="compact-status" title="Power quality: ${this._escape(quality)}">
              <span class="room-power ${powered.toLowerCase()}"><span class="room-dot"></span>TV ${powered}</span>
              ${powered !== "OFF" ? '<span class="compact-detail">' + this._escape(currentStatus.detail) + '</span>' : ""}
            </div>

            <h3 class="section-label">Apps</h3>
            ${featuredTiles ? '<div class="app-tiles">' + featuredTiles + '</div>' :
              '<p class="muted">Browse available apps below.</p>'}
            ${appPicker}
            ${room.type === "apple_tv" && !sources.length ? '<p class="hint">No app list was supplied by the Apple TV integration.</p>' : ""}

            <h3 class="section-label">Playback</h3>
            <div class="transport" role="group" aria-label="Playback transport controls">
              ${this._button("◀◀","key","skip_backward","transport-back")}
              <button type="button" class="control transport-toggle" data-action="key" data-value="play_pause" aria-label="${playing ? "Pause" : "Play / Pause"}" title="Play / Pause">${playing ? "Ⅱ" : "▶"}</button>
              ${this._button("▶▶","key","skip_forward","transport-forward")}
            </div>
            <div class="level-grid">
              <div class="level-col">
                <div class="level-label">VOLUME</div>
                <div class="level-stack" role="group" aria-label="Volume controls">
                  ${this._button("VOL +","volume_up","", "", false, "mdi:volume-plus")}
                  ${this._button("VOL −","volume_down","", "", false, "mdi:volume-minus")}
                </div>
              </div>
              <div class="level-col">
                <div class="level-label">CHANNEL</div>
                <div class="level-stack" role="group" aria-label="Channel controls">
                  ${this._button("CH +","key","channel_up", "", false, "mdi:chevron-up-box-outline")}
                  ${this._button("CH −","key","channel_down", "", false, "mdi:chevron-down-box-outline")}
                </div>
              </div>
            </div>
            <div class="utility-grid">
              ${this._button("Mute","mute","","",false,"mdi:volume-mute")}
              ${this._button("Guide","guide","","",busy||isAndroidNoApi,"mdi:television-guide")}
            </div>
            <h3 class="section-label">Navigation</h3>
            <div class="navigation" role="group" aria-label="Directional navigation">
              ${keys}
              ${this._button("Channels Home","channels_home","","dpad-guide",busy||isAndroidNoApi,"mdi:home-outline")}
              ${this._button("Watch Live","watch","","dpad-live",isAndroidNoApi||!(room.last_channel||room.default_channel),"mdi:television-play")}
            </div>

            <h3 class="section-label">Favorite channels</h3>
            ${favoriteButtons ? '<div class="favorites">' + favoriteButtons + '</div>' :
              '<p class="hint">Use ★ to choose favorites from your DVR lineup.</p>'}
            ${isAndroidNoApi ? '<p class="hint">Android live tuning and Guide need the Channels client IP in room settings.</p>' : ""}
            ${channelStatus}

            <div class="advanced-actions">
              <button type="button" class="control" data-action="advanced-toggle"
                aria-expanded="${this._advancedOpen}">${this._advancedOpen ? "▴ Hide" : "▦ Show"} numeric keypad</button>
              <button type="button" class="control mobile-room-button"
                data-action="rooms-back">▦  Select room</button>
            </div>
            ${this._advancedOpen ? `
              <div class="advanced-panel">
                <div class="advanced-grid">
                  <div>
                    <h3 class="section-label">Numeric keypad</h3>
                    <input class="field" data-channel-input aria-label="Channel number"
                      inputmode="decimal" placeholder="2.1 or 6073"
                      value="${this._escape(this._digits)}">
                    <div class="number-grid">${numberButtons}</div>
                    <div class="number-actions">
                      ${this._button("Clear","clear")}
                      ${this._button("Tune LIVE","tune","","primary",isAndroidNoApi)}
                    </div>
                    <div class="hint">${room.type === "apple_tv"
                      ? "Enter the full channel number and press Tune LIVE or Enter."
                      : "Short OTA numbers can auto-tune as .1; longer numbers need Tune LIVE or Enter."}
                      Live channels only; no recording playback.</div>
                  </div>
                </div>
              </div>` : ""}
          `}
        </section>
      </div>
    `;
    if (markup === this._lastMarkup || this._interacting) return;
    this._lastMarkup = markup;
    this.shadowRoot.innerHTML = markup;
    const appList = this.shadowRoot.querySelector("[data-app-list]");
    if (appList) appList.scrollTop = oldAppScroll;
    this._setupStatusTickers();
  }
}
customElements.define("charm-house-panel", CharmHousePanel);
