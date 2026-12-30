"""The chain door: what is documented, and what is not.

No chat here. A person asking about our chain should first see which topics have
a sourced fact and which are still empty, because an empty topic is the honest
answer to half the questions.
"""

from html import escape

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
  :root {{ color-scheme:dark; --bg:#07130f; --surface:#0d1d16; --surface-2:#132a20;
    --line:#28513d; --text:#f2f7f3; --dim:#a8bdb0; --accent:#65e6a0; --warning:#f2a36b;
    --radius:22px; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; min-height:100vh; min-height:100dvh; background:
    radial-gradient(ellipse at 50% 0%, #153b29 0, transparent 48%), var(--bg);
    color:var(--text); font-family:system-ui,"Segoe UI","Noto Sans Devanagari",sans-serif;
    display:flex; flex-direction:column; align-items:center; padding:clamp(16px,4vw,36px); }}
  .card {{ width:min(100%,640px); border:1px solid var(--line); border-radius:var(--radius);
    background:linear-gradient(155deg,rgba(19,42,32,.98),rgba(9,24,17,.98));
    padding:clamp(20px,4vw,32px); box-shadow:0 24px 70px rgba(0,0,0,.28); }}
  h1 {{ font-size:clamp(17px,3vw,20px); margin:0 0 8px; letter-spacing:.025em; color:var(--text); }}
  h2 {{ font-size:14px; margin:24px 0 10px; color:var(--accent); letter-spacing:.04em; }}
  #coverage {{ font-size:14px; color:var(--dim); margin:0 0 22px; line-height:1.6; }}
  ul {{ list-style:none; margin:0; padding:0; display:grid; gap:9px; }}
  li {{ display:flex; align-items:center; justify-content:space-between; gap:16px;
    min-width:0; font-size:14px; line-height:1.5; padding:12px 14px;
    border:1px solid rgba(101,230,160,.13); border-radius:13px; background:rgba(4,15,10,.34); }}
  li span:first-child {{ min-width:0; overflow-wrap:anywhere; text-transform:capitalize; }}
  li span:last-child {{ flex:0 0 auto; color:var(--accent); font-size:12px; font-weight:650; text-align:right; }}
  li.empty {{ border-color:rgba(168,189,176,.13); }}
  li.empty span:last-child {{ color:var(--dim); }}
  li.stale {{ border-color:rgba(242,163,107,.5); }}
  li.stale span:last-child {{ color:var(--warning); }}
  .agree,.store,.disagree {{ margin:12px 0 0; padding:12px 14px; border-radius:12px;
    background:var(--surface-2); color:var(--dim); font-size:13px; line-height:1.55; }}
  .disagree {{ border-left:3px solid var(--warning); color:var(--text); }}
  .store {{ border-left:3px solid var(--accent); }}
  a {{ color:var(--accent); text-decoration:none; font-size:14px; font-weight:650; }}
  a:hover {{ text-decoration:underline; text-underline-offset:4px; }}
  a:focus-visible {{ outline:2px solid var(--accent); outline-offset:4px; }}
  .foot {{ margin-top:24px; padding-top:18px; border-top:1px solid var(--line); }}
  @media(max-width:420px) {{ li {{ align-items:flex-start; flex-direction:column; gap:4px; }} li span:last-child {{ text-align:left; }} }}
  @media(prefers-reduced-motion:reduce) {{ *,*::before,*::after {{ scroll-behavior:auto!important; animation:none!important; transition:none!important; }} }}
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
        label = escape(str(reading.get("label", "reading")))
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
