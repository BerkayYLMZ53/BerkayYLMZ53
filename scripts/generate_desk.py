import html
import json
import os
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone

USERNAME = "BerkayYLMZ53"
NEON_TEXT = "Berkay YILMAZ"
CITY_NAME = "DUZCE"
LAT, LON = 40.8438, 31.1565
OUTPUT_PATH = "assets/desk.svg"

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")

LANG_COLORS = {
    "Python": "#3572A5",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "C#": "#178600",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "SQL": "#e38c00",
    "Jupyter Notebook": "#DA5B0B",
    "Java": "#b07219",
    "C++": "#f34b7d",
    "Shell": "#89e051",
}


def fetch_json(url, github=False):
    headers = {"User-Agent": "LoFi-Desk-SVG-Generator"}
    if github and GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_weather():
    try:
        url = (
            f"https://api.open-meteo.com/v1/forecast?"
            f"latitude={LAT}&longitude={LON}"
            f"&current=temperature_2m,weather_code,is_day&timezone=Europe%2FIstanbul"
        )
        data = fetch_json(url)["current"]
        return {
            "temp": round(data["temperature_2m"]),
            "code": int(data["weather_code"]),
            "is_day": bool(data["is_day"]),
        }
    except Exception:
        return {"temp": 12, "code": 0, "is_day": False}


def get_github_data(tr_today_str):
    commits = []
    stats = {"repos": 0, "stars": 0, "followers": 0}
    lang_counts = Counter()
    committed_today = False

    try:
        user = fetch_json(f"https://api.github.com/users/{USERNAME}", github=True)
        stats["repos"] = user.get("public_repos", 0)
        stats["followers"] = user.get("followers", 0)

        repos = fetch_json(
            f"https://api.github.com/users/{USERNAME}/repos?per_page=100&sort=updated",
            github=True,
        )
        for r in repos:
            stats["stars"] += r.get("stargazers_count", 0)
            lang = r.get("language")
            if lang:
                lang_counts[lang] += 1

        events = fetch_json(
            f"https://api.github.com/users/{USERNAME}/events/public?per_page=30",
            github=True,
        )
        for ev in events:
            if ev.get("type") == "PushEvent":
                created_at = ev.get("created_at", "")
                if created_at.startswith(tr_today_str):
                    committed_today = True
                repo_name = ev["repo"]["name"].split("/")[-1]
                for c in ev.get("payload", {}).get("commits", []):
                    msg = c.get("message", "").splitlines()[0]
                    line = f"{repo_name}: {msg}"
                    commits.append(line[:33] + ("…" if len(line) > 33 else ""))
                    if len(commits) >= 4:
                        break
            if len(commits) >= 4:
                break
    except Exception:
        pass

    if not commits:
        commits = [
            "init: data-lab workspace",
            "feat: train lightgbm pipeline",
            "refactor: sql star schema",
            "docs: update profile desk",
        ]

    top_langs = [lang for lang, _ in lang_counts.most_common(6)]
    if not top_langs:
        top_langs = ["Python", "SQL", "C#", "JavaScript", "HTML", "CSS"]

    book_colors = [LANG_COLORS.get(l, "#64748b") for l in top_langs]
    return commits, stats, book_colors, committed_today


