#!/usr/bin/env python3
"""Build script: reads research/*.md → dashboard/dist/data.json"""
import json, os, re, shutil
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent.parent
RESEARCH_DIR = ROOT / "research"
DIST_DIR = Path(__file__).parent / "dist"

CATEGORIES = {
    "stocks": {
        "name": "Stocks",
        "color": "#fbbf24",
        "description": "Public market research, individual stock analysis, investment theses",
        "prompts": [
            "/last30days CNTN Canton Strategic Holdings stock thesis",
            "/last30days AI infrastructure cooling liquid cooling stocks 2026",
            "/last30days optical interconnects data center stocks Coherent Lumentum",
            "/last30days Modine Manufacturing MOD data center cooling",
            "/last30days small cap AI infrastructure picks under $500M market cap",
            "/last30days Canton Network DTCC tokenization October 2026",
            "/last30days up and coming public companies strong fundamentals 2026",
            "/last30days SanDisk flash storage AI training next play",
        ],
        "keywords": ["cntn", "canton-strategic", "microsoft", "msft",
                     "stock-investment", "public-companies", "up-and-coming-public",
                     "fidelity-investment", "cooling-stocks", "interconnect"],
    },
    "crypto": {
        "name": "Crypto Trading",
        "color": "#00ff88",
        "description": "Sentiment, altcoin rotation, macro signals, on-chain narratives",
        "prompts": [
            "/last30days BTC market sentiment",
            "/last30days ETH DeFi narrative",
            "/last30days altcoin season signals",
            "/last30days crypto macro correlation",
            "/last30days crypto whale moves",
            "/last30days SOL ecosystem updates",
            "/last30days hyperliquid perpetuals",
            "/last30days SUI ecosystem momentum",
        ],
        "keywords": ["bitcoin", "ethereum", "solana", "chainlink", "sui", "tron",
                     "hyperliquid", "render", "fed-rate", "crypto", "btc", "eth",
                     "defi", "altcoin", "rndr", "hype"],
    },
    "video_clients": {
        "name": "Video Client Acquisition",
        "color": "#4488ff",
        "description": "Brands in LA seeking video partners, buyer signals, retainer intel",
        "prompts": [
            "/last30days brand video production Los Angeles",
            "/last30days video retainer agency 2026",
            "/last30days content marketing video ROI",
            "/last30days corporate video trends 2026",
            "/last30days brand storytelling video strategy",
            "/last30days startup brand video",
        ],
        "keywords": ["video-production", "brand-video", "commercial", "content-marketing",
                     "los-angeles", "retainer", "corporate-video"],
    },
    "ntc": {
        "name": "New Terrain Creative",
        "color": "#ff8844",
        "description": "Agency positioning, pricing, differentiation, founder moves",
        "prompts": [
            "/last30days video production agency pricing 2026",
            "/last30days creative agency differentiation",
            "/last30days video production studio growth",
            "/last30days content agency retainer model",
            "/last30days filmmaker entrepreneur",
        ],
        "keywords": ["agency", "creative-agency", "terrain", "studio-growth", "retainer-model"],
    },
    "personal_brand": {
        "name": "Personal Brand",
        "color": "#cc44ff",
        "description": "Platform trends, filmmaker content strategy, what's resonating",
        "prompts": [
            "/last30days filmmaker personal brand",
            "/last30days content creator monetization 2026",
            "/last30days LinkedIn video creator",
            "/last30days filmmaker YouTube strategy",
            "/last30days creative director personal brand",
        ],
        "keywords": ["filmmaker", "personal-brand", "creator", "linkedin", "youtube-strategy",
                     "content-creator"],
    },
}

KEYWORD_FLAT = {kw: cat_key for cat_key, cat in CATEGORIES.items() for kw in cat["keywords"]}


def categorize(filename: str) -> str:
    fn = filename.lower().replace("_", "-")
    for kw, cat in KEYWORD_FLAT.items():
        if kw.replace("-", "") in fn.replace("-", ""):
            return cat
    return "crypto"


def extract_date(filename: str, content: str = ""):
    """Date a brief by its filename, else by the end of its "Date range" line,
    else by a "Research date" note. Returns YYYY-MM-DD or None."""
    m = re.search(r"(\d{4}-\d{2}-\d{2})", filename)
    if m:
        return m.group(1)
    head = content[:3000]
    m = re.search(r"Date range:\s*\d{4}-\d{2}-\d{2}\s+to\s+(\d{4}-\d{2}-\d{2})", head)
    if m:
        return m.group(1)
    m = re.search(r"Research date:\s*(\d{4}-\d{2}-\d{2})", head)
    return m.group(1) if m else None


LIBRARY_BLOCK = re.compile(
    r"<!-- last30days:library-context:start -->.*?<!-- last30days:library-context:end -->",
    re.S,
)


def display_name(stem: str) -> str:
    # Saved briefs are named <slug>-raw[-suffix][-YYYY-MM-DD].md
    name = re.sub(r"-\d{4}-\d{2}-\d{2}$", "", stem)
    name = re.sub(r"-raw(-[a-z0-9]+)?$", "", name)
    return name.replace("-", " ").title()


def main():
    DIST_DIR.mkdir(parents=True, exist_ok=True)

    files = []
    if RESEARCH_DIR.exists():
        for path in sorted(RESEARCH_DIR.glob("*.md"), reverse=True):
            content = path.read_text(encoding="utf-8", errors="replace")
            body = LIBRARY_BLOCK.sub("", content)
            preview_lines = [
                l for l in body.splitlines()
                if l.strip() and not l.startswith("#") and not l.startswith("---")
                and not l.startswith(">") and not l.startswith("-  Date")
                and not l.startswith("- Date") and not l.startswith("- Source")
                and not l.startswith("- Some sources") and not l.startswith("<!--")
            ]
            files.append({
                "filename": path.name,
                "display_name": display_name(path.stem),
                "category": categorize(path.name),
                "date": extract_date(path.name, content),
                "preview": " ".join(preview_lines[:2])[:200],
                "content": content,
            })

    # Newest first; undated briefs go last. The dashboard and its chat both
    # read this order, so fresh research shows on top and feeds the chat.
    files.sort(key=lambda f: f["filename"])
    files.sort(key=lambda f: f["date"] or "", reverse=True)

    data = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "categories": CATEGORIES,
        "files": files,
    }

    out = DIST_DIR / "data.json"
    out.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    print(f"Wrote {out} ({len(files)} files)")

    src_html = Path(__file__).parent / "index.html"
    publishable = os.environ.get("RESEARCH_PUBLIC_SUPABASE_KEY", "")
    if publishable and not re.fullmatch(r"sb_publishable_[A-Za-z0-9_-]+", publishable):
        raise ValueError("Research sync needs a publishable browser key")
    html = src_html.read_text(encoding="utf-8").replace("__RESEARCH_PUBLIC_KEY__", publishable)
    (DIST_DIR / "index.html").write_text(html, encoding="utf-8")
    print(f"Copied index.html → dist/")


if __name__ == "__main__":
    main()
