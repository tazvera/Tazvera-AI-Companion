"""Desktop companion shell — one window, permission-gated device commands only.

This is not OS control. The page polls approved commands and performs only the
fixed actions in device_actions: open a local page, set the face state, say
text (via the local voice endpoint), focus the message box, or show a local
browser notification after the person allows it.
"""

DESKTOP_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Tazvera Desktop</title>
<style>
  :root {
    color-scheme: dark;
    --bg: #07130f;
    --panel: #0d1d16;
    --panel-raised: #132a20;
    --line: #28513d;
    --text: #f2f7f3;
    --dim: #a8bdb0;
    --accent: #65e6a0;
    --warning: #f2a36b;
    --shell-gutter: clamp(12px, 2vw, 24px);
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width:100%; min-width:0; height:100%; min-height:0; background: var(--bg); color: var(--text);
    font-family: system-ui, "Segoe UI", sans-serif; }
  html { color-scheme: dark; }
  body { overflow:hidden; }
  body { display: flex; flex-direction: column; }
  header {
    display: flex; align-items: center; justify-content: space-between;
    padding: 12px var(--shell-gutter); border-bottom: 1px solid var(--line);
    background: rgba(13,29,22,.96); gap:16px;
  }
  header h1 { font-size: 14px; font-weight: 600; color: var(--accent);
    letter-spacing: .04em; }
  header .meta { font-size: 12px; color: var(--dim); display:flex; align-items:center; gap:8px; text-align:right; }
  #status {
    font-size: 12px; color: var(--dim); padding: 8px var(--shell-gutter);
    border-bottom: 1px solid var(--line); min-height: 34px; background:var(--panel);
  }
  #status.ok { color: var(--accent); }
  #status.warn { color: #FCD34D; }
  main { flex: 1; display: flex; flex-direction: column; min-height: 0; }
  #faceStrip {
    flex: 0 0 clamp(180px, 34vh, 340px); min-height: 150px; border-bottom: 1px solid var(--line);
    background: radial-gradient(ellipse at 50% 15%,rgba(101,230,160,.08),transparent 68%);
  }
  #faceStrip iframe {
    width: 100%; height: 100%; border: 0; background: transparent;
  }
  #chatFrame {
    flex: 1; width: 100%; border: 0; background: var(--bg); min-height: 0;
  }
  .pill {
    display: inline-block; padding: 2px 8px; border-radius: 999px;
    border: 1px solid var(--line); background:var(--panel-raised); font-size: 11px; color: var(--dim);
    line-height:1.5; white-space:nowrap;
  }
  .pill.on { border-color: var(--accent); color: var(--accent); background:rgba(101,230,160,.08); }
  .pill:focus-visible { outline:2px solid var(--accent); outline-offset:3px; }
  @media (max-width: 560px) {
    header { align-items:flex-start; flex-direction:column; gap:8px; }
    header .meta { width:100%; justify-content:space-between; text-align:left; }
    #faceStrip { flex-basis:clamp(130px,24vh,210px); min-height:120px; }
    #status { line-height:1.5; }
  }
  @media (max-height: 560px) {
    #faceStrip { flex-basis:120px; min-height:100px; }
    header { padding-top:6px; padding-bottom:6px; }
  }
  @media (prefers-reduced-motion: reduce) {
    *, *::before, *::after { scroll-behavior:auto !important; animation:none !important; transition:none !important; }
  }
</style>
</head>
<body>
  <header>
    <h1>Tazvera Desktop</h1>
    <div class="meta">
      <button type="button" id="notifyBtn" class="pill" title="Allow local notifications">notifications off</button>
      <span id="pollPill" class="pill" role="status" aria-live="polite">bridge idle</span>
      · local only · no OS shell
    </div>
  </header>
  <div id="status" role="status" aria-live="polite">Waiting for approved device commands…</div>
  <main>
    <div id="faceStrip">
      <iframe id="face" src="/face?embed=1" title="Tazvera face"></iframe>
    </div>
    <iframe id="chatFrame" src="/ui?face=0" title="Tazvera chat"></iframe>
  </main>