def weather_scene(weather, hour):
    code = weather["code"]
    is_rain = code in {51, 53, 55, 61, 63, 65, 80, 81, 82, 95, 96, 99}
    is_snow = code in {71, 73, 75, 77, 85, 86}
    is_blue_hour = 6 <= hour <= 7 or 17 <= hour <= 19

    if is_blue_hour:
        sky_top, sky_bot = "#162447", "#e47a51"
        label = "BLUE HOUR"
    elif weather["is_day"]:
        sky_top, sky_bot = "#2b6cb0", "#90cdf4"
        label = "CLEAR"
    else:
        sky_top, sky_bot = "#090d1f", "#1a2a4c"
        label = "NIGHT"

    if is_rain:
        label = "RAIN"
    elif is_snow:
        label = "SNOW"

    lamp_on = (not weather["is_day"]) or is_rain or is_snow or is_blue_hour

    particles = ""
    if is_rain:
        for i, x in enumerate([52, 82, 112, 142, 172, 202, 228, 68, 128, 188]):
            delay = (i * 0.22) % 1.6
            particles += (
                f'<rect x="{x}" y="34" width="2" height="9" fill="#7dd3fc" opacity="0.75">'
                f'<animate attributeName="y" values="34;179" dur="1.1s" begin="{delay:.2f}s" repeatCount="indefinite"/>'
                f"</rect>"
            )
    elif is_snow:
        for i, x in enumerate([50, 80, 110, 140, 170, 200, 226, 65, 125, 185]):
            delay = (i * 0.35) % 2.4
            particles += (
                f'<rect x="{x}" y="34" width="3.5" height="3.5" fill="#f8fafc" opacity="0.9">'
                f'<animate attributeName="y" values="34;179" dur="2.8s" begin="{delay:.2f}s" repeatCount="indefinite"/>'
                f"</rect>"
            )
    elif not weather["is_day"]:
        for i, (x, y) in enumerate([(58, 56), (98, 48), (145, 70), (188, 52), (222, 84), (82, 92)]):
            dur = 2.2 + (i % 3) * 0.7
            particles += (
                f'<rect x="{x}" y="{y}" width="2.5" height="2.5" fill="#fef08a">'
                f'<animate attributeName="opacity" values="0.2;1;0.2" dur="{dur:.1f}s" repeatCount="indefinite"/>'
                f"</rect>"
            )

    celestial = (
        '<circle cx="205" cy="66" r="13" fill="#fde047" opacity="0.9"/>'
        if weather["is_day"]
        else f'<circle cx="205" cy="66" r="11" fill="#e2e8f0"/><circle cx="210" cy="62" r="9" fill="{sky_top}"/>'
    )

    return sky_top, sky_bot, label, celestial, particles, lamp_on


