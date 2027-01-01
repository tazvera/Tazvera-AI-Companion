"""A one-page chat window for the local API.

Swagger is fine for checking an endpoint, but not for talking to a companion.
This page is served by the app itself: no build step, no CDN, no external
asset, and it only ever calls the API on the same origin.
"""

CHAT_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Tazvera AI Companion</title>
<style>
  /* The brand: deep green ground, white words, a bright green highlight and
     orange kept for labels and the one main button. */
  :root {
    color-scheme: dark;
    --bg: #07130F;
    --surface: #0D1D16;
    --surface-deep: #06100B;
    --surface-mid: #132A20;
    --line: #28513D;
    --text: #F2F7F3;
    --text-soft: #D5E6DA;
    --dim: #A8BDB0;
    --accent: #65E6A0;
    --label: #F09A52;
    --warn: #FFB4A2;
    --radius-card: 18px;
    --radius-control: 12px;
    --content-width: 760px;
    --font-site: "Space Grotesk", "Mukta", system-ui, sans-serif;
    --font-mono: "IBM Plex Mono", ui-monospace, monospace;
    --font-name: "Unbounded", "Space Grotesk", sans-serif;
  }
  * { box-sizing: border-box; }
  code, .mono, #routesPanel code { font-family: var(--font-mono); }
  body {
    margin: 0; height: 100dvh; overflow: hidden; background: var(--bg); color: var(--text);
    font-family: var(--font-site);
    display: flex; flex-direction: column; align-items: center;
  }
  header { width: 100%; max-width: 720px; padding: 12px 18px 8px; display: flex; align-items: center; justify-content: space-between; gap: 10px; }
  .topbar__actions { display: flex; gap: 8px; }
  #menuBtn, #faceBtn { background: transparent; color: var(--text); border: 1px solid var(--line); padding: 6px 12px; font-size: 16px; }
  #faceBtn[aria-pressed="true"] { border-color: var(--accent); color: var(--accent); }
  /* The name is the one place the display face is used. */
  h1 { font-family: var(--font-name); font-size: 16px; margin: 0; font-weight: 700; white-space: nowrap; }
  .sub a { color: var(--accent); text-decoration: none; }
  .sub a:hover { text-decoration: underline; }
  .sub { font-size: 13px; color: var(--dim); }
  main { width: 100%; max-width: 720px; flex: 1 1 auto; min-height: 0; overflow-y: auto; padding: 6px 18px 10px; display: flex; flex-direction: column; gap: 12px; }
  /* One product screen: face strip + messages + composer. No second window. */
  #faceWrap {
    display: none;
    flex: 0 0 40%;
    min-height: 200px;
    width: 100%;
    max-width: 720px;
    margin: 0 auto;
    justify-content: center;
    align-items: stretch;
    padding: 0;
    background: transparent;
  }
  #faceWrap .card {
    width: 100%; height: 100%; border: 0; border-radius: 0; padding: 0;
    background: transparent !important; overflow: hidden; position: relative;
    box-shadow: none;
  }
  body.face-mode #faceWrap { display: flex; }
  body.face-mode main { overflow: hidden; }
  #faceFrame {
    width: 100%; height: 100%; border: 0; border-radius: 0;
    background: transparent !important; overflow: hidden; display: block;
  }
  #drawer { position: fixed; inset: 0; z-index: 30; background: var(--bg); overflow-y: auto; padding: 14px 18px 24px; }
  .drawer__head { display: flex; align-items: center; justify-content: space-between; max-width: 720px; margin: 0 auto 10px; }
  .drawer__body { max-width: 720px; margin: 0 auto; display: flex; flex-direction: column; gap: 10px; }
  .drawer__title { font-size: 12px; letter-spacing: .06em; text-transform: uppercase; color: var(--accent); margin: 6px 0 0; }
  #log { flex: 1; display: flex; flex-direction: column; gap: 10px; overflow-y: auto; padding: 4px 0; min-height: 240px; }
  .msg { padding: 11px 14px; border-radius: 14px; max-width: 85%; white-space: pre-wrap; line-height: 1.5; font-size: 14.5px; }
  .me { align-self: flex-end; background: #0d5c46; color: #eafff4; }
  .bot { align-self: flex-start; background: var(--surface); border: 1px solid var(--line); }
  .msg.warn { border-left: 3px solid #FCD34D; opacity: 0.92; }
  .meta { font-size: 11.5px; color: var(--dim); margin-top: 6px; letter-spacing: .02em; }
  .ground {
    display: inline-block; margin-top: 6px; margin-right: 6px;
    font-size: 11px; letter-spacing: .03em; padding: 2px 8px;
    border-radius: 999px; border: 1px solid var(--line); color: var(--dim);
  }
  .ground.source { border-color: var(--accent); color: var(--accent); }
  .ground.guess, .ground.unsourced { border-color: #FCD34D; color: #FCD34D; }
  /* The box takes the whole width and the controls sit under it: a message
     box squeezed into the left corner is not a message box. */
  form { display: flex; flex-direction: column; gap: 8px; align-items: stretch; }
  textarea {
    flex: 1; resize: none; min-height: 48px; max-height: 140px; padding: 12px;
    font: inherit; font-size: 15px; color: var(--text); background: var(--surface);
    border: 1px solid var(--line); border-radius: 10px;
  }
  textarea:focus { outline: 2px solid var(--accent); outline-offset: 1px; }
  select, button {
    font: inherit; font-size: 14px; padding: 11px 12px; border-radius: 10px;
    border: 1px solid var(--line); background: var(--surface); color: var(--text);
  }
  button { background: var(--accent); color: #f7fffd; border-color: var(--accent); cursor: pointer; min-width: 92px; }
  button:disabled { opacity: .55; cursor: default; }
  .row { display: flex; gap: 8px; align-items: center; }
  .err { color: var(--warn); font-size: 13px; }
  .check { display: inline-flex; gap: 6px; align-items: center; font-size: 13.5px; color: var(--dim); white-space: nowrap; }
  .panel { border: 1px solid var(--line); border-radius: 10px; background: var(--surface); }
  .panel summary { cursor: pointer; padding: 10px 13px; font-size: 13.5px; color: var(--dim); }
  .panel[open] summary { border-bottom: 1px solid var(--line); }
  .panel__body { padding: 10px 13px 13px; display: grid; gap: 8px; }
  .mem.rejected { opacity: .5; text-decoration: line-through; }
  .placeholderMark { font-size: 12px; color: var(--dim); margin-bottom: 4px; }
  .now { font-size: 13px; padding: 8px 10px; margin-bottom: 10px; border-radius: 10px; background: rgba(255,255,255,.06); }
  .versions { display: block; margin-top: 6px; }
  .versions .old { display: block; opacity: .7; }
  .mem { display: flex; gap: 10px; align-items: flex-start; justify-content: space-between; font-size: 14px; }
  .mem small { color: var(--dim); font-size: 11.5px; display: block; margin-top: 2px; }
  .mem button { min-width: 0; padding: 5px 10px; font-size: 12.5px; background: transparent; color: var(--warn); border-color: var(--line); }
  .mem .row button:first-child { background: var(--accent); color: #f7fffd; border-color: var(--accent); }
  .empty { color: var(--dim); font-size: 13.5px; }
  .check input { accent-color: var(--accent); }

  /* On a phone the message box has to be on the first screen, not below it. */
  /* The message box stays at the bottom of the screen at every width: a person
     should never have to scroll to find the only control that matters. */
  #f {
    flex: none;
    width: 100%;
    max-width: 720px;
    padding: 6px 18px max(14px, env(safe-area-inset-bottom));
  }

  @media (max-width: 640px) {
    /* The row of controls does not fit 390px, so it wraps and Send gets its own line. */
    #f { flex-wrap: wrap; }
    #f textarea { flex: 1 1 100%; }
    /* The controls row is wider than a phone, so it wraps and Send takes a line. */
    #f .row { flex-wrap: wrap; }
    #f .row > * { flex: 1 1 auto; min-width: 0; }
    #key { flex: 1 1 100% !important; }
    #send { flex: 1 1 100%; padding: 12px; font-size: 15px; }
    /* The face gives up its height first, so the box and Send stay on screen. */
    #faceWrap { flex: 0 0 30%; min-height: 140px; padding: 4px 8px 0; }
    header { padding: 8px 12px 4px; }
    main { padding: 4px 12px 8px; }
  }
  /* 390 pixels is the width of the phone this is used on. Everything here is
     about keeping the message box and Send on the first screen, and keeping the
     page from scrolling sideways. */
  @media (max-width: 390px) {
    body { padding: 8px; overflow-x: hidden; }
    .drawer { width: 100%; max-width: 100%; }
    #f { padding: 8px; gap: 6px; }
    #m { font-size: 15px; min-height: 56px; }
    #send { padding: 14px; font-size: 16px; }
    #menuBtn, #faceBtn { padding: 6px 10px; font-size: 15px; }
    .msg { font-size: 15px; max-width: 100%; }
    .now { font-size: 12px; }
    /* On the phone the face is a strip, not half the screen. */
    #faceWrap { flex: 0 0 26%; min-height: 120px; }
    h1 { font-size: 14px; }
    table, pre { max-width: 100%; overflow-x: auto; }
  }
  #key, #knowTitle, #knowBody, #knowSource, #ecoTitle, #ecoBody, #ecoSource,
  /* The message box is the one control that matters: it gets room, not one line. */
  /* The controls under the box: they wrap when they must, and Send stays at the
     end of the line where the eye looks for it. */
  #f .row { flex-wrap: wrap; row-gap: 6px; }
  #f .row .check { font-size: 13px; white-space: nowrap; }
  #key { flex: 1 1 140px; min-width: 0; }
  #send { margin-left: auto; }
  #m { min-height: 68px; max-height: 40vh; resize: none; line-height: 1.4; }
  #ecoBatch, #evtText, #evtWhen, #eyeQuestion, #m {
    background: var(--bg); color: var(--text);
    border: 1px solid var(--line); border-radius: 8px; padding: 8px 10px;
  }
  .msg .acts { margin-top: 6px; display: flex; gap: 10px; }
  .msg .speak, .msg .act { background: transparent; border: 0; color: var(--dim); cursor: pointer; font-size: 13px; padding: 0; }
  .msg .act.on { color: var(--accent); }
  .msg .speak:hover { color: var(--accent); }
</style>
<style>/*FACE_CSS*/</style>
<style id="tazvera-design-overrides">
  body {
    background:
      radial-gradient(ellipse at 50% -12%, rgba(40,105,68,.36), transparent 48%),
      var(--bg);
    color:var(--text);
  }
  header, main, #f { max-width:var(--content-width); }
  header {
    min-height:62px; padding-top:12px; padding-bottom:10px;
    border-bottom:1px solid rgba(168,189,176,.13);
  }
  #menuBtn, #faceBtn {
    min-height:42px; border-radius:var(--radius-control);
    background:rgba(13,29,22,.72); border-color:var(--line);
  }
  #menuBtn:hover, #faceBtn:hover { border-color:var(--accent); }
  main { gap:14px; padding-top:12px; padding-bottom:16px; }
  #log { gap:14px; }
  .msg {
    max-width:min(88%,70ch); padding:12px 16px; border-radius:16px;
    font-size:15px; line-height:1.62; overflow-wrap:anywhere;
    box-shadow:0 6px 22px rgba(0,0,0,.13);
  }
  .me {
    background:#174B34; border:1px solid rgba(101,230,160,.2);
    color:#F0FFF5; border-bottom-right-radius:6px;
  }
  .bot {
    background:linear-gradient(145deg,#10251B,#0B1912);
    border:1px solid rgba(168,189,176,.14); border-bottom-left-radius:6px;
  }
  .msg.warn { border-left:3px solid var(--warn); }
  #f {
    padding-top:12px; padding-bottom:max(14px,env(safe-area-inset-bottom));
    border-top:1px solid rgba(168,189,176,.14);
    background:rgba(7,19,15,.96);
  }
  #m, #ecoBatch, #evtText, #evtWhen, #eyeQuestion {
    background:var(--surface); color:var(--text); border:1px solid var(--line);
    border-radius:var(--radius-control);
  }
  #m { min-height:72px; padding:13px 14px; line-height:1.55; }
  #m::placeholder { color:#8FA99A; }
  #send {
    background:var(--label); color:#211307; border-color:var(--label);
    border-radius:var(--radius-control); font-weight:750;
  }
  #send:hover { background:#FFB777; border-color:#FFB777; }
  #send:focus-visible { outline-color:#FFBD86; }
  select, input, button, summary { border-radius:var(--radius-control); }
  :where(button,select,input,textarea,summary,a):focus-visible {
    outline:2px solid var(--accent); outline-offset:3px;
  }
  #drawer {
    background:linear-gradient(180deg,#0B1C13,#07130F);
    padding-bottom:max(24px,env(safe-area-inset-bottom));
  }
  .panel { border-radius:14px; background:rgba(13,29,22,.78); }
  .panel summary { min-height:44px; display:flex; align-items:center; }
  .panel__body { line-height:1.6; }
  @media (max-width:480px) {
    header { padding-left:12px; padding-right:12px; }
    main { padding-left:12px; padding-right:12px; }
    .msg { max-width:96%; font-size:15px; }
    #f { padding-left:12px; padding-right:12px; }
    #m { min-height:64px; font-size:16px; }
  }
  @media (prefers-reduced-motion:reduce) {
    *,*::before,*::after {
      scroll-behavior:auto!important; animation-duration:.01ms!important;
      animation-iteration-count:1!important; transition-duration:.01ms!important;
    }
  }
