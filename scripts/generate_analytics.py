import json
import os
import urllib.request

USERNAME = os.environ.get("USERNAME", "BerkayYLMZ53")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 5, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""

def fetch_data():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8"),
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "github-analytics-svg",
        },
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))["data"]["user"]

def build_svg(data):
    repos = data["repositories"]
    total_repos = repos["totalCount"]
    total_stars = sum(r["stargazerCount"] for r in repos["nodes"])

    # Dil istatistikleri
    lang_sizes = {}
    lang_colors = {}
    for r in repos["nodes"]:
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            lang_sizes[name] = lang_sizes.get(name, 0) + edge["size"]
            lang_colors[name] = edge["node"]["color"] or "#38bdf8"

    top_langs = sorted(lang_sizes.items(), key=lambda x: x[1], reverse=True)[:5]
    total_bytes = sum(s for _, s in top_langs) or 1

    # Son 30 günlük katkı verisi
    cal = data["contributionsCollection"]["contributionCalendar"]
    total_contribs = cal["totalContributions"]
    all_days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    last_30 = all_days[-30:]
    max_c = max((d["contributionCount"] for d in last_30), default=1) or 1

    # Çizgi grafik koordinatları (x: 40..810, y: 155..215)
    x_start, x_end = 40, 810
    y_top, y_bottom = 155, 215
    step_x = (x_end - x_start) / max(len(last_30) - 1, 1)

    points = []
    circles = []
    for i, d in enumerate(last_30):
        x = x_start + i * step_x
        y = y_bottom - (d["contributionCount"] / max_c) * (y_bottom - y_top)
        points.append(f"{x:.1f},{y:.1f}")
        if d["contributionCount"] > 0:
            circles.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="#ffffff" stroke="#38bdf8" stroke-width="1.5"/>')

    polyline_pts = " ".join(points)
    area_pts = f"{x_start},{y_bottom} {polyline_pts} {x_end},{y_bottom}"

    # Dil çubuğu SVG parçaları
    bar_x = 340
    bar_w = 470
    lang_bars = []
    lang_labels = []
    curr_x = bar_x
    for idx, (name, size) in enumerate(top_langs):
        pct = (size / total_bytes) * 100
        w = (size / total_bytes) * bar_w
        color = lang_colors[name]
        lang_bars.append(f'<rect x="{curr_x:.1f}" y="52" width="{w:.1f}" height="10" fill="{color}"/>')
        curr_x += w

        lx = bar_x + (idx % 3) * 160
        ly = 84 + (idx // 3) * 20
        lang_labels.append(
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="4" fill="{color}"/>'
            f'<text x="{lx + 15}" y="{ly}" font-family="monospace" font-size="11" fill="#cbd5e1">{name} {pct:.1f}%</text>'
        )

    svg = f"""<svg width="850" height="245" viewBox="0 0 850 245" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="areaGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="#38bdf8" stop-opacity="0.0"/>
    </linearGradient>
    <clipPath id="barClip">
      <rect x="{bar_x}" y="52" width="{bar_w}" height="10" rx="5"/>
    </clipPath>
  </defs>

  <rect x="1" y="1" width="848" height="243" rx="8" fill="#0d1117" stroke="#1e293b" stroke-width="1.5"/>

  <!-- Sol: Özet İstatistikler -->
  <text x="30" y="34" font-family="monospace" font-size="13" font-weight="bold" fill="#38bdf8">OVERVIEW</text>
  <text x="30" y="64" font-family="monospace" font-size="12" fill="#94a3b8">Yearly Contributions:</text>
  <text x="220" y="64" font-family="monospace" font-size="13" font-weight="bold" fill="#e2e8f0">{total_contribs}</text>
  <text x="30" y="88" font-family="monospace" font-size="12" fill="#94a3b8">Public Repositories:</text>
  <text x="220" y="88" font-family="monospace" font-size="13" font-weight="bold" fill="#e2e8f0">{total_repos}</text>
  <text x="30" y="112" font-family="monospace" font-size="12" fill="#94a3b8">Total Stars Earned:</text>
  <text x="220" y="112" font-family="monospace" font-size="13" font-weight="bold" fill="#a855f7">{total_stars}</text>

  <!-- Sağ: En Çok Kullanılan Diller -->
  <text x="{bar_x}" y="34" font-family="monospace" font-size="13" font-weight="bold" fill="#a855f7">TOP LANGUAGES</text>
  <g clip-path="url(#barClip)">
    {"".join(lang_bars)}
  </g>
  {"".join(lang_labels)}

  <!-- Ayırıcı -->
  <line x1="30" y1="128" x2="820" y2="128" stroke="#1e293b" stroke-width="1"/>

  <!-- Alt: Son 30 Günlük Katkı Grafiği -->
  <text x="30" y="146" font-family="monospace" font-size="11.5" font-weight="bold" fill="#38bdf8">LAST 30 DAYS ACTIVITY</text>
  <text x="810" y="146" text-anchor="end" font-family="monospace" font-size="10.5" fill="#64748b">Auto-generated via GitHub Actions</text>

  <line x1="{x_start}" y1="{y_bottom}" x2="{x_end}" y2="{y_bottom}" stroke="#1e293b" stroke-width="1"/>
  <polygon points="{area_pts}" fill="url(#areaGrad)"/>
  <polyline points="{polyline_pts}" fill="none" stroke="#38bdf8" stroke-width="2.2" stroke-linejoin="round"/>
  {"".join(circles)}
</svg>
"""
    os.makedirs("assets", exist_ok=True)
    with open("assets/analytics.svg", "w", encoding="utf-8") as f:
        f.write(svg)

if __name__ == "__main__":
    user_data = fetch_data()
    build_svg(user_data)