def build_svg():
    tr_now = datetime.now(timezone(timedelta(hours=3)))
    tr_today_str = tr_now.strftime("%Y-%m-%d")

    weather = get_weather()
    commits, stats, book_colors, committed_today = get_github_data(tr_today_str)
    sky_top, sky_bot, w_label, celestial, particles, lamp_on = weather_scene(weather, tr_now.hour)

    led_color = "#22c55e" if committed_today else "#f59e0b"
    lamp_glow_opacity = "0.28" if lamp_on else "0"
    lamp_bulb_color = "#fbbf24" if lamp_on else "#475569"

    commit_lines = ""
    for idx, line in enumerate(commits):
        y = 164 + idx * 19
        safe = html.escape(line)
        commit_lines += (
            f'<text x="294" y="{y}" font-size="10.2" fill="#94a3b8" font-family="monospace">'
            f'<tspan fill="#38bdf8">&gt;</tspan> {safe}</text>'
        )

    books = ""
    for idx, color in enumerate(book_colors):
        bx = 298 + idx * 17
        bh = 26 + (idx % 3) * 5
        by = 72 - bh
        books += f'<rect x="{bx}" y="{by}" width="13" height="{bh}" rx="1" fill="{color}" opacity="0.92"/>'

    time_str = tr_now.strftime("%H:%M")
    temp_str = f"{weather['temp']}°C"

    svg = f"""<svg width="900" height="430" viewBox="0 0 900 430" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="wall" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#111424"/>
      <stop offset="100%" stop-color="#191d33"/>
    </linearGradient>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{sky_top}"/>
      <stop offset="100%" stop-color="{sky_bot}"/>
    </linearGradient>
    <radialGradient id="lampGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fb923c" stop-opacity="{lamp_glow_opacity}"/>
      <stop offset="100%" stop-color="#fb923c" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="ledGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{led_color}" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="{led_color}" stop-opacity="0"/>
    </radialGradient>
    <filter id="neonBlur" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="2.5" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <clipPath id="winClip">
      <rect x="36" y="34" width="210" height="145" rx="4"/>
    </clipPath>
    <style>
      .cursor {{ animation: blink 1s step-end infinite; }}
      .rgb {{ animation: rgbGlow 7s linear infinite; }}
      .steam1 {{ animation: rise 3.4s ease-in-out infinite; }}
      .steam2 {{ animation: rise 3.4s ease-in-out 1.6s infinite; }}
      .curve {{ stroke-dasharray: 200; stroke-dashoffset: 200; animation: draw 4.5s ease-in-out infinite; }}
      .fan1 {{ transform-origin: 812px 194px; animation: spin 4s linear infinite; }}
      .fan2 {{ transform-origin: 812px 248px; animation: spin 4s linear infinite; }}
      .zzz1 {{ animation: floatZ 3.6s ease-in-out infinite; }}
      .zzz2 {{ animation: floatZ 3.6s ease-in-out 1.2s infinite; }}
      .zzz3 {{ animation: floatZ 3.6s ease-in-out 2.4s infinite; }}
      .eq1 {{ animation: eqBar 1.1s ease-in-out infinite; }}
      .eq2 {{ animation: eqBar 0.8s ease-in-out 0.2s infinite; }}
      .eq3 {{ animation: eqBar 1.3s ease-in-out 0.4s infinite; }}
      .eq4 {{ animation: eqBar 0.9s ease-in-out 0.1s infinite; }}
      .neon {{ animation: neonPulse 5s ease-in-out infinite; }}
      @keyframes blink {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0; }} }}
      @keyframes rgbGlow {{
        0% {{ fill: #38bdf8; }} 33% {{ fill: #a855f7; }} 66% {{ fill: #ec4899; }} 100% {{ fill: #38bdf8; }}
      }}
      @keyframes rise {{
        0% {{ transform: translateY(0px); opacity: 0; }}
        40% {{ opacity: 0.6; }}
        100% {{ transform: translateY(-20px); opacity: 0; }}
      }}
      @keyframes draw {{
        0% {{ stroke-dashoffset: 200; }}
        60%, 85% {{ stroke-dashoffset: 0; }}
        100% {{ stroke-dashoffset: -200; }}
      }}
      @keyframes spin {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
      @keyframes floatZ {{
        0% {{ transform: translate(0px, 0px); opacity: 0; }}
        35% {{ opacity: 0.85; }}
        100% {{ transform: translate(10px, -22px); opacity: 0; }}
      }}
      @keyframes eqBar {{
        0%, 100% {{ transform: scaleY(0.3); }}
        50% {{ transform: scaleY(1); }}
      }}
      @keyframes neonPulse {{
        0%, 100% {{ opacity: 0.95; }}
        50% {{ opacity: 0.72; }}
      }}
    </style>
  </defs>

  <!-- Oda Duvarı & Arka Plan Işıkları -->
  <rect width="900" height="430" rx="14" fill="url(#wall)"/>
  <circle cx="135" cy="255" r="165" fill="url(#lampGlow)"/>
  <ellipse cx="480" cy="200" rx="240" ry="110" fill="url(#ledGlow)"/>

  <!-- Pencere (Canlı Hava Durumu & Saat) -->
  <rect x="30" y="28" width="222" height="157" rx="6" fill="#272c47"/>
  <g clip-path="url(#winClip)">
    <rect x="36" y="34" width="210" height="145" fill="url(#sky)"/>
    {celestial}
    <path d="M36 179 L36 142 L56 142 L56 152 L76 152 L76 128 L100 128 L100 155 L125 155 L125 135 L152 135 L152 150 L185 150 L185 124 L215 124 L215 145 L246 145 L246 179 Z" fill="#0f172a" opacity="0.85"/>
    {particles}
    <rect x="139" y="34" width="5" height="145" fill="#272c47"/>
    <rect x="36" y="106" width="210" height="5" fill="#272c47"/>
  </g>
  <rect x="40" y="157" width="202" height="18" rx="3" fill="#0f172a" opacity="0.76"/>
  <text x="48" y="169" font-size="9.2" fill="#e2e8f0" font-family="monospace">{CITY_NAME} · {temp_str} · {w_label} · {time_str}</text>

  <!-- Üst Raf (Dil Kitapları + Retro CD Kutuları + Die-Cast Araba + Bitki) -->
  <rect x="285" y="72" width="310" height="8" rx="2" fill="#334155"/>
  {books}
  <!-- Retro CD / Oyun Kutuları -->
  <rect x="412" y="48" width="7" height="24" rx="1" fill="#e2e8f0"/>
  <rect x="414" y="51" width="3" height="18" fill="#38bdf8"/>
  <rect x="421" y="48" width="7" height="24" rx="1" fill="#e2e8f0"/>
  <rect x="423" y="51" width="3" height="18" fill="#f43f5e"/>
  <rect x="430" y="48" width="7" height="24" rx="1" fill="#e2e8f0"/>
  <rect x="432" y="51" width="3" height="18" fill="#a855f7"/>
  <rect x="439" y="48" width="7" height="24" rx="1" fill="#e2e8f0"/>
  <rect x="441" y="51" width="3" height="18" fill="#22c55e"/>
  <!-- Minik Piksel Die-Cast Araba -->
  <g transform="translate(468, 54)">
    <rect x="2" y="7" width="44" height="7" rx="2" fill="#ef4444"/>
    <path d="M12 7 L18 1 L33 1 L38 7 Z" fill="#991b1b"/>
    <rect x="19" y="2.5" width="12" height="4" rx="1" fill="#bae6fd" opacity="0.8"/>
    <rect x="0" y="5" width="4" height="2" fill="#1e293b"/>
    <circle cx="11" cy="15" r="3.5" fill="#0f172a" stroke="#94a3b8" stroke-width="1.2"/>
    <circle cx="37" cy="15" r="3.5" fill="#0f172a" stroke="#94a3b8" stroke-width="1.2"/>
  </g>
  <!-- Mini Saksı Bitkisi -->
  <rect x="556" y="54" width="20" height="18" rx="2" fill="#b45309"/>
  <circle cx="560" cy="48" r="6.5" fill="#22c55e"/>
  <circle cx="571" cy="46" r="7.5" fill="#16a34a"/>
  <circle cx="566" cy="41" r="5.5" fill="#4ade80"/>

  <!-- Neon Duvar Tabelası -->
  <rect x="625" y="34" width="240" height="46" rx="8" fill="#0f172a" stroke="#38bdf8" stroke-width="1.5" opacity="0.85"/>
  <text x="745" y="63" text-anchor="middle" font-size="18" fill="#38bdf8" font-family="monospace" font-weight="bold" filter="url(#neonBlur)" class="neon">{html.escape(NEON_TEXT)}</text>

  <!-- Çalışma Masası -->
  <rect x="20" y="298" width="860" height="22" rx="4" fill="#2a2438"/>
  <rect x="20" y="320" width="860" height="110" fill="#14111d"/>
  <rect x="44" y="320" width="18" height="110" fill="#211c2d"/>
  <rect x="838" y="320" width="18" height="110" fill="#211c2d"/>

  <!-- Masa Lambası (Güne/Havaya Göre Otomatik Yanar) -->
  <rect x="48" y="290" width="36" height="8" rx="2" fill="#475569"/>
  <path d="M66 290 L56 238 L92 220" fill="none" stroke="#64748b" stroke-width="5" stroke-linecap="round"/>
  <polygon points="84,214 114,226 102,238 80,228" fill="{lamp_bulb_color}"/>

  <!-- Uyuyan Piksel Kedi -->
  <g transform="translate(120, 276)">
    <!-- Gövde & Kuyruk -->
    <rect x="4" y="8" width="38" height="14" rx="7" fill="#cbd5e1"/>
    <rect x="34" y="16" width="14" height="5" rx="2.5" fill="#94a3b8"/>
    <!-- Kafa & Kulaklar -->
    <rect x="0" y="4" width="18" height="14" rx="5" fill="#e2e8f0"/>
    <polygon points="2,5 6,0 9,5" fill="#cbd5e1"/>
    <polygon points="10,5 14,0 17,5" fill="#cbd5e1"/>
    <!-- Kapalı Gözler -->
    <line x1="4" y1="11" x2="7" y2="11" stroke="#334155" stroke-width="1.5"/>
    <line x1="11" y1="11" x2="14" y2="11" stroke="#334155" stroke-width="1.5"/>
    <!-- Zzz Animasyonu -->
    <text x="16" y="0" font-size="9" fill="#94a3b8" font-family="monospace" class="zzz1">z</text>
    <text x="22" y="-5" font-size="10.5" fill="#cbd5e1" font-family="monospace" class="zzz2">Z</text>
    <text x="28" y="-10" font-size="8.5" fill="#64748b" font-family="monospace" class="zzz3">z</text>
  </g>

  <!-- Buharlı Kupa / Termos -->
  <rect x="206" y="266" width="24" height="32" rx="4" fill="#e2e8f0"/>
  <rect x="230" y="273" width="6" height="14" rx="3" fill="none" stroke="#e2e8f0" stroke-width="2.5"/>
  <rect x="211" y="250" width="3" height="10" rx="1.5" fill="#cbd5e1" class="steam1"/>
  <rect x="220" y="248" width="3" height="12" rx="1.5" fill="#cbd5e1" class="steam2"/>

  <!-- Ana Monitör (Canlı Commit Terminali + Mini Ekolayzer) -->
  <rect x="392" y="268" width="32" height="30" fill="#1e293b"/>
  <rect x="364" y="291" width="88" height="7" rx="3" fill="#334155"/>
  <rect x="275" y="118" width="265" height="150" rx="8" fill="#0f172a" stroke="#334155" stroke-width="3"/>
  <rect x="284" y="127" width="247" height="132" rx="4" fill="#090d16"/>
  <!-- Terminal Üst Bar -->
  <circle cx="296" cy="138" r="3.2" fill="#ef4444"/>
  <circle cx="307" cy="138" r="3.2" fill="#f59e0b"/>
  <circle cx="318" cy="138" r="3.2" fill="#22c55e"/>
  <text x="330" y="141" font-size="9.2" fill="#64748b" font-family="monospace">{USERNAME}@data-lab:~</text>
  <!-- Mini Müzik Ekolayzer -->
  <g transform="translate(502, 132)">
    <rect x="0" y="0" width="3" height="10" rx="1" fill="#38bdf8" style="transform-origin: 0px 10px;" class="eq1"/>
    <rect x="5" y="0" width="3" height="10" rx="1" fill="#a855f7" style="transform-origin: 5px 10px;" class="eq2"/>
    <rect x="10" y="0" width="3" height="10" rx="1" fill="#ec4899" style="transform-origin: 10px 10px;" class="eq3"/>
    <rect x="15" y="0" width="3" height="10" rx="1" fill="#38bdf8" style="transform-origin: 15px 10px;" class="eq4"/>
  </g>
  {commit_lines}
  <text x="294" y="244" font-size="10.2" fill="{led_color}" font-family="monospace">$ status: online <tspan class="cursor">█</tspan></text>

  <!-- Yan Monitör (Veri Laboratuvarı / Model Grafiği) -->
  <rect x="636" y="268" width="26" height="30" fill="#1e293b"/>
  <rect x="615" y="291" width="68" height="7" rx="3" fill="#334155"/>
  <rect x="558" y="132" width="182" height="136" rx="8" fill="#0f172a" stroke="#334155" stroke-width="3"/>
  <rect x="566" y="140" width="166" height="120" rx="4" fill="#090d16"/>
  <text x="574" y="155" font-size="9.2" fill="#38bdf8" font-family="monospace">ML LAB · LOSS / ACC</text>
  <line x1="575" y1="166" x2="722" y2="166" stroke="#1e293b" stroke-width="1"/>
  <line x1="575" y1="186" x2="722" y2="186" stroke="#1e293b" stroke-width="1"/>
  <line x1="575" y1="206" x2="722" y2="206" stroke="#1e293b" stroke-width="1"/>
  <polyline class="curve" points="575,204 599,192 624,183 648,175 672,169 697,165 721,162" fill="none" stroke="#22c55e" stroke-width="2.2"/>
  <polyline class="curve" points="575,168 599,179 624,188 648,195 672,200 697,203 721,205" fill="none" stroke="#f43f5e" stroke-width="2"/>
  <text x="574" y="229" font-size="9.2" fill="#cbd5e1" font-family="monospace">REPOS: {stats['repos']}  STARS: {stats['stars']}</text>
  <text x="574" y="245" font-size="9.2" fill="#94a3b8" font-family="monospace">FOLLOWERS: {stats['followers']}</text>

  <!-- RGB Fanlı Bilgisayar Kasası -->
  <rect x="760" y="148" width="104" height="150" rx="6" fill="#0f172a" stroke="#334155" stroke-width="2.5"/>
  <rect x="770" y="158" width="84" height="130" rx="4" fill="#090d16" stroke="#1e293b" stroke-width="1.5"/>
  <!-- Üst Fan -->
  <circle cx="812" cy="194" r="20" fill="none" stroke="#38bdf8" stroke-width="2" opacity="0.65"/>
  <g class="fan1">
    <line x1="812" y1="177" x2="812" y2="211" stroke="#64748b" stroke-width="3" stroke-linecap="round"/>
    <line x1="795" y1="194" x2="829" y2="194" stroke="#64748b" stroke-width="3" stroke-linecap="round"/>
    <circle cx="812" cy="194" r="4" class="rgb"/>
  </g>
  <!-- Alt Fan -->
  <circle cx="812" cy="248" r="20" fill="none" stroke="#a855f7" stroke-width="2" opacity="0.65"/>
  <g class="fan2">
    <line x1="812" y1="231" x2="812" y2="265" stroke="#64748b" stroke-width="3" stroke-linecap="round"/>
    <line x1="795" y1="248" x2="829" y2="248" stroke="#64748b" stroke-width="3" stroke-linecap="round"/>
    <circle cx="812" cy="248" r="4" class="rgb"/>
  </g>

  <!-- Mekanik Klavye (RGB) & Mouse -->
  <rect x="330" y="302" width="155" height="12" rx="3" fill="#0f172a"/>
  <rect x="336" y="305" width="143" height="5" rx="1.5" class="rgb" opacity="0.85"/>
  <rect x="505" y="303" width="28" height="10" rx="5" fill="#0f172a"/>
  <rect x="517" y="305" width="4" height="4" rx="1" class="rgb"/>

  <!-- Alt Bilgi Bandı -->
  <text x="450" y="366" text-anchor="middle" font-size="13.5" fill="#e2e8f0" font-family="monospace" font-weight="bold">BERKAY YILMAZ · DATA SCIENCE &amp; AI LAB</text>
  <text x="450" y="388" text-anchor="middle" font-size="10.5" fill="#64748b" font-family="monospace">Python · SQL · Machine Learning · Power BI · Auto-updated hourly via GitHub Actions</text>
</svg>
"""

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)


if __name__ == "__main__":
    build_svg()
