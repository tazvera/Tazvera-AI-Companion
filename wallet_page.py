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
  :root { --bg:#050806; --surface:#0b100d; --line:#016b57; --text:#fff; --dim:#a3b3a8; --accent:#4cf27e; }
  * { box-sizing: border-box; }
  body { margin:0; min-height:100vh; background:var(--bg); color:var(--text);
         font-family: system-ui, "Segoe UI", "Noto Sans Devanagari", sans-serif;
         display:flex; align-items:center; justify-content:center; padding:20px; }
  .card { width:100%; max-width:420px; border:1px solid var(--line); border-radius:18px;
          background:var(--surface); padding:22px; }
  h1 { font-size:15px; margin:0 0 14px; letter-spacing:.04em; color:var(--dim); text-transform:uppercase; }
  #balance { font-size:34px; font-weight:700; margin:0 0 6px; }
  #note { font-size:13px; color:var(--dim); line-height:1.5; }
  a { color:var(--accent); text-decoration:none; font-size:13px; }
</style>
</head>
<body>
  <div class="card">
    <h1>Wallet · read only</h1>
    <p id="balance">Reading…</p>
    <p id="note"></p>
    <p><a href="/ui">Back to the companion</a></p>
  </div>
  <script>
    function keyHeaders() {
      try {
        var key = localStorage.getItem("tazvera_key") || "";
        return key ? { "X-Tazvera-Key": key } : {};
      } catch (error) { return {}; }
    }

    fetch("/wallet/balance", { headers: keyHeaders() })
      .then(function (response) {
        return response.json().then(function (body) { return { ok: response.ok, body: body }; });
      })
      .then(function (result) {
        var balance = document.getElementById("balance");
        var note = document.getElementById("note");
        if (!result.ok) {
          if (response.status === 401 || response.status === 403) {
            balance.textContent = "Key needed";
            note.innerHTML = 'Open <a href="/ui">the companion</a> and type the client key once; this page will use it.';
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
