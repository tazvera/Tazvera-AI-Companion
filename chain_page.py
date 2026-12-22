"""The chain door: what is documented, and what is not.

No chat here. A person asking about our chain should first see which topics have
a sourced fact and which are still empty, because an empty topic is the honest
answer to half the questions.
"""

from chain_intelligence import staleness
from ecosystem import TOPICS

# Words this page must never use about itself. Written down in
# docs/CHAIN-PAGE-CLAIMS.md, and checked by a test on the rendered page.
FORBIDDEN_CLAIMS = (
    "live feed",
    "real-time",
    "real time",
    "streaming",
    "audited",
    "mainnet ready",
    "production ready",
    "verified by the network",
    "guaranteed",
    "risk-free",
    "profit",
    "apy",
)

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Tazvera — Chain</title>
<style>
  :root {{ --bg:#050806; --surface:#0b100d; --line:#016b57; --text:#fff; --dim:#a3b3a8; --accent:#4cf27e; }}
  * {{ box-sizing: border-box; }}
  body {{ margin:0; min-height:100vh; background:var(--bg); color:var(--text);
         font-family: system-ui, "Segoe UI", "Noto Sans Devanagari", sans-serif;
         display:flex; align-items:flex-start; justify-content:center; padding:22px; }}
  .card {{ width:100%; max-width:520px; border:1px solid var(--line); border-radius:18px;
          background:var(--surface); padding:22px; }}
  h1 {{ font-size:15px; margin:0 0 4px; letter-spacing:.04em; color:var(--dim); text-transform:uppercase; }}
  #coverage {{ font-size:14px; color:var(--dim); margin:0 0 16px; }}
  ul {{ list-style:none; margin:0; padding:0; display:flex; flex-direction:column; gap:8px; }}
  li {{ display:flex; justify-content:space-between; gap:12px; font-size:14px;
        border-bottom:1px solid rgba(1,107,87,.4); padding-bottom:6px; }}
  li span:last-child {{ color:var(--accent); }}
  li.empty span:last-child {{ color:var(--dim); }}
  a {{ color:var(--accent); text-decoration:none; font-size:13px; }}
  .foot {{ margin-top:16px; }}
</style>
</head>
<body>
  
    {readings}
    {disagreements}
    {store}
<div class="card">
    <h1>Chain · sourced facts only</h1>
    <p id="coverage">Reading…</p>
    <ul id="topics">{items}</ul>
    <p class="foot"><a href="/ui">Ask the companion</a></p>
  </div>
  <script>
    function keyHeaders() {{
      try {{
        var key = localStorage.getItem("tazvera_key") || "";
        return key ? {{ "X-Tazvera-Key": key }} : {{}};
      }} catch (error) {{ return {{}}; }}
    }}

    fetch("/ecosystem/eval?set=chain", {{ headers: keyHeaders() }})
      .then(function (r) {{ return r.json(); }})
      .then(function (body) {{
        document.getElementById("coverage").textContent =
          body.answered + " of " + body.total + " questions answered from a sourced fact";
      }})
      .catch(function () {{
        document.getElementById("coverage").textContent = "Could not read the coverage.";
      }});
  </script>
</body>
</html>
"""


def readings_block(readings) -> str:
    """How old each reading on this page is.

    A chain page is a photograph, not a live feed. Saying how old the photograph
    is the difference between a fact and a guess.
    """
    if not readings:
        return ""

    lines = []
    for reading in readings:
        label = str(reading.get("label", "reading"))
        report = staleness(reading.get("fetched_at", ""))
        age = report.get("age_seconds")
        css = "stale" if report.get("stale") else ""
        when = (
            "no readable time"
            if age is None
            else (f"{age} seconds ago" if age < 120 else f"{age // 60} minutes ago")
        )
        lines.append(
            f'<li class="{css}"><span>{label}</span><span>{when}</span></li>'
        )

    return (
        '<h2>Age of these readings</h2>\n'
        '    <ul class="readings">\n      ' + "\n      ".join(lines) + "\n    </ul>"
    )


def disagreements_block(count: int) -> str:
    """How many pairs of facts disagree. Zero is a fact worth printing too."""
    if count <= 0:
        return '<p class="agree">No two facts disagree on a number.</p>'
    return (
        f'<p class="disagree">{count} pair{"s" if count != 1 else ""} of facts '
        "disagree on a number. Both are kept; neither is guessed to be right.</p>"
    )


def store_block(usage: dict | None) -> str:
    """How full the fact store is: a number to act on before it refuses."""
    if not usage:
        return ""
    return (
        f'<p class="store">{usage.get("used", 0)} of {usage.get("limit", 0)} facts '
        f'({usage.get("percent", 0)}%). '
        f'{usage.get("free", 0)} places left.</p>'
    )


def render(
    counts: dict,
    readings=None,
    disagreements: int = 0,
    usage: dict | None = None,
) -> str:
    items = []
    for topic in TOPICS:
        number = int(counts.get(topic, 0))
        css = "empty" if number == 0 else ""
        label = "no sourced fact yet" if number == 0 else f"{number} fact{'s' if number != 1 else ''}"
        items.append(f'<li class="{css}"><span>{topic}</span><span>{label}</span></li>')
    return TEMPLATE.format(
        items="\n      ".join(items),
        readings=readings_block(readings or []),
        disagreements=disagreements_block(disagreements),
        store=store_block(usage),
    )