<script>
(function () {
  var statusEl = document.getElementById("status");
  var pollPill = document.getElementById("pollPill");
  var face = document.getElementById("face");
  var busy = {};

  function setStatus(text, kind) {
    statusEl.textContent = text;
    statusEl.className = kind || "";
  }

  function apiHeaders() {
    var h = { "Accept": "application/json" };
    try {
      var key = localStorage.getItem("tazvera_client_key");
      if (key) h["X-Tazvera-Key"] = key;
    } catch (e) {}
    return h;
  }

  function faceState(state) {
    if (!face || !face.contentWindow) return;
    var map = {
      idle: { mouth_open: 0, brow_raise: 0, eye_gaze_y: 0 },
      listening: { mouth_open: 0, brow_raise: 0.2, eye_gaze_y: -0.1 },
      thinking: { mouth_open: 0, brow_raise: 0.15, eye_gaze_x: 0.1 },
      speaking: { mouth_open: 0.45, brow_raise: 0.05 }
    };
    var payload = map[state] || map.idle;
    try {
      face.contentWindow.postMessage({ type: "tazvera-state", state: payload }, "*");
    } catch (e) {}
  }

  function sayText(text) {
    return fetch("/voice/speak", {
      method: "POST",
      headers: Object.assign({ "Content-Type": "application/json" }, apiHeaders()),
      body: JSON.stringify({ text: text, language: "auto", with_visemes: true })
    }).then(function (r) { return r.json().then(function (b) { return { ok: r.ok, body: b }; }); })
      .then(function (result) {
        if (!result.ok || !result.body || !result.body.audio_base64) return;
        var audio = new Audio("data:audio/wav;base64," + result.body.audio_base64);
        faceState("speaking");
        if (face.contentWindow && result.body.visemes) {
          try {
            face.contentWindow.postMessage({
              type: "tazvera-visemes",
              frames: result.body.visemes,
              clock: "parent"
            }, "*");
            var timer = setInterval(function () {
              try {
                face.contentWindow.postMessage({
                  type: "tazvera-audio-clock",
                  time_ms: Math.round((audio.currentTime || 0) * 1000)
                }, "*");
              } catch (e) {}
            }, 33);
            audio.addEventListener("ended", function () {
              clearInterval(timer);
              faceState("idle");
              try {
                face.contentWindow.postMessage({ type: "tazvera-visemes-stop" }, "*");
              } catch (e) {}
            });
          } catch (e) {}
        }
        audio.play().catch(function () {});
      });
  }

  function notifySupported() {
    return typeof Notification !== "undefined";
  }

  function refreshNotifyBtn() {
    var btn = document.getElementById("notifyBtn");
    if (!btn) return;
    if (!notifySupported()) {
      btn.textContent = "notifications n/a";
      btn.disabled = true;
      return;
    }
    var perm = Notification.permission;
    if (perm === "granted") {
      btn.textContent = "notifications on";
      btn.classList.add("on");
    } else if (perm === "denied") {
      btn.textContent = "notifications blocked";
      btn.classList.remove("on");
    } else {
      btn.textContent = "notifications off";
      btn.classList.remove("on");
    }
  }

  function requestNotifyPermission() {
    if (!notifySupported()) {
      setStatus("This browser has no Notification API", "warn");
      return Promise.resolve();
    }
    return Notification.requestPermission().then(function (perm) {
      refreshNotifyBtn();
      if (perm === "granted") {
        setStatus("Local notifications allowed on this machine", "ok");
      } else {
        setStatus("Notifications not allowed — commands still queue, nothing is forced", "warn");
      }
    });
  }

  function showLocalNotification(title, body) {
    if (!notifySupported()) {
      setStatus("Notification API missing; showed status only: " + body, "warn");
      return Promise.resolve();
    }
    if (Notification.permission !== "granted") {
      setStatus("Notification waiting for permission: " + String(body).slice(0, 80), "warn");
      return Promise.resolve();
    }
    try {
      new Notification(String(title || "Tazvera").slice(0, 80), {
        body: String(body || "").slice(0, 280),
        silent: false
      });
      setStatus("Notified: " + String(body).slice(0, 80), "ok");
    } catch (e) {
      setStatus("Could not show notification", "warn");
    }
    return Promise.resolve();
  }

  var notifyBtn = document.getElementById("notifyBtn");
  if (notifyBtn) {
    notifyBtn.addEventListener("click", function () { requestNotifyPermission(); });
  }
  refreshNotifyBtn();

  function runClientSide(cmd) {
    var name = cmd.name;
    var payload = cmd.payload || {};
    if (name === "open_page") {
      var page = payload.page || "/ui";
      if (page === "/desktop") {
        setStatus("Already on desktop shell", "ok");
        return Promise.resolve();
      }
      // Stay inside the companion: drive the chat frame when possible.
      if (page === "/ui" || page === "/face") {
        document.getElementById("chatFrame").src = page === "/face" ? "/face" : "/ui?face=0";
        setStatus("Opened " + page + " in shell", "ok");
        return Promise.resolve();
      }
      window.location.href = page;
      return Promise.resolve();
    }
    if (name === "set_avatar_state") {
      faceState(payload.state || "idle");
      setStatus("Avatar → " + (payload.state || "idle"), "ok");
      return Promise.resolve();
    }
    if (name === "say") {
      setStatus("Speaking…", "ok");
      return sayText(payload.text || "").then(function () {
        setStatus("Said: " + String(payload.text || "").slice(0, 80), "ok");
      });
    }
    if (name === "focus_composer") {
      try {
        var chat = document.getElementById("chatFrame");
        if (chat && chat.contentWindow) {
          chat.contentWindow.postMessage({ type: "tazvera-focus-composer" }, "*");
        }
      } catch (e) {}
      setStatus("Composer focus requested", "ok");
      return Promise.resolve();
    }
    if (name === "notify") {
      return showLocalNotification(payload.title || "Tazvera", payload.body || payload.text || "");
    }
    setStatus("Unknown client action: " + name, "warn");
    return Promise.resolve();
  }

  function execute(cmd) {
    if (busy[cmd.command_id]) return Promise.resolve();
    busy[cmd.command_id] = true;
    // Server validates the action; then the shell performs the local side.
    return fetch("/device/commands/" + encodeURIComponent(cmd.command_id) + "/execute", {
      method: "POST",
      headers: apiHeaders()
    }).then(function (r) {
      return r.json().then(function (body) { return { ok: r.ok, status: r.status, body: body }; });
    }).then(function (result) {
      if (!result.ok) {
        setStatus((result.body && result.body.detail) ? String(result.body.detail) : "execute failed", "warn");
        return;
      }
      return runClientSide({ name: result.body.action, payload: cmd.payload || result.body.result || {} });
    }).catch(function () {
      setStatus("Could not reach device bridge", "warn");
    });
  }

  function poll() {
    fetch("/device/commands", { headers: apiHeaders() })
      .then(function (r) { return r.json(); })
      .then(function (body) {
        pollPill.textContent = "bridge on";
        pollPill.classList.add("on");
        var list = (body && body.commands) || [];
        if (!list.length) return;
        // One at a time, oldest first.
        var next = list[0];
        return execute(next);
      })
      .catch(function () {
        pollPill.textContent = "bridge off";
        pollPill.classList.remove("on");
      });
  }

  setInterval(poll, 2000);
  poll();
})();
</script>
</body>
</html>
"""
