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
    this.shadowRoot.addEventListener("click", (event) => this._click(event));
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
    if (this.isConnected && !this.shadowRoot.querySelector("[data-channel-input]:focus")) {
      this._render();
    }
  }

  set narrow(value) { this._narrow = Boolean(value); }
  set panel(value) { this._panel = value; }

  connectedCallback() {
    this._render();
    this._loadRooms();
    this._timer = setInterval(() => this._loadRooms(), 3000);
  }

  disconnectedCallback() {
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
    if (!this._hass || this._loading) return;
    this._loading = true;
    try {
      const result = await this._hass.callWS({ type: "charm/rooms" });
      this._rooms = result.rooms || [];
      if (!this._rooms.some((room) => room.id === this._selected)) {
        this._selected = this._rooms[0]?.id || "";
        this._digits = "";
      }
      // Preserve command failures so polling does not immediately hide them.
      if (this._error.startsWith("Unable to read CHaRM rooms: ")) this._error = "";
    } catch (error) {
      this._error = "Unable to read CHaRM rooms: " + (error.message || error);
    } finally {
      this._loading = false;
      // Don't drop keyboard focus while a user types a channel number.
      if (!this.shadowRoot.querySelector("[data-channel-input]:focus")) this._render();
    }
  }

  _room() {
    return this._rooms.find((room) => room.id === this._selected);
  }

  _button(label, action, value = "", extraClass = "", disabled = false) {
    return '<button type="button" class="control ' + extraClass +
      '" data-action="' + this._escape(action) +
      '" data-value="' + this._escape(value) +
      '"' + (disabled ? " disabled" : "") + ">" + this._escape(label) + "</button>";
  }

  async _send(action, values = {}) {
    const room = this._room();
    if (!room) return;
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
        this._error = room.name + ": " + (error.message || String(error));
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
      this._appsOpen = false;
      this._digits = "";
      this._error = "";
      this._render();
      return;
    }
    const action = button.dataset.action;
    const value = button.dataset.value;
    if (!action) return;
    if (action === "append") {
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
    if (event.target.dataset.appSelect !== undefined) {
      const app = event.target.value;
      if (app) this._send("launch_app", { app });
      event.target.selectedIndex = 0;
    }
  }

  _input(event) {
    if (event.target.dataset.channelInput !== undefined) {
      this._digits = event.target.value.trim();
      this._scheduleKeypadTune();
    }
  }

  _render() {
    if (!this._hass) return;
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
    const favoriteButtons = room?.favorites?.map(
      (fav) => this._button(fav.name + " · " + fav.number, "tune", fav.number, "favorite", isAndroidNoApi)
    ).join("") || "";
    const keys = [
      ["↑", "up", "dpad-up"], ["←", "left", "dpad-left"],
      ["OK", "select", "dpad-ok"], ["→", "right", "dpad-right"],
      ["↓", "down", "dpad-down"], ["Back", "back", "dpad-back"],
      [isExternalAndroid ? "CH Home" : "Home", isExternalAndroid ? "channels_home" : "home", "dpad-home"],
    ].map(([label, key, position]) => (
      key === "channels_home"
        ? this._button(label, "channels_home", "", position, isAndroidNoApi)
        : this._button(label, "key", key, position)
    )).join("");

    const numberButtons = ["1","2","3","4","5","6","7","8","9",".","0","⌫"]
      .map((digit) => digit === "⌫"
        ? this._button("⌫", "backspace")
        : this._button(digit, "append", digit)).join("");

    const rooms = this._rooms.map((item) =>
      '<button type="button" class="room ' +
      (item.id === this._selected ? "selected" : "") +
      '" data-room="' + this._escape(item.id) + '">' +
      this._escape(item.name) + '</button>'
    ).join("");

    const channelStatus = room && room.tune_status !== "idle"
      ? '<div class="hint">' + this._escape(room.tune_detail || room.tune_status) + "</div>" : "";

    const oldAppScroll = this.shadowRoot.querySelector("[data-app-list]")?.scrollTop || 0;
    this.shadowRoot.innerHTML = `
      <style>
        :host { display:block; min-height:100%; box-sizing:border-box; padding:16px;
          color:var(--primary-text-color); background:var(--primary-background-color);
          font-family:var(--paper-font-body1_-_font-family,system-ui,sans-serif); }
        * { box-sizing:border-box; }
        header { display:grid; grid-template-columns:minmax(0,1fr) auto;
          gap:12px; align-items:center; margin-bottom:16px; }
        .header-brand { min-width:0; }
        .header-actions { display:flex; justify-content:flex-end; align-items:center; gap:8px; }
        .header-menu { display:none; align-items:center; justify-content:center; }
        .manage-rooms { white-space:nowrap; }
        .manage-short { display:none; }
        header h1 { margin:0; font-size:22px; }
        .muted, .hint { color:var(--secondary-text-color); font-size:13px; }
        .layout { display:grid; grid-template-columns:minmax(160px,230px) minmax(0,1fr);
          gap:18px; max-width:1100px; margin:0 auto; }
        .card { background:var(--card-background-color,var(--ha-card-background,#222));
          padding:16px; border-radius:16px; box-shadow:var(--ha-card-box-shadow,0 1px 4px #0002); }
        .sidebar { display:flex; flex-direction:column; gap:8px; }
        button { font:inherit; cursor:pointer; }
        button:focus-visible, input:focus-visible, select:focus-visible {
          outline:2px solid var(--primary-color,#03a9f4); outline-offset:2px; }
        button:disabled { opacity:.45; cursor:not-allowed; }
        .room { text-align:left; border:1px solid var(--divider-color,#5554);
          background:transparent; color:inherit; border-radius:10px; padding:12px; }
        .room.selected { border-color:var(--primary-color); background:var(--secondary-background-color); font-weight:700; }
        .topbar { display:flex; justify-content:space-between; flex-wrap:wrap; align-items:center; gap:12px; }
        .status { font-size:14px; padding:7px 11px; border:1px solid var(--divider-color);
          border-radius:20px; }
        .control { padding:12px 9px; min-height:42px; color:var(--primary-text-color);
          background:var(--secondary-background-color,#454545); border:1px solid var(--divider-color,#8885);
          border-radius:10px; font-weight:600; }
        .control:active { filter:brightness(1.15); }
        .control.primary { color:#fff; background:var(--primary-color,#03a9f4); }
        .control.poweroff { border-color:#c55; }
        .actions, .transport, .navigation, .number-grid, .favorites { display:grid; gap:8px; }
        .actions { grid-template-columns:repeat(4,minmax(0,1fr)); margin:14px 0; }
        .transport { grid-template-columns:repeat(6,minmax(0,1fr)); margin:14px 0; }
        .navigation {
          grid-template-columns:repeat(3,minmax(0,1fr));
          grid-template-areas:
            ". up ."
            "left ok right"
            ". down ."
            "back . home";
          max-width:306px;
          margin:12px auto 18px;
          gap:8px;
        }
        .navigation .control { min-height:60px; font-size:18px; }
        .navigation .dpad-up { grid-area:up; }
        .navigation .dpad-left { grid-area:left; }
        .navigation .dpad-ok { grid-area:ok; border-radius:50%; font-size:15px; font-weight:700; }
        .navigation .dpad-right { grid-area:right; }
        .navigation .dpad-down { grid-area:down; }
        .navigation .dpad-back { grid-area:back; font-size:14px; min-height:42px; }
        .navigation .dpad-home { grid-area:home; font-size:14px; min-height:42px; }
        .android-home-row { display:flex; justify-content:center; margin:-6px 0 12px; }
        .android-home-row button { min-height:36px; font-size:13px; }
        .favorites { grid-template-columns:repeat(auto-fit,minmax(115px,1fr)); }
        .number-grid { grid-template-columns:repeat(3,minmax(0,1fr)); max-width:260px; }
        .cols { display:grid; grid-template-columns:minmax(0,1fr) minmax(245px,280px); gap:16px; }
        .control.favorite { text-align:left; }
        .app-toggle { width:100%; text-align:left; }
        .app-list { display:grid; gap:5px; max-height:230px; overflow-y:auto;
          overscroll-behavior:contain; border:1px solid var(--divider-color,#8885);
          border-radius:10px; padding:6px; margin-bottom:10px; }
        .app-choice { text-align:left; min-height:38px; padding:8px 12px; font-weight:500; }
        h2 { font-size:16px; margin:18px 0 8px; }
        .field { width:100%; padding:11px; margin-bottom:8px; border:1px solid var(--divider-color);
          border-radius:8px; background:var(--primary-background-color); color:inherit; }
        .error { color:var(--error-color,#e53935); margin:10px 0; font-weight:600; }
        .empty { text-align:center; padding:30px; }
        @media(max-width:780px) {
          :host { padding:10px; }
          header { grid-template-columns:44px minmax(0,1fr) auto; gap:8px;
            margin-bottom:12px; }
          header .header-menu { display:flex; width:44px; height:44px;
            padding:0; font-size:23px; line-height:1; }
          header .header-brand h1 { font-size:20px; }
          header .header-subtitle { display:none; }
          header .manage-rooms { min-height:44px; padding:10px 11px; }
          header .manage-long { display:none; }
          header .manage-short { display:inline; }
          .layout { display:block; }
          .sidebar { flex-direction:row; flex-wrap:wrap; margin-bottom:12px; }
          .room { flex:1 1 120px; }
          .cols { grid-template-columns:1fr; }
          .actions { grid-template-columns:repeat(2,minmax(0,1fr)); }
          .transport { grid-template-columns:repeat(3,minmax(0,1fr)); }
        }
      </style>
      <header>
        <button type="button" class="control header-menu" data-action="menu"
          aria-label="Open Home Assistant navigation to reach Overview"
          title="Open Home Assistant menu">☰</button>
        <div class="header-brand"><h1>CHaRM</h1>
          <div class="muted header-subtitle">Channels Home Automation Remote Manager · alpha</div>
        </div>
        <div class="header-actions">
          <button type="button" class="control manage-rooms" data-action="settings"
            aria-label="Manage CHaRM rooms" title="Manage CHaRM rooms">
            <span class="manage-long">Manage rooms</span>
            <span class="manage-short">Rooms</span>
            <span aria-hidden="true"> ⚙</span>
          </button>
        </div>
      </header>
      <div class="layout">
        <aside class="card sidebar" aria-label="TV rooms">
          ${rooms || '<div class="hint">Add a room from Settings → Devices & services.</div>'}
        </aside>
        <section class="card">
          ${this._error ? '<div class="error" role="alert">' + this._escape(this._error) + '</div>' : ""}
          ${!room ? '<div class="empty"><h2>No rooms yet</h2><p>Add your first Apple TV or Android TV through the CHaRM integration.</p></div>' : `
            <div class="topbar">
              <div><h1>${this._escape(room.name)}</h1>
                <div class="muted">${room.type === "apple_tv" ? "Apple TV" :
                    room.type === "integrated_android_tv" ? "Built-in Android / Google TV" : "Android TV"}</div></div>
              <div class="status" aria-label="TV power state">TV ${powered} · ${this._escape(quality)}</div>
            </div>
            <div class="actions">
              ${this._button("TV ON","power_on","","primary",busy)}
              ${this._button("TV OFF","power_off","","poweroff",busy)}
              ${this._button("Watch LIVE","watch","","primary",isAndroidNoApi||!(room.last_channel||room.default_channel))}
              ${this._button("Guide","guide","","",busy||isAndroidNoApi)}
            </div>
            <div class="cols">
              <div>
                <h2>Remote</h2>
                <div class="navigation">${keys}</div>
                ${isExternalAndroid ? `<div class="android-home-row">
                  ${this._button("○ Android Home", "key", "home")}
                </div>
                <p class="hint">CH Home opens Channels Library (like the remapped TiVo button).
                  ○ Android Home opens the TiVo system launcher.</p>` : ""}
                <div class="transport">
                  ${this._button("⏮","key","skip_backward")}
                  ${this._button("▶","key","play")}
                  ${this._button("Ⅱ","key","pause")}
                  ${this._button("⏭","key","skip_forward")}
                  ${this._button("CH +","key","channel_up")}
                  ${this._button("CH −","key","channel_down")}
                </div>
                <div class="actions">
                  ${this._button("Vol +","volume_up")}
                  ${this._button("Vol −","volume_down")}
                  ${this._button("Mute","mute")}
                  ${this._button("Play/Pause","key","play_pause")}
                </div>
                ${room.type !== "apple_tv"
                  ? '<h2>TV apps</h2>' +
                    this._button("Open Channels", "app", "Channels") +
                    '<p class="hint">If app launching fails, configure a separate Android Debug Bridge launcher in CHaRM room options.</p>'
                  : sources.length
                    ? `<h2>Apps</h2>
                       <button type="button" class="control app-toggle" data-action="apps-toggle"
                         aria-expanded="${this._appsOpen}">${this._appsOpen ? "Hide" : "Choose"} installed apps
                         (${sources.length}) ${this._appsOpen ? "▴" : "▾"}</button>
                       ${this._appsOpen ? `<div class="app-list" data-app-list role="group"
                         aria-label="Installed Apple TV apps">${sources.map(name =>
                           this._button(name, "app", name, "app-choice")).join("")}</div>` : ""}`
                    : '<h2>Apps</h2><p class="hint">The Apple TV has not supplied its installed-app list yet.</p>'}
                <h2>Favorite channels</h2>
                ${favoriteButtons ? '<div class="favorites">' + favoriteButtons + '</div>' :
                  '<p class="hint">Add favorites in the room’s CHaRM integration options as Name|number.</p>'}
                ${isAndroidNoApi ? '<p class="hint">For Android live tuning and Guide, set the Android Channels client IP in room options.</p>' : ""}
                ${channelStatus}
              </div>
              <div>
                <h2>Numeric channel keypad</h2>
                <input class="field" data-channel-input aria-label="Channel number"
                  inputmode="decimal" placeholder="2.1 or 6073" value="${this._escape(this._digits)}">
                <div class="number-grid">${numberButtons}</div>
                <div class="actions" style="grid-template-columns:1fr 1fr">
                  ${this._button("Clear","clear")}
                  ${this._button("Tune LIVE","tune","","primary",isAndroidNoApi)}
                </div>
                <div class="hint">${room.type === "apple_tv"
                  ? "Apple TV: enter the full Channels number (such as 2.1 or 6073), then press Tune LIVE or Enter."
                  : "Android: typing a 1–2 digit OTA number (such as 32) tunes 32.1 after 3 seconds unless 32 is an exact favorite. Longer channels need Tune LIVE or Enter."}
                  Tuning always requests live playback, never a recording.</div>
              </div>
            </div>
          `}
        </section>
      </div>
    `;
    const appList = this.shadowRoot.querySelector("[data-app-list]");
    if (appList) appList.scrollTop = oldAppScroll;
  }
}
customElements.define("charm-house-panel", CharmHousePanel);