</style>
</head>
<body>  <header>
    <h1>Tazvera AI Companion</h1>
    <div class="topbar__actions">
      <button type="button" id="faceBtn" aria-label="Show or hide face" title="Face" aria-pressed="false">👁</button>
      <button type="button" id="menuBtn" aria-label="Settings" title="Settings">☰</button>
    </div>
  </header>

  <div id="faceWrap" aria-hidden="true">
    <div class="card">
      <iframe id="faceFrame" src="/face?embed=1" title="Tazvera AI face"></iframe>
    </div>
  </div>

  <main>
    <div id="log" aria-live="polite"></div>
  </main>

  <form id="f" onsubmit="return false">
      <textarea id="m" placeholder="अपना संदेश लिखिए…" rows="2" required></textarea>
      <div class="row">
        <div id="says" role="status"></div>
        <button id="look" type="button" aria-label="कैमरा">देखिए</button>
        <button id="mic" type="button" aria-label="बोलिए">बोलिए</button>
        <button id="send" type="submit" aria-label="भेजें">भेजें</button>
      </div>
      <div id="err" class="err" role="status" aria-live="polite"></div>
  </form>

  <div id="drawer" hidden>
    <div class="drawer__head">
      <strong>सेटिंग्स</strong>
      <button type="button" id="drawerClose" class="ghost">बंद करें</button>
    </div>
    <div class="drawer__body">
    <div id="nowStrip" class="now">देख रहा हूँ…</div>
    <h2 class="drawer__title">हालत</h2>
    <div id="brain" class="sub">Checking the local model…</div>
    <div id="caps" class="sub">Checking what this machine can do…</div>
    <div id="nextStep" class="sub"></div>
    <div id="machineWarn" class="sub"></div>
    <div class="sub">सब कुछ इसी कंप्यूटर पर चलता है। · <a href="/face">चेहरा</a> · <a href="/wallet">वॉलेट</a> · <a href="/chain">चेन</a></div>
  <h2 class="drawer__title">वॉलेट</h2>
    <div id="walletLine" class="sub">अभी पढ़ा नहीं गया।</div>

    <h2 class="drawer__title">पसंद</h2>
    <div class="prefs">
        <label class="check" title="Store this message in encrypted memory on this machine">
          <input type="checkbox" id="remember"> याद रखें
        </label>
        <input id="key" type="password" autocomplete="off" placeholder="Client key (only if set)"
           style="flex:0 0 170px;" />
    <select id="persona" aria-label="Persona" title="How the companion speaks">
          <option value="alpha">Bhau</option>
          <option value="beta">Tai</option>
          <option value="gamma">Guru</option>
          <option value="delta">Mitra</option>
        </select>
        <select id="lang" aria-label="Language">
          <option value="auto">Auto</option>
          <option value="mr">मराठी</option>
          <option value="hi" selected>हिंदी</option>
          <option value="en">English</option>
        </select>
    </div>
  <h2 class="drawer__title">बातचीत</h2>
  <div class="row" style="gap:8px;">
    <button type="button" id="clear-chat" class="ghost">बातचीत मिटाएँ</button>
    <button type="button" id="exportBtn" class="ghost">मेरा डेटा निकालें</button>
  </div>
    <details class="panel" id="actPanel">
      <summary>आपकी मंज़ूरी के इंतज़ार में</summary>
      <div class="panel__body">
        <div id="actList" class="empty">Open to load.</div>
      </div>
    </details>
    <details class="panel" id="ecoPanel">
      <summary>चेन और वॉलेट की जानकारी</summary>
      <div class="panel__body">
        <div id="ecoCoverage" class="empty">Open to load.</div>
        <div class="row" style="margin-top:8px;gap:6px;">
          <select id="ecoTopic" style="flex:0 0 120px;">
            <option value="network">network</option>
            <option value="transactions">transactions</option>
            <option value="security">security</option>
            <option value="fees">fees</option>
            <option value="wallet">wallet</option>
            <option value="official">official</option>
            <option value="unfinished">unfinished</option>
          </select>
          <input id="ecoTitle" placeholder="Title" style="flex:0 0 30%;" />
          <input id="ecoSource" placeholder="Source (required)" style="flex:1;" />
        </div>
        <div class="row" style="margin-top:6px;">
          <input id="ecoBody" placeholder="The fact, in plain words" style="flex:1;" />
          <button type="button" id="ecoAdd">Add fact</button>
        </div>
        <div class="row" style="margin-top:8px;">
          <textarea id="ecoBatch" rows="4" placeholder='Paste the batch JSON: {"facts": [ ... ]}' style="flex:1;"></textarea>
          <button type="button" id="ecoImport">Import batch</button>
        </div>
        <small id="ecoNote" style="display:block;margin-top:6px;">
          No source, no storage. The companion answers about the chain only from
          these facts, and says so when a topic is empty.
        </small>
      </div>
    </details>
    <details class="panel" id="pairsPanel">
      <summary>Facts that disagree</summary>
      <div class="panel__body">
        <div id="pairsList" class="empty">Open to look.</div>
        <small style="display:block;margin-top:6px;">
          Keeping one rejects the other, and the trail records which one went.
        </small>
      </div>
    </details>
    <details class="panel" id="auditPanel">
      <summary>What changed, newest first</summary>
      <div class="panel__body">
        <div id="auditList" class="empty">Open to look.</div>
        <small style="display:block;margin-top:6px;">
          Time and action only. The words of a fact are not copied here.
        </small>
      </div>
    </details>
    <details class="panel" id="factsAgePanel">
      <summary>How fresh the facts are</summary>
      <div class="panel__body">
        <div id="factsAgeText" class="empty">Open to look.</div>
        <small style="display:block;margin-top:6px;">
          Each fact carries the day it was last checked, and an answer shows it.
        </small>
      </div>
    </details>
    <details class="panel" id="checksPanel">
      <summary>Checks that fired</summary>
      <div class="panel__body">
        <div id="checksText" class="empty">Open to look.</div>
        <div class="row" style="margin-top:8px;">
          <button type="button" id="checksClear" class="ghost">Clear the counts</button>
        </div>
        <small style="display:block;margin-top:6px;">
          Only the kind of check is counted, never the words.
        </small>
      </div>
    </details>
    <details class="panel" id="routesPanel">
      <summary>What this machine can do</summary>
      <div class="panel__body">
        <div id="routesText" class="empty">Open to look.</div>
        <small style="display:block;margin-top:6px;">
          A list, not a switch. Nothing here sends a transaction or moves money.
        </small>
      </div>
    </details>
    <details class="panel" id="eyePanel">
      <summary>What I see</summary>
      <div class="panel__body">
        <div id="eyeText" class="empty">Open to look.</div>
        <div class="row" style="margin-top:8px;gap:8px;">
          <label class="check">
            <input type="checkbox" id="eyeConsent" /> Allow the camera
          </label>
          <button type="button" id="eyeLook">Look</button>
          <button type="button" id="eyeStop" class="ghost">Stop</button>
          <button type="button" id="eyeUse" class="ghost">Use in chat</button>
        </div>
        <div class="row" style="margin-top:8px;gap:8px;">
          <input id="eyeQuestion" placeholder="काय विचारायचं? उदा. काय दिसतंय?" style="flex:1;" />
          <button type="button" id="eyeAsk">Ask about it</button>
          <button type="button" id="eyeForget" class="ghost">Forget what you saw</button>
        </div>
        <small style="display:block;margin-top:6px;">
          One frame is sent to the vision model on this machine and not kept.
          Without a vision model installed, this says so.
        </small>
        <video id="eyeVideo" playsinline muted style="display:none;width:100%;margin-top:8px;border-radius:8px;"></video>
      </div>
    </details>
    <details class="panel" id="evtPanel">
      <summary>What happened, and when</summary>
      <div class="panel__body">
        <div id="evtList" class="empty">Open to load.</div>
        <div class="row" style="margin-top:8px;">
          <input id="evtSummary" placeholder="What happened" style="flex:1;" />
          <input id="evtWhen" placeholder="2026-12-18" style="flex:0 0 130px;" />
          <button type="button" id="evtAdd">Add</button>
        </div>
        <small id="evtNote" style="display:block;margin-top:6px;">
          Events are kept only when memory is enabled and you add them yourself.
        </small>
      </div>
    </details>
    <details class="panel" id="knowPanel">
      <summary>Facts you told it</summary>
      <div class="panel__body">
        <div id="knowList" class="empty">Open to load.</div>
        <div class="row" style="margin-top:8px;">
          <input id="knowTitle" placeholder="Title" style="flex:0 0 30%;" />
          <input id="knowBody" placeholder="The fact" style="flex:1;" />
        </div>
        <div class="row" style="margin-top:6px;">
          <input id="knowSource" placeholder="Where it came from (optional)" style="flex:1;" />
          <button type="button" id="knowAdd">Add</button>
        </div>
      </div>
    </details>
    <details class="panel" id="memPanel">
      <summary>Memories on this machine</summary>
      <div class="panel__body">
        <div id="memList" class="empty">Open to load.</div>
        <div id="memCategories" style="margin-top:8px;"></div>
        <small id="memFill" style="display:block;margin-top:6px;"></small>
      </div>
    </details>
    </div>
  </div>

  <script>
  var brainBox = document.getElementById("brain");

  function showBrain() {
    fetch("/brain/status", { headers: apiHeaders() })
      .then(function (r) { return r.json().then(function (b) { return { ok: r.ok, b: b }; }); })
      .then(function (result) {
        if (!result.ok) {
          brainBox.textContent = "Model: not reachable (" + (result.b.detail || "error") + ")";
          return;
        }
        var b = result.b;
        if (b.provider === "none") {
          brainBox.textContent = "No model wired up — replies are placeholders.";
          return;
        }
        var parts = ["Model: " + b.provider];
        if (b.configured_model) parts.push(b.configured_model);
        parts.push(b.model_installed ? "installed" : "not installed");
        brainBox.textContent = parts.join(" · ");
      })
      .catch(function () { brainBox.textContent = "Model: could not be checked."; });
  }

  showBrain();

  var capsBox = document.getElementById("caps");

  function showCaps() {
    fetch("/capabilities", { headers: apiHeaders() })
      .then(function (r) { return r.json(); })
      .then(function (c) {
        function state(on) { return on ? "on" : "off"; }
        var parts = [
          "memory " + state(c.memory.ready),
          "voice " + state(c.voice.enabled)
            + (c.voice.speech_to_text ? "" : " (no STT)")
            + (c.voice.text_to_speech ? "" : " (no TTS)"),
          "vision " + state(c.vision.enabled)
            + (c.vision.can_describe ? " (can describe)" : " (no vision model)")
            + (c.vision.local_backend ? "" : " (no OpenCV)"),
        ];
        capsBox.textContent = parts.join(" · ");

        // One next step, so the line is a to-do and not just a verdict.
        fetch("/selfcheck", { headers: apiHeaders() })
          .then(function (response) { return response.json(); })
          .then(function (check) {
            var box = document.getElementById("nextStep");
            box.textContent = check.complete
              ? "Everything this machine can do is on."
              : "Next: " + (check.next_steps[0] || "");
          })
          .catch(function () {});

        // A setting that asks for more than this machine has, said before it fails.
        fetch("/machine", { headers: apiHeaders() })
          .then(function (response) { return response.json(); })
          .then(function (machine) {
            var warn = document.getElementById("machineWarn");
            warn.textContent = (machine.warnings && machine.warnings[0]) || "";
          })
          .catch(function () {});
      })
      .catch(function () { capsBox.textContent = "Could not read /capabilities."; });
  }

  showCaps();

  var log = document.getElementById("log");
  var FACE_KEY = "tazvera_face_mode";
  var faceBtn = document.getElementById("faceBtn");

  function setFaceMode(on) {
    document.body.classList.toggle("face-mode", Boolean(on));
    faceBtn.setAttribute("aria-pressed", on ? "true" : "false");
    var wrap = document.getElementById("faceWrap");
    if (wrap) wrap.setAttribute("aria-hidden", on ? "false" : "true");
    if (!on) { stopFaceSync(); stopThinkingCue(); resetStreamSpeak(); }
    try { localStorage.setItem(FACE_KEY, on ? "1" : "0"); } catch (error) { /* private mode */ }
  }

  // The face is there when the page opens: it is the companion, not a setting.
  // Only a person who turned it off sees the plain page, and the eye brings it back.
  var wantsFace = new URLSearchParams(location.search).get("face") === "1";
  var savedFace = null;
  try { savedFace = localStorage.getItem(FACE_KEY); } catch (error) { /* private mode */ }
  setFaceMode(wantsFace);
  faceBtn.addEventListener("click", function () {
    setFaceMode(!document.body.classList.contains("face-mode"));
  });

  var drawer = document.getElementById("drawer");
  document.getElementById("menuBtn").addEventListener("click", function () {
    drawer.hidden = false;
  });
  document.getElementById("drawerClose").addEventListener("click", function () {
    drawer.hidden = true;
  });

  // Opening the menu fills every section once, so nothing is stale on arrival.
  document.getElementById("menuBtn").addEventListener("click", function () {
    // Each section loads on its own: one that throws must not leave the rest of
    // the drawer empty, which is what a single try/catch did.
    [
      loadActions, loadCoverage, loadEvents, loadKnowledge, loadMemories,
      loadMemFill, loadCategories, loadNowStrip, loadWallet, loadRoutes,
      loadChecks, loadFactAge, loadAudit, loadPairs
    ].forEach(function (load) {
      try { load(); } catch (error) { /* that section stays empty */ }
    });
  });

  // A list, read-only: what the machine serves, and how many of each kind.
  function loadRoutes() {
    fetch("/routes", { headers: { "X-Tazvera-Key": (localStorage.getItem("tzv_key") || "") } })
      .then(function (response) { return response.json(); })
      .then(function (body) {
        if (!body || typeof body.count !== "number") { return; }
        var kinds = body.kinds || {};
        document.getElementById("routesText").textContent =
          body.count + " routes · " + (kinds.read || 0) + " read · " +
          (kinds.write || 0) + " write · " + (kinds.page || 0) + " page";
        document.getElementById("routesText").className = "";
      })
      .catch(function () { /* leave the section empty rather than pretend */ });
  }

  // Which checks have fired, by kind, and a button that clears them.
  function loadChecks() {
    fetch("/selfcheck", { headers: { "X-Tazvera-Key": (localStorage.getItem("tzv_key") || "") } })
      .then(function (response) { return response.json(); })
      .then(function (body) {
        var line = (body.checks || []).filter(function (item) {
          return item.name === "self_checks";
        })[0];
        if (!line) { return; }
        document.getElementById("checksText").textContent = line.detail;
        document.getElementById("checksText").className = "";
      })
      .catch(function () { /* leave it empty rather than pretend */ });
  }

  document.getElementById("checksClear").addEventListener("click", function () {
    fetch("/selfcheck/checks", {
      method: "DELETE",
      headers: { "X-Tazvera-Key": (localStorage.getItem("tzv_key") || "") }
    }).then(loadChecks).catch(function () { /* nothing to clear */ });
  });

  // How old the facts behind an answer are: the oldest and the newest.
  function loadFactAge() {
    fetch("/knowledge?limit=100", { headers: { "X-Tazvera-Key": (localStorage.getItem("tzv_key") || "") } })
      .then(function (response) { return response.json(); })
      .then(function (body) {
        var dates = (body.entries || []).map(function (entry) {
          return entry.checked_at || "";
        }).filter(function (value) { return value; }).sort();
        var target = document.getElementById("factsAgeText");
        if (!dates.length) {
          target.textContent = "no fact carries a date yet";
          target.className = "empty";
          return;
        }
        var oldest = dates[0];
        var newest = dates[dates.length - 1];
        var usage = "";
        fetch("/capabilities", { headers: apiHeaders() })
          .then(function (r) { return r.json(); })
          .then(function (caps) {
            var store = (caps.knowledge || {});
            if (typeof store.used === "number") {
              document.getElementById("factsAgeText").title =
                store.used + " of " + store.limit + " facts (" + store.percent + "%)";
            }
          })
          .catch(function () { /* the count is optional */ });

        target.textContent = body.count + " facts · oldest checked " + oldest +
          (newest !== oldest ? " · newest " + newest : "");
        target.className = "";
      })
      .catch(function () { /* leave it empty rather than pretend */ });
  }

  // The trail of changes, newest first, without any of the fact's words.
  function loadAudit() {
    fetch("/knowledge/audit?limit=20", { headers: apiHeaders() })
      .then(function (r) { return r.json(); })
      .then(function (body) {
        var list = document.getElementById("auditList");
        if (!body.changes || !body.changes.length) {
          list.className = "empty";
          list.textContent = "Nothing has changed yet.";
          return;
        }
        list.className = "";
        list.textContent = "";
        body.changes.forEach(function (line) {
          var row = document.createElement("div");
          row.className = "mem";
          var when = document.createElement("small");
          when.textContent = (line.at || "").replace("T", " ").replace("+00:00", " UTC") +
            " · " + (line.action || "");
          row.textContent = line.action || "change";
          if (line.detail) { row.textContent += " · " + line.detail; }
          row.appendChild(when);
          list.appendChild(row);
        });
      })
      .catch(function () { /* leave it empty rather than pretend */ });
  }

  // Two facts that disagree, with one press to keep either of them.
  function loadPairs() {
    fetch("/knowledge/contradictions", { headers: apiHeaders() })
      .then(function (r) { return r.json(); })
      .then(function (body) {
        var list = document.getElementById("pairsList");
        if (!body.pairs || !body.pairs.length) {
          list.className = "empty";
          list.textContent = "No two facts disagree on a number.";
          return;
        }
        list.className = "";
        list.textContent = "";
        body.pairs.forEach(function (pair) {
          var row = document.createElement("div");
          row.className = "mem";
          var label = document.createElement("small");
          label.textContent = (pair.subject || "same subject") + " · " +
            (pair.first.numbers || []).join(",") + " vs " +
            (pair.second.numbers || []).join(",");
          row.appendChild(label);

          [[pair.first, pair.second], [pair.second, pair.first]].forEach(function (side) {
            var keep = document.createElement("button");
            keep.type = "button";
            keep.className = "ghost";
            keep.textContent = "Keep " + (side[0].numbers || []).join(",");
            keep.addEventListener("click", function () {
              fetch("/knowledge/item/" + encodeURIComponent(side[1].id) + "/reject", {
                method: "POST",
                headers: apiHeaders(),
                body: JSON.stringify({
                  reason: "disagrees with the kept fact",
                  contradicted_with: side[0].id
                })
              }).then(function () { loadPairs(); loadKnowledge(); loadAudit(); });
            });
            row.appendChild(keep);
          });

          list.appendChild(row);
        });
      })
      .catch(function () { /* leave it empty rather than pretend */ });
  }

  var form = document.getElementById("f");
  var input = document.getElementById("m");
  // The box speaks the language that is chosen, so a person who reads English is
  // not met by a Marathi prompt they cannot read.
  var PLACEHOLDERS = {
    mr: "तुमचा संदेश लिहा…",
    hi: "अपना संदेश लिखें…",
    en: "Write your message…"
  };

  function setPlaceholder() {
    var box = document.getElementById("m");
    var chosen = (lang && lang.value) || "mr";
    box.placeholder = PLACEHOLDERS[chosen] || PLACEHOLDERS.hi;
  }

  var lang = document.getElementById("lang");
  var persona = document.getElementById("persona");

  // The choices a person makes about how the companion answers are theirs to
  // keep: they are remembered on this device, not asked for again on every visit.
  try {
    var savedLang = localStorage.getItem("tzv_lang");
    var savedPersona = localStorage.getItem("tzv_persona");
    if (savedLang) { lang.value = savedLang; }
    if (savedPersona) { persona.value = savedPersona; }
  } catch (error) { /* private mode: the choices simply are not remembered */ }

  setPlaceholder();   // the box starts in the language that is chosen

  lang.addEventListener("change", function () {
    try { localStorage.setItem("tzv_lang", lang.value); } catch (error) { /* private mode */ }
    setPlaceholder();
  });
  persona.addEventListener("change", function () {
    try { localStorage.setItem("tzv_persona", persona.value); } catch (error) { /* private mode */ }
  });
  var keyBox = document.getElementById("key");

  // The key is optional and lives only in this input, never in storage.
  // The key is remembered on this device only, so the other doors can send it too.
  var KEY_STORE = "tazvera_key";
  try { keyBox.value = localStorage.getItem(KEY_STORE) || ""; } catch (error) { /* private mode */ }
  keyBox.addEventListener("change", function () {
    try { localStorage.setItem(KEY_STORE, keyBox.value.trim()); } catch (error) { /* private mode */ }
  });

  function apiHeaders(extra) {
    var headers = extra || {};
    var key = (keyBox && keyBox.value ? keyBox.value : "").trim();
    if (key) headers["X-Tazvera-Key"] = key;
    return headers;
  }
  // The box grows with what is written in it, up to the ceiling the stylesheet
  // sets. A long message should be readable while it is being written.
  function autoGrow() {
    var box = document.getElementById("m");
    if (!box) { return; }
    box.style.height = "auto";
    box.style.height = Math.min(box.scrollHeight, Math.round(window.innerHeight * 0.4)) + "px";
  }

  var send = document.getElementById("send");
  var err = document.getElementById("err");
  var remember = document.getElementById("remember");
  var memPanel = document.getElementById("memPanel");
  var memList = document.getElementById("memList");

  // Read-only: a balance, and nothing else. The AI cannot move money.
  function loadWallet() {
    var line = document.getElementById("walletLine");
    line.textContent = "Reading…";
    fetch("/wallet/balance", { headers: apiHeaders() })
      .then(function (response) {
        return response.json().then(function (body) { return { ok: response.ok, body: body }; });
      })
      .then(function (result) {
        if (!result.ok) {
          line.textContent = "वॉलेट अभी जुड़ा नहीं है।";
          return;
        }
        var when = result.body.fetched_at ? " · read " + result.body.fetched_at.slice(11, 19) + " UTC" : "";
        line.textContent = result.body.balance + " " + result.body.symbol +
          " · " + result.body.net + " · read-only" + when;
      })
      .catch(function () { line.textContent = "Could not read the wallet."; });
  }

  // How full the memory store is, said before it refuses rather than after.
  function loadMemFill() {
    fetch("/capabilities", { headers: apiHeaders() })
      .then(function (r) { return r.json(); })
      .then(function (caps) {
        var store = caps.memory || {};
        var line = document.getElementById("memFill");
        if (typeof store.used !== "number") {
          line.textContent = store.readable === false
            ? "The memories cannot be counted with this key."
            : "";
          return;
        }
        line.textContent = store.used + " of " + store.limit + " memories (" +
          store.percent + "%)" + (store.near_full ? " · nearly full" : "");
      })
      .catch(function () { /* the count is optional */ });
  }

  // The categories a person's memories fall into, each with one button to forget it.
  function loadCategories() {
    fetch("/memory", { headers: apiHeaders() })
      .then(function (r) { return r.json(); })
      .then(function (body) {
        var box = document.getElementById("memCategories");
        if (!box) { return; }
        var counts = {};
        (body || []).forEach(function (entry) {
          var name = entry.category || "other";
          counts[name] = (counts[name] || 0) + 1;
        });
        var names = Object.keys(counts).sort();
        if (!names.length) {
          box.textContent = "";
          return;
        }
        box.textContent = "";
        names.forEach(function (name) {
          var row = document.createElement("div");
          row.className = "mem";
          var label = document.createElement("small");
          label.textContent = name + " · " + counts[name];
          var forget = document.createElement("button");
          forget.type = "button";
          forget.className = "ghost";
          forget.textContent = "Forget all " + name;
          forget.addEventListener("click", function () {
            // A whole category in one press is worth one question first: a slip
            // here loses words the person cannot get back.
            if (!window.confirm("Forget all " + counts[name] + " memories in " + name + "?")) {
              return;
            }
            fetch("/memory/category/" + encodeURIComponent(name), {
              method: "DELETE",
              headers: apiHeaders()
            }).then(function () { loadMemories(); loadCategories(); loadMemFill(); });
          });
          row.appendChild(label);
          row.appendChild(forget);
          box.appendChild(row);
        });
      })
      .catch(function () { /* leave it empty rather than pretend */ });
  }

  // The three things a person looks for, in one line, before the long lists:
  // whether a model is connected, how many facts there are, and the balance.
  function loadNowStrip() {
    var strip = document.getElementById("nowStrip");
    var parts = [];

    fetch("/capabilities", { headers: apiHeaders() })
      .then(function (r) { return r.json(); })
      .then(function (caps) {
        var model = (caps.model || {}).name || "none";
        var modelAt = parts.push(model === "none" ? "model: not connected" : "model: " + model) - 1;
        // /brain/status knows the local model even when /capabilities does not.
        fetch("/brain/status", { headers: apiHeaders() })
          .then(function (r) { return r.json(); })
          .then(function (b) {
            if (b.configured_model && b.model_installed) {
              parts[modelAt] = "मॉडल: " + b.configured_model;
              strip.textContent = parts.join(" · ");
            }
          })
          .catch(function () {});
        var knowledge = caps.knowledge || {};
        if (typeof knowledge.entries === "number") {
          parts.push(knowledge.entries + " जानकारियाँ");
        }
        if (typeof knowledge.used === "number" && typeof knowledge.limit === "number") {
          parts.push(knowledge.used + "/" + knowledge.limit + " जमा");
        }
        strip.textContent = parts.join(" · ");
        strip.className = "now";
      })
      .catch(function () {
        strip.textContent = "status unavailable";
        strip.className = "now empty";
      });

    fetch("/wallet/balance", { headers: apiHeaders() })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (wallet) {
        if (!wallet || wallet.balance === undefined) { return; }
        parts.push(wallet.balance + " " + (wallet.symbol || ""));
        strip.textContent = parts.join(" · ");
      })
      .catch(function () { /* the balance is optional, the rest still shows */ });
  }

  function loadMemories() {
    memList.className = "";
    memList.textContent = "Loading…";
    fetch("/memory", { headers: apiHeaders() })
      .then(function (r) { return r.json().then(function (b) { return { ok: r.ok, b: b }; }); })
      .then(function (result) {
        if (!result.ok) {
          memList.className = "empty";
          memList.textContent = typeof result.b.detail === "string"
            ? result.b.detail
            : "Memory is not available.";
          return;
        }
        if (!result.b.length) {
          memList.className = "empty";
          memList.textContent = "Nothing stored yet.";
          return;
        }
        memList.textContent = "";
        result.b.forEach(function (entry) {
          var row = document.createElement("div");
          // A rejected fact stays visible, greyed, with the reason: the history of
          // what we got wrong is worth reading.
          row.className = entry.rejected ? "mem rejected" : "mem";
          var left = document.createElement("div");
          var text = document.createElement("div");
          text.textContent = entry.content;
          var meta = document.createElement("small");
          meta.textContent = entry.category + " · " + entry.language;
          left.appendChild(text);
          left.appendChild(meta);
          // Wrong facts are rejected, not deleted: the record of being wrong stays.
          var rejectBtn = document.createElement("button");
          rejectBtn.type = "button";
          rejectBtn.className = "ghost";
          rejectBtn.textContent = "Reject";
          rejectBtn.title = "Mark this fact wrong; it stops being used";
          rejectBtn.addEventListener("click", function () {
            var reason = window.prompt("Why is this wrong? (optional)", "");
            if (reason === null) { return; }
            fetch("/knowledge/item/" + encodeURIComponent(entry.id) + "/reject", {
              method: "POST",
              headers: apiHeaders(),
              body: JSON.stringify({ reason: reason })
            }).then(function () { loadKnowledge(); });
          });

          var del = document.createElement("button");
          del.type = "button";
          del.textContent = "Delete";
          del.addEventListener("click", function () {
            fetch("/memory/" + encodeURIComponent(entry.id), { method: "DELETE", headers: apiHeaders() })
              .then(function () { loadMemories(); });
          });
          row.appendChild(left);
          if (!entry.rejected) { row.appendChild(rejectBtn); }

          // A rejection can be a mistake too, so it can be undone.
          if (entry.rejected) {
            var restoreBtn = document.createElement("button");
            restoreBtn.type = "button";
            restoreBtn.className = "ghost";
            restoreBtn.textContent = "Restore";
            restoreBtn.addEventListener("click", function () {
              fetch("/knowledge/item/" + encodeURIComponent(entry.id) + "/restore", {
                method: "POST",
                headers: apiHeaders()
              }).then(function () { loadKnowledge(); });
            });
            row.appendChild(restoreBtn);
          }
          row.appendChild(del);
          memList.appendChild(row);
        });
      })
      .catch(function () {
        memList.className = "empty";
        memList.textContent = "Could not reach the API.";
      });
  }

  var ecoPanel = document.getElementById("ecoPanel");
  var ecoCoverage = document.getElementById("ecoCoverage");

  function loadCoverage() {
    fetch("/ecosystem/coverage", { headers: apiHeaders() })
      .then(function (response) { return response.json(); })
      .then(function (body) {
        ecoCoverage.className = body.missing.length ? "empty" : "";
        ecoCoverage.textContent = body.missing.length
          ? "Not documented yet: " + body.missing.join(", ")
          : "Every topic has at least one sourced fact.";
      })
      .catch(function () {
        ecoCoverage.className = "empty";
        ecoCoverage.textContent = "Could not reach the API.";
      });
  }

  document.getElementById("ecoImport").addEventListener("click", function () {
    var note = document.getElementById("ecoNote");
    var raw = document.getElementById("ecoBatch").value.trim();
    if (!raw) {
      note.textContent = "Paste the batch JSON first.";
      return;
    }

    var payload;
    try {
      payload = JSON.parse(raw);
    } catch (error) {
      note.textContent = "That is not valid JSON.";
      return;
    }

    fetch("/ecosystem/import", {
      method: "POST",
      headers: apiHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify(payload)
    })
      .then(function (response) { return response.json().then(function (b) { return { ok: response.ok, b: b }; }); })
      .then(function (result) {
        if (!result.ok) {
          note.textContent = typeof result.b.detail === "string" ? result.b.detail : "The batch was refused.";
          return;
        }
        note.textContent = "Stored " + result.b.stored + ", refused " + result.b.refused +
          (result.b.refused ? ". Fix the refused titles and send them again." : ".");
        loadCoverage();
      })
      .catch(function () { note.textContent = "Could not reach the API."; });
  });

  document.getElementById("ecoAdd").addEventListener("click", function () {
    var title = document.getElementById("ecoTitle").value.trim();
    var body = document.getElementById("ecoBody").value.trim();
    var source = document.getElementById("ecoSource").value.trim();
    if (!title || !body || !source) {
      ecoCoverage.className = "empty";
      ecoCoverage.textContent = "A fact needs a title, a body and a source.";
      return;
    }
    fetch("/ecosystem/facts", {
      method: "POST",
      headers: apiHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({
        topic: document.getElementById("ecoTopic").value,
        title: title,
        body: body,
        source: source
      })
    })
      .then(function (response) {
        if (!response.ok) {
          return response.json().then(function (b) {
            ecoCoverage.className = "empty";
            ecoCoverage.textContent = typeof b.detail === "string" ? b.detail : "Could not store that fact.";
          });
        }
        document.getElementById("ecoTitle").value = "";
        document.getElementById("ecoBody").value = "";
        document.getElementById("ecoSource").value = "";
        loadCoverage();
      })
      .catch(function () {
        ecoCoverage.className = "empty";
        ecoCoverage.textContent = "Could not reach the API.";
      });
  });

  ecoPanel.addEventListener("toggle", function () {
    if (ecoPanel.open) loadCoverage();
  });

  var eyePanel = document.getElementById("eyePanel");
  var eyeText = document.getElementById("eyeText");
  var eyeVideo = document.getElementById("eyeVideo");
  var eyeStream = null;

  function eyeStop() {
    if (eyeStream) {
      eyeStream.getTracks().forEach(function (track) { track.stop(); });
      eyeStream = null;
    }
    eyeVideo.srcObject = null;
    eyeVideo.style.display = "none";
  }

  function eyeLook() {
    if (!document.getElementById("eyeConsent").checked) {
      eyeText.className = "empty";
      eyeText.textContent = "Tick Allow the camera first.";
      return;
    }
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      eyeText.className = "empty";
      eyeText.textContent = "This browser has no camera access.";
      return;
    }

    var start = eyeStream
      ? Promise.resolve()
      : navigator.mediaDevices.getUserMedia({ video: true }).then(function (stream) {
          eyeStream = stream;
          eyeVideo.srcObject = stream;
          eyeVideo.style.display = "block";
          return eyeVideo.play();
        });

    start
      .then(function () {
        var canvas = document.createElement("canvas");
        canvas.width = eyeVideo.videoWidth || 320;
        canvas.height = eyeVideo.videoHeight || 240;
        canvas.getContext("2d").drawImage(eyeVideo, 0, 0, canvas.width, canvas.height);
        var data = canvas.toDataURL("image/jpeg", 0.7).split(",")[1];
        eyeText.className = "empty";
        eyeText.textContent = "Looking…";
        return fetch("/vision/describe", {
          method: "POST",
          headers: apiHeaders({ "Content-Type": "application/json" }),
          body: JSON.stringify({ frame_base64: data, camera_consent: true })
        });
      })
      .then(function (response) {
        return response.json().then(function (body) {
          eyeText.className = response.ok ? "" : "empty";
          lastScene = response.ok ? "मी बघितलं: " + body.text : "";
          eyeText.textContent = response.ok
            ? body.text + " · " + body.model + (body.stored ? "" : " · not kept")
            : (typeof body.detail === "string" ? body.detail : "Could not look.");
        });
      })
      .catch(function () {
        eyeText.className = "empty";
        eyeText.textContent = "Could not use the camera.";
      });
  }

  var lastScene = "";

  // What it saw goes into the message box, not into the conversation: the
  // person decides whether to send it.
  // Opening the panel says whether the eyes can describe, and why not.
  eyePanel.addEventListener("toggle", function () {
    if (!eyePanel.open) return;
    fetch("/vision/status", { headers: apiHeaders() })
      .then(function (response) { return response.json(); })
      .then(function (body) {
        if (body.can_describe) return;
        eyeText.className = "empty";
        eyeText.textContent = (body.reasons || []).join(" ");
      })
      .catch(function () {});
  });

  document.getElementById("eyeForget").addEventListener("click", function () {
    fetch("/vision/forget", { method: "POST", headers: apiHeaders() })
      .then(function () {
        lastScene = "";
        eyeText.className = "empty";
        eyeText.textContent = "Forgotten. Nothing about that frame was kept.";
      })
      .catch(function () {
        eyeText.className = "empty";
        eyeText.textContent = "Could not reach the API.";
      });
  });

  function eyeFrame() {
    var canvas = document.createElement("canvas");
    canvas.width = eyeVideo.videoWidth || 320;
    canvas.height = eyeVideo.videoHeight || 240;
    canvas.getContext("2d").drawImage(eyeVideo, 0, 0, canvas.width, canvas.height);
    return canvas.toDataURL("image/jpeg", 0.7).split(",")[1];
  }

  document.getElementById("eyeAsk").addEventListener("click", function () {
    var question = document.getElementById("eyeQuestion").value.trim();
    if (!question) {
      eyeText.className = "empty";
      eyeText.textContent = "Type a question about what I should look at.";
      return;
    }
    if (!document.getElementById("eyeConsent").checked) {
      eyeText.className = "empty";
      eyeText.textContent = "Tick Allow the camera first.";
      return;
    }
    if (!eyeStream) {
      eyeText.className = "empty";
      eyeText.textContent = "Press Look once so the camera is on, then ask.";
      return;
    }
    eyeText.className = "empty";
    eyeText.textContent = "Looking and thinking…";
    fetch("/vision/ask", {
      method: "POST",
      headers: apiHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({
        frame_base64: eyeFrame(),
        camera_consent: true,
        question: question
      })
    })
      .then(function (response) {
        return response.json().then(function (body) {
          if (!response.ok) {
            eyeText.className = "empty";
            eyeText.textContent = typeof body.detail === "string" ? body.detail : "Could not answer.";
            return;
          }
          lastScene = "मी बघितलं: " + body.description;
          eyeText.className = "";
          eyeText.textContent = body.answered
            ? body.reply + " (saw: " + body.description + ")"
            : body.description + " · " + body.detail;
        });
      })
      .catch(function () {
        eyeText.className = "empty";
        eyeText.textContent = "Could not reach the API.";
      });
  });

  document.getElementById("eyeUse").addEventListener("click", function () {
    if (!lastScene) {
      eyeText.className = "empty";
      eyeText.textContent = "Look first, then use what I saw.";
      return;
    }
    var box = document.getElementById("m");
    box.value = box.value ? box.value + "\\n" + lastScene : lastScene;
    box.focus();
  });

  document.getElementById("eyeLook").addEventListener("click", eyeLook);
  document.getElementById("eyeStop").addEventListener("click", function () {
    eyeStop();
    eyeText.className = "empty";
    eyeText.textContent = "Camera stopped.";
  });

  var evtPanel = document.getElementById("evtPanel");
  var evtList = document.getElementById("evtList");
  var evtNote = document.getElementById("evtNote");

  function loadEvents() {
    fetch("/events", { headers: apiHeaders() })
      .then(function (r) {
        if (r.status === 503) {
          evtList.className = "empty";
          evtList.textContent = "Memory is off, so no events are kept.";
          return null;
        }
        return r.json();
      })
      .then(function (body) {
        if (!body) return;
        if (!body.events || !body.events.length) {
          evtList.className = "empty";
          evtList.textContent = "Nothing recorded yet.";
          return;
        }
        evtList.className = "";
        evtList.textContent = "";
        body.events.forEach(function (entry) {
          var row = document.createElement("div");
          row.className = "mem";
          var left = document.createElement("div");
          var summary = document.createElement("div");
          summary.textContent = entry.summary;
          var when = document.createElement("small");
          when.textContent = entry.occurred_at;
          left.appendChild(summary);
          left.appendChild(when);
          var del = document.createElement("button");
          del.type = "button";
          del.textContent = "Delete";
          del.addEventListener("click", function () {
            fetch("/events/" + encodeURIComponent(entry.id), { method: "DELETE", headers: apiHeaders() })
              .then(function () { loadEvents(); });
          });
          row.appendChild(left);
          row.appendChild(del);
          evtList.appendChild(row);
        });
      })
      .catch(function () {
        evtList.className = "empty";
        evtList.textContent = "Could not reach the API.";
      });
  }

  document.getElementById("evtAdd").addEventListener("click", function () {
    var summary = document.getElementById("evtSummary").value.trim();
    if (!summary) {
      evtNote.textContent = "An event needs a summary.";
      return;
    }
    fetch("/events", {
      method: "POST",
      headers: apiHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({
        summary: summary,
        occurred_at: document.getElementById("evtWhen").value.trim(),
        user_consent: true
      })
    })
      .then(function (response) {
        if (!response.ok) {
          return response.json().then(function (b) {
            evtNote.textContent = typeof b.detail === "string" ? b.detail : "Could not store that event.";
          });
        }
        document.getElementById("evtSummary").value = "";
        document.getElementById("evtWhen").value = "";
        evtNote.textContent = "Events are kept only when memory is enabled and you add them yourself.";
        loadEvents();
      })
      .catch(function () { evtNote.textContent = "Could not reach the API."; });
  });

  evtPanel.addEventListener("toggle", function () {
    if (evtPanel.open) loadEvents();
  });

  var knowPanel = document.getElementById("knowPanel");
  var knowList = document.getElementById("knowList");

  // Open one fact: the sentence in force, then the older ones, oldest first.
  function openFact(entryId, row) {
    var box = row.querySelector(".versions");
    if (box) { box.remove(); return; }

    fetch("/knowledge/item/" + encodeURIComponent(entryId), { headers: apiHeaders() })
      .then(function (r) { return r.json(); })
      .then(function (body) {
        var panel = document.createElement("div");
        panel.className = "versions";
        var now = document.createElement("small");
        now.textContent = "now: " + (body.sentence || "");
        panel.appendChild(now);

        (body.versions || []).forEach(function (version) {
          var old = document.createElement("small");
          old.className = "old";
          old.textContent = (version.checked_at || "earlier") + ": " + version.sentence;

          // Undoing a correction is still a correction: the current one is kept.
          var bringBack = document.createElement("button");
          bringBack.type = "button";
          bringBack.className = "ghost";
          bringBack.textContent = "Bring back";
          bringBack.title = "Make this the current sentence";
          bringBack.addEventListener("click", function () {
            fetch("/knowledge/item/" + encodeURIComponent(entryId) +
                  "/restore-version/" + encodeURIComponent(version.id), {
              method: "POST",
              headers: apiHeaders()
            }).then(function () { loadKnowledge(); loadAudit(); });
          });

          old.appendChild(document.createTextNode(" "));
          old.appendChild(bringBack);
          panel.appendChild(old);
        });

        if (!(body.versions || []).length) {
          var none = document.createElement("small");
          none.className = "old";
          none.textContent = "no earlier version";
          panel.appendChild(none);
        }

        row.appendChild(panel);
      })
      .catch(function () { /* leave it closed rather than pretend */ });
  }

  function loadKnowledge() {
    fetch("/knowledge", { headers: apiHeaders() })
      .then(function (r) { return r.json(); })
      .then(function (body) {
        if (!body.entries || !body.entries.length) {
          knowList.className = "empty";
          knowList.textContent = "Nothing stored yet.";
          return;
        }
        knowList.className = "";
        knowList.textContent = "";
        body.entries.forEach(function (entry) {
          var row = document.createElement("div");
          row.className = "mem";
          var left = document.createElement("div");
          var title = document.createElement("div");
          title.textContent = entry.title;
          var bodyText = document.createElement("small");
          bodyText.textContent = entry.body + (entry.source ? " · source: " + entry.source : " · no source");
          if (entry.rejected) {
            bodyText.textContent += " · rejected" +
              (entry.rejected_reason ? ": " + entry.rejected_reason : "");
          }
          title.style.cursor = "pointer";
          title.title = "Open this fact";
          title.addEventListener("click", function () { openFact(entry.id, row); });
          left.appendChild(title);
          left.appendChild(bodyText);
          var del = document.createElement("button");
          del.type = "button";
          del.textContent = "Delete";
          del.addEventListener("click", function () {
            fetch("/knowledge/" + encodeURIComponent(entry.id), { method: "DELETE", headers: apiHeaders() })
              .then(function () { loadKnowledge(); });
          });
          row.appendChild(left);
          row.appendChild(del);
          knowList.appendChild(row);
        });
      })
      .catch(function () {
        knowList.className = "empty";
        knowList.textContent = "Could not reach the API.";
      });
  }

  document.getElementById("knowAdd").addEventListener("click", function () {
    var title = document.getElementById("knowTitle").value.trim();
    var body = document.getElementById("knowBody").value.trim();
    if (!title || !body) {
      knowList.className = "empty";
      knowList.textContent = "A fact needs a title and a body.";
      return;
    }
    fetch("/knowledge", {
      method: "POST",
      headers: apiHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({
        title: title,
        body: body,
        source: document.getElementById("knowSource").value.trim()
      })
    })
      .then(function (response) {
        if (!response.ok) {
          return response.json().then(function (b) {
            knowList.className = "empty";
            knowList.textContent = typeof b.detail === "string" ? b.detail : "Could not store that fact.";
          });
        }
        document.getElementById("knowTitle").value = "";
        document.getElementById("knowBody").value = "";
        document.getElementById("knowSource").value = "";
        loadKnowledge();
      })
      .catch(function () {
        knowList.className = "empty";
        knowList.textContent = "Could not reach the API.";
      });
  });

  knowPanel.addEventListener("toggle", function () {
    if (knowPanel.open) loadKnowledge();
  });

  memPanel.addEventListener("toggle", function () {
    if (memPanel.open) loadMemories();
  });

  var actPanel = document.getElementById("actPanel");
  var actList = document.getElementById("actList");

  function act(id, verb) {
    return fetch("/actions/" + encodeURIComponent(id) + "/" + verb, { method: "POST", headers: apiHeaders() })
      .then(function (r) { return r.json().then(function (b) { return { ok: r.ok, b: b }; }); })
      .then(function (result) {
        if (!result.ok) {
          actList.className = "empty";
          actList.textContent = typeof result.b.detail === "string"
            ? result.b.detail
            : "That action could not be " + verb + "d.";
          return;
        }
        loadActions();
      });
  }

  function loadActions() {
    actList.className = "";
    actList.textContent = "Loading…";
    fetch("/actions/pending", { headers: apiHeaders() })
      .then(function (r) { return r.json().then(function (b) { return { ok: r.ok, b: b }; }); })
      .then(function (result) {
        if (!result.ok) {
          actList.className = "empty";
          actList.textContent = "Could not reach the API.";
          return;
        }
        if (!result.b.length) {
          actList.className = "empty";
          actList.textContent = "Nothing is waiting.";
          return;
        }
        actList.textContent = "";
        result.b.forEach(function (item) {
          var row = document.createElement("div");
          row.className = "mem";
          var left = document.createElement("div");
          var title = document.createElement("div");
          title.textContent = item.description;
          var meta = document.createElement("small");
          meta.textContent = item.action_type;
          left.appendChild(title);
          left.appendChild(meta);

          var buttons = document.createElement("div");
          buttons.className = "row";
          var yes = document.createElement("button");
          yes.type = "button";
          yes.textContent = "Approve";
          yes.addEventListener("click", function () { act(item.action_id, "approve"); });
          var no = document.createElement("button");
          no.type = "button";
          no.className = "ghost";
          no.textContent = "Reject";
          no.addEventListener("click", function () { act(item.action_id, "reject"); });
          buttons.appendChild(yes);
          buttons.appendChild(no);

          row.appendChild(left);
          row.appendChild(buttons);
          actList.appendChild(row);
        });

        // Approved commands are queued; this is where one is actually run.
        fetch("/device/commands", { headers: apiHeaders() })
          .then(function (response) { return response.json(); })
          .then(function (body) {
            (body.commands || []).forEach(function (command) {
              var row = document.createElement("div");
              row.className = "mem";
              var left = document.createElement("div");
              var title = document.createElement("div");
              title.textContent = "Approved: " + command.name;
              var meta = document.createElement("small");
              meta.textContent = "waiting to run";
              left.appendChild(title);
              left.appendChild(meta);

              var run = document.createElement("button");
              run.type = "button";
              run.textContent = "Run";
              run.addEventListener("click", function () {
                fetch("/device/commands/" + encodeURIComponent(command.command_id) + "/execute", {
                  method: "POST",
                  headers: apiHeaders()
                })
                  .then(function (response) { return response.json(); })
                  .then(function (result) {
                    meta.textContent = result.executed
                      ? "ran: " + JSON.stringify(result.result)
                      : (result.detail || "could not run");
                    run.disabled = true;
                  })
                  .catch(function () { meta.textContent = "could not reach the API"; });
              });

              row.appendChild(left);
              row.appendChild(run);
              actList.appendChild(row);
            });
          })
          .catch(function () {});
      })
      .catch(function () {
        actList.className = "empty";
        actList.textContent = "Could not reach the API.";
      });
  }

  actPanel.addEventListener("toggle", function () {
    if (actPanel.open) loadActions();
  });

  var STORE_KEY = "tazvera.chat.v1";
  var SESSION_KEY = "tazvera.session.v1";

  // One id per browser tab session, so follow-up questions keep the thread.
  var sessionId = (function () {
    try {
      // localStorage, not sessionStorage: the page restores the earlier turns on
      // reload, so the thread the model is given must be the same thread.
      var existing = window.localStorage.getItem(SESSION_KEY);
      if (existing) return existing;
      var fresh = "s-" + Math.random().toString(36).slice(2) + Date.now().toString(36);
      window.localStorage.setItem(SESSION_KEY, fresh);
      return fresh;
    } catch (e) {
      return "s-" + Date.now().toString(36);
    }
  })();
  var MAX_SAVED = 40;

  function savedTurns() {
    try {
      var raw = window.localStorage.getItem(STORE_KEY);
      return raw ? JSON.parse(raw) : [];
    } catch (e) {
      return [];
    }
  }

  function rememberTurn(role, text, meta) {
    var turns = savedTurns();
    turns.push({ role: role, text: text, meta: meta || "" });
    if (turns.length > MAX_SAVED) turns = turns.slice(turns.length - MAX_SAVED);
    try {
      window.localStorage.setItem(STORE_KEY, JSON.stringify(turns));
    } catch (e) {
      /* a full or blocked store must not break the chat */
    }
  }

  function clearSaved() {
    try { window.localStorage.removeItem(STORE_KEY); } catch (e) {}
  }

  // Audio-clock-locked lip sync: waveform visemes from the server, mouth driven
  // by audio.currentTime so the lips stay on the sound (not a free-running timer).
  var _speakAudio = null;
  var _speakClockTimer = null;

  function stopFaceSync() {
    if (window.speechSynthesis) { window.speechSynthesis.cancel(); }
    if (_speakClockTimer) { clearInterval(_speakClockTimer); _speakClockTimer = null; }
    if (_speakAudio) {
      try { _speakAudio.pause(); } catch (e) {}
      _speakAudio = null;
    }
    var frame = document.getElementById("faceFrame");
    if (frame && frame.contentWindow) {
      try { frame.contentWindow.postMessage({ type: "tazvera-visemes-stop" }, "*"); } catch (e) {}
    }
  }

  function driveFaceVisemes(visemes, audio) {
    var frame = document.getElementById("faceFrame");
    if (!frame || !frame.contentWindow || !visemes || !visemes.length) return;
    try {
      frame.contentWindow.postMessage({
        type: "tazvera-visemes",
        frames: visemes,
        clock: "parent"
      }, "*");
    } catch (e) { return; }
    if (_speakClockTimer) clearInterval(_speakClockTimer);
    _speakClockTimer = setInterval(function () {
      if (!audio) return;
      try {
        frame.contentWindow.postMessage({
          type: "tazvera-audio-clock",
          time_ms: Math.round((audio.currentTime || 0) * 1000)
        }, "*");
      } catch (e) {}
    }, 33);
    var clear = function () {
      if (_speakClockTimer) { clearInterval(_speakClockTimer); _speakClockTimer = null; }
      try {
        frame.contentWindow.postMessage({ type: "tazvera-visemes-stop" }, "*");
      } catch (e) {}
    };
    audio.addEventListener("ended", clear);
    audio.addEventListener("pause", function () {
      if (audio.ended || audio.paused) clear();
    });
  }

  // Every answer gets a speaker: press it to hear the same words.
  function speak(text) {
    stopFaceSync();
    return fetch("/voice/speak", {
      method: "POST",
      headers: apiHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({ text: text, language: "auto", with_visemes: true })
    })
      .then(function (response) {
        return response.json().then(function (body) { return { ok: response.ok, body: body }; });
      })
      .then(function (result) {
        if (!result.ok) {
          if (window.tazveraDeviceSpeak && window.tazveraDeviceSpeak(text)) { return { spoken: true, visemes: 0 }; }
          return { spoken: false, reason: (result.body && result.body.detail) ? String(result.body.detail) : "No voice runtime." };
        }
        if (!result.body || !result.body.audio_base64) {
          return { spoken: false, reason: "No audio in response." };
        }
        var audio = new Audio("data:audio/wav;base64," + result.body.audio_base64);
        _speakAudio = audio;
        driveFaceVisemes(result.body.visemes || [], audio);
        var play = audio.play();
        if (play && typeof play.catch === "function") {
          play.catch(function () {});
        }
        return { spoken: true, visemes: (result.body.visemes || []).length };
      })
      .catch(function () { return { spoken: false, reason: "Could not reach the voice endpoint." }; });
  }

  // --- Face presence (thinking + auto-speak) ---------------------------------
  var _thinkTimer = null;

  function faceIsOn() {
    return document.body.classList.contains("face-mode");
  }

  function faceCue(state) {
    var frame = document.getElementById("faceFrame");
    if (!frame || !frame.contentWindow || !state) return;
    try {
      frame.contentWindow.postMessage({ type: "tazvera-state", state: state }, "*");
    } catch (e) {}
  }

  function faceListeningCue() {
    if (!faceIsOn()) return;
    faceCue({
      eye_gaze_y: -0.12,
      brow_raise: 0.22,
      mouth_open: 0,
      head_pitch: -0.04
    });
  }

  function faceIdleCue() {
    if (!faceIsOn()) return;
    faceCue({
      eye_gaze_x: 0,
      eye_gaze_y: 0,
      brow_raise: 0,
      mouth_open: 0,
      head_pitch: 0,
      head_yaw: 0
    });
  }

  function stopThinkingCue() {
    if (_thinkTimer) { clearInterval(_thinkTimer); _thinkTimer = null; }
  }

  // Soft micro-motion while the model is working — not a loading spinner on the face.
  function startThinkingCue() {
    stopThinkingCue();
    if (!faceIsOn()) return;
    var t0 = Date.now();
    _thinkTimer = setInterval(function () {
      if (!faceIsOn()) { stopThinkingCue(); return; }
      var t = (Date.now() - t0) / 1000;
      faceCue({
        eye_gaze_x: Math.sin(t * 0.9) * 0.18,
        eye_gaze_y: -0.08 + Math.sin(t * 1.3) * 0.06,
        brow_raise: 0.15 + Math.sin(t * 1.1) * 0.08,
        mouth_open: 0,
        head_yaw: Math.sin(t * 0.5) * 0.05,
        head_pitch: -0.03
      });
    }, 120);
  }

  function maybeAutoSpeak(text, options) {
    options = options || {};
    if (!faceIsOn()) return;
    if (!text || !String(text).trim()) return;
    if (options.placeholder) return;
    if (options.status && options.status !== "ok") return;
    stopThinkingCue();
    speak(String(text).trim()).then(function (outcome) {
      if (!outcome || !outcome.spoken) {
        faceIdleCue();
        return;
      }
      setTimeout(faceIdleCue, 500);
    });
  }

  // --- Streaming partial presence + sentence TTS (option A) -----------------
  // Heavy full-stream TTS on every token is wrong. World-class approach:
  // 1) each chunk moves the mouth lightly (no audio yet)
  // 2) completed sentences are spoken with real visemes, queued in order
  // 3) stream end speaks only the leftover tail — never the whole reply twice
  var _speakQueue = [];
  var _speakBusy = false;
  var _streamSpeakBuf = "";
  var _streamSpokeAny = false;
  var _streamTalkTimer = null;

  function resetStreamSpeak() {
    _speakQueue = [];
    _speakBusy = false;
    _streamSpeakBuf = "";
    _streamSpokeAny = false;
    if (_streamTalkTimer) { clearTimeout(_streamTalkTimer); _streamTalkTimer = null; }
  }

  function faceStreamTalkCue(chunk) {
    if (!faceIsOn()) return;
    stopThinkingCue();
    var n = (chunk && chunk.length) ? chunk.length : 1;
    var open = Math.max(0.12, Math.min(0.55, n / 18));
    faceCue({
      mouth_open: open,
      brow_raise: 0.1,
      eye_gaze_y: -0.05,
      head_pitch: 0
    });
    if (_streamTalkTimer) clearTimeout(_streamTalkTimer);
    _streamTalkTimer = setTimeout(function () {
      if (_speakBusy) return;
      faceCue({ mouth_open: 0.05, brow_raise: 0.05 });
    }, 140);
  }

  function pumpSpeakQueue() {
    if (_speakBusy) return;
    if (!_speakQueue.length) return;
    if (!faceIsOn()) { _speakQueue = []; return; }
    _speakBusy = true;
    var next = _speakQueue.shift();
    speak(next).then(function (outcome) {
      _speakBusy = false;
      if (outcome && outcome.spoken) _streamSpokeAny = true;
      if (_speakQueue.length) {
        pumpSpeakQueue();
      } else if (!_streamSpeakBuf) {
        setTimeout(faceIdleCue, 300);
      }
    });
  }

  function enqueueSpeak(sentence) {
    var s = String(sentence || "").trim();
    if (!s) return;
    if (!faceIsOn()) return;
    _speakQueue.push(s);
    pumpSpeakQueue();
  }

  // Pull complete sentences; leave a partial tail in the buffer.
  function flushStreamSentences(finalFlush) {
    if (!faceIsOn()) return;
    var buf = _streamSpeakBuf;
    if (!buf) return;
    // Latin + Devanagari danda + newlines
    var parts = buf.split(/([.!?।]+[ \\t]*|\\n+)/);
    var out = [];
    var held = "";
    var i = 0;
    while (i < parts.length) {
      var piece = parts[i] || "";
      var sep = parts[i + 1] || "";
      if (i + 1 < parts.length) {
        out.push((piece + sep).trim());
        i += 2;
      } else {
        held = piece;
        i += 1;
      }
    }
    if (finalFlush) {
      if (held && held.trim()) out.push(held.trim());
      held = "";
    }
    _streamSpeakBuf = held;
    out.forEach(function (sentence) {
      if (sentence && sentence.trim()) enqueueSpeak(sentence.trim());
    });
  }

  function onStreamChunk(chunk) {
    if (!chunk) return;
    faceStreamTalkCue(chunk);
    _streamSpeakBuf += chunk;
    flushStreamSentences(false);
  }

  // Stream bubbles start empty; re-bind the speaker to the final text.
  function bindSpeakButton(div, text) {
    if (!div || !text) return;
    var btn = div.querySelector("button.speak");
    if (!btn) return;
    var fresh = btn.cloneNode(true);
    fresh.disabled = false;
    fresh.textContent = "🔊";
    fresh.title = "Hear this";
    btn.parentNode.replaceChild(fresh, btn);
    fresh.addEventListener("click", function () {
      fresh.disabled = true;
      speak(text).then(function (outcome) {
        fresh.disabled = false;
        if (!outcome.spoken) {
          fresh.textContent = "🔇";
          fresh.title = outcome.reason || "No voice";
        }
      });
    });
  }

  // The facts this answer leaned on, as links that open them.
  function groundingLabel(g) {
    if (!g || typeof g !== "object") return null;
    var label = g.label || "";
    var status = g.status || "";
    if (label === "SOURCE" || status === "grounded" || status === "partial") {
      return { text: status === "partial" ? "SOURCE (partial)" : "SOURCE", kind: "source" };
    }
    if (label === "UNSOURCED" || status === "ungrounded") {
      return { text: "UNSOURCED", kind: "unsourced" };
    }
    if (label === "GUESS" || status === "no_hits") {
      return { text: "GUESS", kind: "guess" };
    }
    return null;
  }

  function groundingBadge(g) {
    var info = groundingLabel(g);
    if (!info) return null;
    var el = document.createElement("span");
    el.className = "ground " + info.kind;
    el.textContent = info.text;
    if (g.matched_titles && g.matched_titles.length) {
      el.title = "Matched: " + g.matched_titles.join(", ");
    } else if (info.kind === "guess") {
      el.title = "No knowledge hits for this question";
    } else if (info.kind === "unsourced") {
      el.title = "Knowledge was available but the reply did not use it";
    }
    return el;
  }

  function sourcesFor(list) {
    if (!list || !list.length) { return null; }

    var box = document.createElement("div");
    box.className = "sources";
    var label = document.createElement("span");
    label.textContent = "From: ";
    box.appendChild(label);

    list.forEach(function (item, index) {
      var link = document.createElement("a");
      link.href = item.href || "/chain";
      link.target = "_blank";
      link.rel = "noopener";
      link.textContent = item.title || item.id;
      if (item.checked_at) { link.title = "checked " + item.checked_at; }
      if (index) { box.appendChild(document.createTextNode(" · ")); }
      box.appendChild(link);
    });

    return box;
  }

  function bubble(text, cls, meta, sources, isPlaceholder, fullMeta, grounding) {
    var div = document.createElement("div");
    div.className = "msg " + cls;
    var body = document.createElement("div");
    body.className = "body";
    body.textContent = text;
    div.appendChild(body);

    if (cls !== "me") {
      var speaker = document.createElement("button");
      speaker.type = "button";
      speaker.className = "speak";
      speaker.title = "Hear this";
      speaker.textContent = "🔊";
      speaker.addEventListener("click", function () {
        speaker.disabled = true;
        speak(body.textContent).then(function (outcome) {
          speaker.disabled = false;
          if (!outcome.spoken) {
            speaker.textContent = "🔇";
            speaker.title = outcome.reason;
          }
        });
      });

      var up = document.createElement("button");
      up.type = "button"; up.className = "act"; up.title = "Good answer"; up.textContent = "👍";

      var down = document.createElement("button");
      down.type = "button"; down.className = "act"; down.title = "Bad answer"; down.textContent = "👎";

      var copy = document.createElement("button");
      copy.type = "button"; copy.className = "act"; copy.title = "Copy"; copy.textContent = "⧉";
      copy.addEventListener("click", function () {
        var write = navigator.clipboard && navigator.clipboard.writeText
          ? navigator.clipboard.writeText(body.textContent)
          : Promise.reject(new Error("no clipboard"));
        write.then(function () { copy.textContent = "✓"; })
             .catch(function () { copy.title = "Could not copy"; });
      });

      // The verdict stays on this device: nothing about it is sent anywhere.
      function vote(verdict) {
        try { localStorage.setItem("tazvera_vote:" + text.slice(0, 60), verdict); } catch (e) {}
        up.classList.toggle("on", verdict === "up");
        down.classList.toggle("on", verdict === "down");
      }
      up.addEventListener("click", function () { vote("up"); });
      down.addEventListener("click", function () { vote("down"); });

      var actions = document.createElement("div");
      actions.className = "acts";
      actions.appendChild(speaker);
      actions.appendChild(up);
      actions.appendChild(down);
      actions.appendChild(copy);
      div.appendChild(actions);
    }
    if (meta) {
      var m = document.createElement("div");
      m.className = "meta";
      m.textContent = meta;
      // calmer meta: the line stays short, the whole detail is one hover away
      if (fullMeta) { div.title = fullMeta; }
      div.appendChild(m);
    }

    // A placeholder is labelled on the bubble itself, not in a footnote.
    if (isPlaceholder) {
      var mark = document.createElement("div");
      mark.className = "placeholderMark";
      mark.textContent = "placeholder — no model connected";
      div.insertBefore(mark, div.firstChild);
    }

    var links = sourcesFor(sources);
    if (links) { div.appendChild(links); }
    var badge = groundingBadge(grounding);
    if (badge) { div.appendChild(badge); }
    log.appendChild(div);
    log.scrollTop = log.scrollHeight;
    return div;
  }

  savedTurns().forEach(function (turn) {
    bubble(turn.text, turn.role, turn.meta);
  });

  document.getElementById("exportBtn").addEventListener("click", function () {
    fetch("/export", { headers: apiHeaders() })
      .then(function (response) {
        if (!response.ok) throw new Error("export failed");
        return response.json();
      })
      .then(function (body) {
        var blob = new Blob([JSON.stringify(body, null, 2)], { type: "application/json" });
        var link = document.createElement("a");
        link.href = URL.createObjectURL(blob);
        link.download = "tazvera-export.json";
        link.click();
        URL.revokeObjectURL(link.href);
      })
      .catch(function () { err.textContent = "Could not export. Is the API running?"; });
  });

  document.getElementById("clear-chat").addEventListener("click", function () {
    clearSaved();
    log.textContent = "";
    // The thread lives on the server too; forget it as well, or the next
    // question would still be answered with the old one in mind.
    fetch("/chat/session/" + encodeURIComponent(sessionId), { method: "DELETE", headers: apiHeaders() })
      .catch(function () {});
  });

  document.getElementById("m").addEventListener("input", autoGrow);

  // Enter sends, Shift+Enter starts a new line: what a person expects from a
  // message box, and the only way to write a paragraph without sending it.
  document.getElementById("m").addEventListener("keydown", function (event) {
    if (event.key !== "Enter" || event.shiftKey) { return; }
    event.preventDefault();
    // A held key repeats, and a repeat is not another message.
    if (event.repeat) { return; }
    if (document.getElementById("send").disabled) { return; }
    document.getElementById("send").click();
  });

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    var text = input.value.trim();
    if (!text) return;

    // The box empties first: whatever happens next, the words that were sent are
    // not left sitting in it, and the next message can be typed.
    input.value = "";
    autoGrow();
    input.focus();
    err.textContent = "";
    bubble(text, "me", null);
    try { rememberTurn("me", text, ""); } catch (e) { /* a blocked store must not stop the send */ }
    // The cues are decoration: a cue that throws must never stop the message.
    try { faceListeningCue(); } catch (e) {}
    try { startThinkingCue(); } catch (e) {}
    // A send that failed earlier must not wedge the page for ever.
    send.disabled = true;

    // The words appear as they are written. If the stream cannot start, the
    // full answer is asked for the old way, so nothing is lost.
    var streamBubble = bubble("", "bot", "");
    var streamed = "";
    var streamFailed = false;
    resetStreamSpeak();

    // A stream that never starts must not leave Send dead forever: after a
    // minute with nothing, the ordinary answer is asked for instead.
    var streamGuard = null;
    var streamController = (typeof AbortController === "function") ? new AbortController() : null;
    if (streamController) {
      streamGuard = setTimeout(function () { streamController.abort(); }, 60000);
    }

    fetch("/chat/stream", {
      method: "POST",
      signal: streamController ? streamController.signal : undefined,
      headers: apiHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({
        message: text,
        language: lang.value,
        remember: remember.checked,
        persona: persona.value,
        session_id: sessionId
      })
    })
      .then(function (response) {
        if (!response.ok || !response.body) throw new Error("no stream");
        var reader = response.body.getReader();
        var decoder = new TextDecoder();

        function pump() {
          return reader.read().then(function (step) {
            if (step.done) return;
            streamed += decoder.decode(step.value, { stream: true });
            var lines = streamed.split("\\n\\n");
            streamed = lines.pop();
            lines.forEach(function (block) {
              var line = block.trim();
              if (line.indexOf("data: ") !== 0) return;
              var payload = line.slice(6);
              if (payload === "[DONE]") return;
              try {
                var event = JSON.parse(payload);
                if (event.error) { streamFailed = true; return; }
                if (event.chunk) {
                  streamBubble.querySelector(".body").textContent += event.chunk;
                  log.scrollTop = log.scrollHeight;
                  try { if (typeof onStreamChunk === "function") onStreamChunk(event.chunk); } catch (e) {}
                }
                if (event.done) {
                  streamBubble._grounding = event.grounding || null;
                  streamBubble._sources = event.sources || null;
                }
              } catch (error) { /* a partial line waits for the next read */ }
            });
            return pump();
          });
        }
        return pump();
      })
      .then(function () {
        if (streamGuard) { clearTimeout(streamGuard); }
        var said = streamBubble.querySelector(".body").textContent;
        if (streamFailed || !said) {
          streamBubble.remove();
          throw new Error("fall back");
        }
        stopThinkingCue();
        bindSpeakButton(streamBubble, said);
        var streamBadge = groundingBadge(streamBubble._grounding);
        if (streamBadge) streamBubble.appendChild(streamBadge);
        var streamLinks = sourcesFor(streamBubble._sources);
        if (streamLinks) streamBubble.appendChild(streamLinks);
        try { flushStreamSentences(true); } catch (e) {}
        // If sentence TTS already covered the reply, do not speak it all again.
        if (!_streamSpokeAny && !_speakQueue.length && !_speakBusy) {
          maybeAutoSpeak(said, { status: "ok" });
        }
        try { rememberTurn("bot", said, ""); } catch (e) {}
        send.disabled = false;
        input.focus();
      })
      .catch(function () {
        if (streamGuard) { clearTimeout(streamGuard); }
        stopThinkingCue();
        streamBubble.remove();
        startThinkingCue();
        askTheOldWay(text);
      });
  });

  function askTheOldWay(text) {
    fetch("/chat", {
      method: "POST",
      headers: apiHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({
        message: text,
        language: lang.value,
        remember: remember.checked,
        persona: persona.value,
        session_id: sessionId
      })
    })
      .then(function (response) {
        return response.json().then(function (body) {
          return { ok: response.ok, status: response.status, body: body };
        });
      })
      .then(function (result) {
        if (!result.ok) {
          var detail = result.body && result.body.detail;
          if (typeof detail === "string") {
            err.textContent = detail;
          } else if (detail && typeof detail.message === "string") {
            // A refusal carries a reason; showing "HTTP 403" would hide it.
            err.textContent = detail.message;
          } else {
            err.textContent = "HTTP " + result.status;
          }
          return;
        }
        var body = result.body;
        var meta = [body.status, body.language];
        // Auto must say what it decided, in a word a person reads, not a code.
        var languageNames = { mr: "मराठी", hi: "हिंदी", en: "English" };
        if (body.detected_primary_language) {
          var seen = languageNames[body.detected_primary_language] || body.detected_primary_language;
          meta.push(lang.value === "auto" ? "Auto → " + seen : seen);
        }
        if (typeof body.language_confidence === "number" && body.language_confidence) {
          meta.push("confidence " + body.language_confidence);
        }
        if (body.requires_approval) meta.push("needs approval");
        if (body.memory_saved) meta.push("remembered");
        if (body.persona) meta.push(body.persona);
        if (body.language_mismatch) meta.push("answer came in another language");
        if (body.self_check_issues && body.self_check_issues.length) {
          // The check found something: say it, and keep the answer visible.
          meta.push("check: " + body.self_check_issues.join("; "));
        }
        if (body.status !== "ok" && body.status !== "approval_required") {
          // A placeholder is not an answer. Say so on the bubble itself.
          meta.unshift("no model connected — this is a placeholder, not an answer");
        }
        if (body.notice) meta.push(body.notice);
        var gInfo = groundingLabel(body.grounding);
        if (gInfo) meta.push(gInfo.text);
        var cls = body.status === "ok" ? "bot" : "bot warn";
        // calmer meta: two facts on the line, the rest on hover, not a wall of words
        var shownMeta = meta.slice(0, 2).join(" · ");
        bubble(
          body.reply, cls, shownMeta, body.sources, body.placeholder, meta.join(" · "), body.grounding
        );
        rememberTurn(cls, body.reply, meta.join(" · "));
        stopThinkingCue();
        maybeAutoSpeak(body.reply, {
          status: body.status,
          placeholder: !!body.placeholder
        });
      })
      .catch(function () {
        stopThinkingCue();
        faceIdleCue();
        err.textContent = "The API did not answer. Is uvicorn still running?";
      })
      .then(function () {
        stopThinkingCue();
        send.disabled = false;
        input.focus();
      });
  }

  input.addEventListener("keydown", function (event) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      form.requestSubmit();
    }
  });

  input.focus();
</script>
<script>/*TALK_JS*/</script>
<script>/*LOOK_JS*/</script>
<script>/*MENU_JS*/</script>
</body>
</html>
"""

# The new screen's style and voice live in their own files and are put inline here.
_FACE_DIR = __import__("pathlib").Path(__file__).resolve().parent / "static" / "face"
CHAT_PAGE = CHAT_PAGE.replace("/*FACE_CSS*/", (_FACE_DIR / "ui.css").read_text(encoding="utf-8"))
CHAT_PAGE = CHAT_PAGE.replace("/*TALK_JS*/", (_FACE_DIR / "talk.js").read_text(encoding="utf-8"))
CHAT_PAGE = CHAT_PAGE.replace("/*LOOK_JS*/", (_FACE_DIR / "look.js").read_text(encoding="utf-8"))
CHAT_PAGE = CHAT_PAGE.replace("/*MENU_JS*/", (_FACE_DIR / "menu.js").read_text(encoding="utf-8"))
