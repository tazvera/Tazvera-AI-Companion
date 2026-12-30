"""The wallet door: one number, and the word read-only.

No send button, no key, no chart. If the endpoint is not configured the page
says which setting is missing instead of showing an empty box.
"""

WALLET_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Tazvera — Wallet</title>
<style>
  :root {
    color-scheme: dark;
    --bg: #07130f; --surface: #0d1d16; --surface-raised: #12291e;
    --line: #28513d; --text: #f2f7f3; --dim: #a8bdb0;
    --accent: #65e6a0; --accent-strong: #b4f5ce; --warning: #f2a36b;
    --radius-card: 24px; --shadow-card: 0 24px 70px rgba(0,0,0,.32);
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; min-height: 100vh; min-height: 100dvh;
    background: radial-gradient(ellipse at 50% 0%, #153b29 0, transparent 52%), var(--bg);
    color: var(--text); font-family: system-ui, "Segoe UI", "Noto Sans Devanagari", sans-serif;
    display: grid; place-items: center; padding: clamp(16px, 4vw, 36px);
  }
  .card {
    width: min(100%, 480px); border: 1px solid var(--line); border-radius: var(--radius-card);
    background: linear-gradient(155deg, rgba(18,41,30,.98), rgba(9,24,17,.98));
    padding: clamp(22px, 5vw, 34px); box-shadow: var(--shadow-card);
  }
  .eyebrow { display:flex; align-items:center; gap:9px; color:var(--accent); font-size:12px;
    font-weight:700; letter-spacing:.12em; text-transform:uppercase; margin-bottom:14px; }
  .eyebrow::before { content:""; width:8px; height:8px; border-radius:50%; background:var(--accent); box-shadow:0 0 18px rgba(101,230,160,.55); }
  h1 { font-size:clamp(16px, 3vw, 19px); margin:0 0 22px; letter-spacing:.04em; color:var(--dim); text-transform:uppercase; }
  #balance { font-size:clamp(32px, 8vw, 44px); line-height:1.12; font-weight:750; letter-spacing:-.035em; overflow-wrap:anywhere; margin:0 0 12px; }
  #note { font-size:14px; color:var(--dim); line-height:1.65; margin:0; }
  .foot { border-top:1px solid rgba(168,189,176,.16); margin-top:24px; padding-top:18px; }
  a { color:var(--accent-strong); text-decoration:none; font-size:14px; font-weight:650; }
  a:hover { text-decoration:underline; text-underline-offset:4px; }
  a:focus-visible { outline:2px solid var(--accent); outline-offset:4px; border-radius:4px; }
  @media (max-width: 360px) { .card { border-radius:18px; } #balance { font-size:30px; } }
  @media (prefers-reduced-motion: reduce) { *, *::before, *::after { scroll-behavior:auto !important; animation:none !important; transition:none !important; } }
</style>
</head>
<body>
  <main class="card" aria-labelledby="wallet-title">
    <div class="eyebrow">Tazvera · wallet overview</div>
    <h1 id="wallet-title">Wallet · read only</h1>
    <p id="balance" role="status" aria-live="polite">Reading balance…</p>
    <p id="note" aria-live="polite">Connecting to the local wallet reader.</p>
    <div class="foot"><a href="/ui">Back to the companion</a></div>
  </main>
  <script>
    function keyHeaders() {
      try {
        var key = localStorage.getItem("tazvera_key") || "";
        return key ? { "X-Tazvera-Key": key } : {};
      } catch (error) { return {}; }
    }

    fetch("/wallet/balance", { headers: keyHeaders() })
      .then(function (response) {
        return response.json().then(function (body) { return { ok: response.ok, status: response.status, body: body }; });
      })
      .then(function (result) {
        var balance = document.getElementById("balance");
        var note = document.getElementById("note");
        if (!result.ok) {
          if (result.status === 401 || result.status === 403) {
            balance.textContent = "Key needed";
            note.textContent = "Open the companion and enter the client key in Settings, then reload this page.";
            return;
          }
          balance.textContent = "Not connected";
          note.textContent = String(result.body.detail || "No wallet endpoint is configured.");
          return;
        }
        balance.textContent = result.body.balance + " " + result.body.symbol;
        note.textContent = result.body.net + " · read " +
          (result.body.fetched_at || "").slice(11, 19) + " UTC · nothing can be sent from here";
      })
      .catch(function () {
        document.getElementById("balance").textContent = "Not reachable";
        document.getElementById("note").textContent = "The local server did not answer.";
      });
  </script>
</body>
</html>
"""
