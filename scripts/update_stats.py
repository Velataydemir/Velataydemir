#!/usr/bin/env python3
"""Generate a self-contained SVG from public GitHub REST API data."""
from collections import Counter
from datetime import datetime, timezone
from html import escape
import json
import os
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

OUTPUT = Path(__file__).resolve().parents[1] / "assets/generated/stats.svg"


def get_json(path):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "AltF4-profile-stats",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token := os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    req = Request("https://api.github.com" + path, headers=headers)
    with urlopen(req, timeout=30) as response:
        return json.load(response)


def load_stats(user):
    user_path = "/users/" + quote(user, safe="")
    profile = get_json(user_path)
    repos = []
    page = 1
    while True:
        batch = get_json(f"{user_path}/repos?type=owner&per_page=100&page={page}")
        if not isinstance(batch, list):
            raise ValueError("Invalid repository data")
        repos.extend(r for r in batch if not r["private"])
        if len(batch) < 100:
            break
        page += 1
    original = [
        r for r in repos if not r["fork"] and r["name"].casefold() != user.casefold()
    ]
    languages = Counter(r["language"] for r in original if r.get("language"))
    return len(repos), len(original), sum(r["stargazers_count"] for r in original), profile["followers"], languages


def render(stats=None):
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="330" viewBox="0 0 1200 330" role="img" aria-labelledby="title">',
        '<title id="title">Herkese açık GitHub istatistikleri</title>',
        '<rect x="1" y="1" width="1198" height="328" rx="16" fill="#111216" stroke="#36363e" stroke-width="2"/>',
        '<rect x="30" y="30" width="5" height="26" rx="2" fill="#f04452"/>',
        '<g font-family="Arial, Helvetica, sans-serif">',
        '<text x="48" y="51" font-size="24" font-weight="700" fill="#fff">GITHUB ETKİNLİĞİ</text>',
        '<text x="1170" y="50" text-anchor="end" fill="#b5b6c1" font-size="15">HERKESE AÇIK VERİLER</text>',
    ]
    if stats is None:
        parts += [
            '<text x="600" y="154" text-anchor="middle" font-size="30" fill="#f3f4f6" font-weight="700">İlk iş akışı bekleniyor</text>',
            '<text x="600" y="194" text-anchor="middle" font-size="19" fill="#b5b6c1">Gerçek GitHub verileri otomatik olarak görüntülenecek.</text>',
        ]
    else:
        total, own, stars, followers, languages = stats
        for i, (label, value) in enumerate(zip(("Açık depolar", "Özgün depolar", "Özgün depo yıldızları", "Takipçiler"), (total, own, stars, followers))):
            x = 30 + i*290
            parts += [
                f'<rect x="{x}" y="74" width="270" height="95" rx="8" fill="#1e2026" stroke="#353640"/>',
                f'<text x="{x+16}" y="113" font-size="16" fill="#c3c4cb">{label}</text>',
                f'<text x="{x+16}" y="150" font-size="32" font-weight="700" fill="#f04452">{value:,}</text>',
            ]
        parts.append('<text x="30" y="198" font-size="17" font-weight="700" fill="#fff">ANA PROGRAMLAMA DİLLERİ · ÖZGÜN AÇIK DEPOLAR</text>')
        if languages:
            # Share of repositories with a primary language, not source-code byte share.
            top = sorted(languages.items(), key=lambda p: (-p[1], p[0]))
            if len(top) > 4:
                top = top[:3] + [("Diğer", sum(n for _, n in top[3:]))]
            colors = ["#f04452", "#ad273b", "#c6c7ce", "#747681"]
            total_lang = sum(languages.values())
            start = 30.0
            for i, (name, count) in enumerate(top):
                width = 1140 * count / total_lang
                parts.append(f'<rect x="{start:.3f}" y="211" width="{width:.3f}" height="16" fill="{colors[i]}"/>')
                start += width
                label = escape(name if len(name) <= 21 else name[:20] + "…")
                x = 30 + i*285
                parts.append(f'<rect x="{x}" y="248" width="10" height="10" rx="2" fill="{colors[i]}"/>')
                parts.append(f'<text x="{x+17}" y="258" font-size="15" fill="#e5e7eb">{label} · {count}</text>')
        else:
            parts.append('<text x="30" y="235" font-size="18" fill="#b5b6c1">Özgün açık depolarda henüz ana dil verisi yok.</text>')
        parts.append(f'<text x="30" y="302" font-size="14" fill="#b5b6c1">Güncelleme: {datetime.now(timezone.utc):%Y-%m-%d} UTC · Özgün depo ölçümlerine fork ve profil deposu dahil değildir.</text>')
    parts.append('</g></svg>')
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    user = os.environ.get("PROFILE_USER", "Velataydemir")
    svg = render(load_stats(user))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(svg, encoding="utf-8")
