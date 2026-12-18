#!/usr/bin/env python3
"""
Генератор SEO-страниц для printrestart.ru
Структура:
  /instruction/              — общая инструкция (НЕ ГЕНЕРИРУЕТСЯ)
  /instruction/models/       — каталог моделей (генерируется)
  /instruction/models/<slug> — страницы моделей (генерируются)
"""
import html
import json
import re
from pathlib import Path
from datetime import date

BASE = Path(__file__).parent
TEMPLATE = (BASE / "template.html").read_text(encoding="utf-8")
HUB_TEMPLATE = (BASE / "hub-template.html").read_text(encoding="utf-8")
MODELS = json.loads((BASE / "models.json").read_text(encoding="utf-8"))["models"]
OUTPUT = BASE / "instruction" / "models"
OUTPUT.mkdir(parents=True, exist_ok=True)

SITE = "https://printrestart.github.io"
RELATED_LIMIT = 5


# ---------------------------------------------------------------------------
# Человекочитаемые названия серий (используются для сортировки и как справка)
# ---------------------------------------------------------------------------
SERIES_TITLES = {
    "L": "EcoTank L-серия", "ET": "EcoTank ET-серия",
    "ET-M": "EcoTank ET-M (монохром)", "XP": "Expression Home XP-серия",
    "WF": "WorkForce WF-серия", "WF-C": "WorkForce WF-C (цветные)",
    "WF-M": "WorkForce WF-M (монохром)", "WP": "WorkForce WP-серия",
    "WP-M": "WorkForce WP-M", "WorkForce": "WorkForce (классические)",
    "Other": "Прочие (WorkForce ST)", "ME Office": "ME Office",
    "ME": "Epson ME-серия", "K": "Epson K-серия (факс)",
    "M": "Epson M-серия (монохром)", "EW": "Epson EW-серия",
    "EP": "Epson EP-серия", "PX": "Epson PX-серия", "PM": "Epson PM-серия",
    "SC-P": "SureColor SC-P", "Artisan": "Artisan", "B": "Epson B-серия",
    "E": "Epson E-серия", "Picture Mate": "Picture Mate",
    "PP": "Epson PP-серия", "PF": "Epson PF-серия",
    "Stylus Photo": "Stylus Photo", "Stylus Color": "Stylus Color",
    "Stylus C": "Stylus C", "Stylus CX": "Stylus CX (МФУ)", "Stylus D": "Stylus D",
    "Stylus DX": "Stylus DX (МФУ)", "Stylus NX": "Stylus NX (МФУ)",
    "Stylus P": "Stylus P", "Stylus PX": "Stylus PX", "Stylus R": "Stylus R",
    "Stylus RX": "Stylus RX (МФУ)", "Stylus S": "Stylus S",
    "Stylus SX": "Stylus SX (МФУ)", "Stylus T": "Stylus T",
    "Stylus TX": "Stylus TX (МФУ)", "Stylus B": "Stylus B",
    "Stylus BX": "Stylus BX (МФУ)",
}

SERIES_ORDER = [
    "L", "ET", "ET-M", "XP", "WF", "WF-C", "WF-M", "WP", "WP-M", "WorkForce",
    "ME Office", "ME", "K", "M", "B", "E", "EW", "EP", "PX", "PM",
    "Stylus Photo", "Stylus Color", "Stylus C", "Stylus CX", "Stylus D",
    "Stylus DX", "Stylus NX", "Stylus P", "Stylus PX", "Stylus R", "Stylus RX",
    "Stylus S", "Stylus SX", "Stylus T", "Stylus TX", "Stylus B", "Stylus BX",
    "SC-P", "Artisan", "Picture Mate", "PP", "PF", "Other",
]


# ---------------------------------------------------------------------------
# Объединённые группы серий для каталога
# ---------------------------------------------------------------------------
SERIES_GROUP = {
    # EcoTank — все СНПЧ
    "L": "EcoTank",
    "ET": "EcoTank",
    "ET-M": "EcoTank",

    # WorkForce — все «рабочие» серии, включая ST (лежат в "Other")
    "WF": "WorkForce",
    "WF-C": "WorkForce",
    "WF-M": "WorkForce",
    "WP": "WorkForce",
    "WP-M": "WorkForce",
    "WorkForce": "WorkForce",
    "Other": "WorkForce",

    # Expression Home
    "XP": "Expression Home",

    # Stylus — вся классика
    "Stylus Photo": "Stylus",
    "Stylus Color": "Stylus",
    "Stylus C": "Stylus",
    "Stylus CX": "Stylus",
    "Stylus D": "Stylus",
    "Stylus DX": "Stylus",
    "Stylus NX": "Stylus",
    "Stylus P": "Stylus",
    "Stylus PX": "Stylus",
    "Stylus R": "Stylus",
    "Stylus RX": "Stylus",
    "Stylus S": "Stylus",
    "Stylus SX": "Stylus",
    "Stylus T": "Stylus",
    "Stylus TX": "Stylus",
    "Stylus B": "Stylus",
    "Stylus BX": "Stylus",

    # Всё остальное — в одну общую корзину
    "ME": "Epson (прочие)",
    "ME Office": "Epson (прочие)",
    "PX": "Epson (прочие)",
    "PM": "Epson (прочие)",
    "K": "Epson (прочие)",
    "M": "Epson (прочие)",
    "B": "Epson (прочие)",
    "E": "Epson (прочие)",
    "EW": "Epson (прочие)",
    "EP": "Epson (прочие)",
    "SC-P": "Epson (прочие)",
    "Artisan": "Epson (прочие)",
    "Picture Mate": "Epson (прочие)",
    "PP": "Epson (прочие)",
    "PF": "Epson (прочие)",
}

GROUP_TITLES = {
    "EcoTank":         "EcoTank (СНПЧ)",
    "WorkForce":       "WorkForce",
    "Expression Home": "Expression Home",
    "Stylus":          "Stylus (классические)",
    "Epson (прочие)":  "Epson (прочие серии)",
}

GROUP_ORDER = [
    "EcoTank",
    "WorkForce",
    "Expression Home",
    "Stylus",
    "Epson (прочие)",
]


def _group_title(group):
    return GROUP_TITLES.get(group, group)


def _group_of(model):
    """Возвращает имя объединённой группы для модели."""
    raw = model.get("series", "Other")
    return SERIES_GROUP.get(raw, "Epson (прочие)")


def _series_title(series):
    return SERIES_TITLES.get(series, series)


def _natural_key(name):
    # «L120» идёт перед «L1300», а не наоборот
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", name)]


def _plural(n):
    if n % 10 == 1 and n % 100 != 11:
        return "модель"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return "модели"
    return "моделей"


# ---------------------------------------------------------------------------
# Отрисовка блоков страницы модели
# ---------------------------------------------------------------------------
def render_list(items):
    if not items:
        return "<li>Особых требований для этой модели нет.</li>"
    return "\n".join(f"<li>{item}</li>" for item in items)


def render_errors_block(errors):
    if not errors:
        return ""
    html_out = '<div class="step-card fade-in">\n'
    html_out += '  <div class="step-header">\n'
    html_out += '    <span class="step-number">⚠️</span>\n'
    html_out += '    <span class="step-title">Возможные проблемы и их решение</span>\n'
    html_out += '  </div>\n'
    for e in errors:
        html_out += f'  <p class="step-desc"><strong>{e["title"]}</strong> — {e["solution"]}</p>\n'
    html_out += '</div>\n'
    return html_out


def render_faq_block(faq):
    if not faq:
        return ""
    html_out = '<div class="step-card fade-in">\n'
    html_out += '  <div class="step-header">\n'
    html_out += '    <span class="step-number">❓</span>\n'
    html_out += '    <span class="step-title">Частые вопросы</span>\n'
    html_out += '  </div>\n'
    for item in faq:
        html_out += f'  <p class="step-desc"><strong>{item["q"]}</strong><br />{item["a"]}</p>\n'
    html_out += '</div>\n'
    return html_out


def _excerpt(text, length=90):
    """Короткий анонс для карточки похожей модели."""
    if len(text) <= length:
        return text
    return text[:length].rsplit(" ", 1)[0] + "…"


def render_related_block(current, all_models, limit=RELATED_LIMIT):
    """Подбирает до `limit` похожих моделей по трём уровням близости:
       1) та же series_display,
       2) та же series (например, L),
       3) любые остальные.
    Исключает саму текущую модель и дубликаты.
    """
    cur_slug = current["slug"]
    cur_series_display = current.get("series_display", "")
    cur_series = current.get("series", "")

    same_series_display, same_line, others = [], [], []
    for m in all_models:
        if m["slug"] == cur_slug:
            continue
        if m.get("series_display") == cur_series_display:
            same_series_display.append(m)
        elif m.get("series") == cur_series:
            same_line.append(m)
        else:
            others.append(m)

    candidates = same_series_display + same_line + others
    selected = candidates[:limit]

    if not selected:
        return ""

    html_out = '<div class="step-card fade-in">\n'
    html_out += '  <div class="step-header">\n'
    html_out += '    <span class="step-number">🔗</span>\n'
    html_out += '    <span class="step-title">Похожие модели</span>\n'
    html_out += '  </div>\n'
    html_out += '  <div class="related-grid">\n'
    for m in selected:
        html_out += (
            f'    <a href="/instruction/models/{m["slug"]}/" class="related-card">\n'
            f'      <h3>{m["name"]}</h3>\n'
            f'      <p>{m.get("series_display", "")}</p>\n'
            f'    </a>\n'
        )
    html_out += '  </div>\n'
    html_out += '</div>\n'
    return html_out


def render_schema(m):
    steps = [
        f"Установите официальный драйвер Epson для {m['name']}.",
        "Скачайте и установите программу PrintRestart.",
        "Запустите PrintRestart и выберите модель принтера.",
        "Подключите принтер USB-кабелем и нажмите «Подключиться».",
        "Нажмите «Сбросить счетчики памперса».",
        "Введите ключ DEMO25 или купленный ключ и активируйте.",
        "Выключите и снова включите принтер кнопкой питания.",
    ]
    howto = {
        "@context": "https://schema.org",
        "@type": "HowTo",
        "name": f"Как сбросить счётчик памперса на {m['name']}",
        "description": m["intro"][:200],
        "totalTime": "PT15M",
        "tool": [{"@type": "HowToTool", "name": "PrintRestart"}],
        "step": [{"@type": "HowToStep", "text": s} for s in steps],
    }
    blocks = ['<script type="application/ld+json">\n'
              + json.dumps(howto, ensure_ascii=False, indent=2)
              + "\n</script>"]

    if m.get("faq"):
        faq = {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": i["q"],
                 "acceptedAnswer": {"@type": "Answer", "text": i["a"]}}
                for i in m["faq"]
            ],
        }
        blocks.append('<script type="application/ld+json">\n'
                      + json.dumps(faq, ensure_ascii=False, indent=2)
                      + "\n</script>")

    breadcrumb = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Главная", "item": f"{SITE}/"},
            {"@type": "ListItem", "position": 2, "name": "Инструкция", "item": f"{SITE}/instruction/"},
            {"@type": "ListItem", "position": 3, "name": "Модели", "item": f"{SITE}/instruction/models/"},
            {"@type": "ListItem", "position": 4, "name": m["name"], "item": f"{SITE}/instruction/models/{m['slug']}/"},
        ],
    }
    blocks.append('<script type="application/ld+json">\n'
                  + json.dumps(breadcrumb, ensure_ascii=False, indent=2)
                  + "\n</script>")
    return "\n".join(blocks)


def render_model(m, all_models):
    html_out = TEMPLATE
    repl = {
        "{{SLUG}}": m["slug"],
        "{{NAME}}": m["name"],
        "{{SERIES}}": m["series_display"],
        "{{INTRO}}": m["intro"],
        "{{YEAR}}": str(m.get("year", "")),
        "{{DRIVER_URL}}": m.get("driver_url", "https://www.epson.eu/en_EU/support"),
        "{{NOTES_BEFORE}}": render_list(m.get("before_start", [])),
        "{{SPECIFICS}}": render_list(m.get("specifics", [])),
        "{{NOTES_AFTER}}": m.get("notes_after", ""),
        "{{DEMO_RESET}}": str(m.get("demo_reset", 75)),
        "{{ERRORS_BLOCK}}": render_errors_block(m.get("errors", [])),
        "{{FAQ_BLOCK}}": render_faq_block(m.get("faq", [])),
        "{{RELATED_BLOCK}}": render_related_block(m, all_models),
        "{{SCHEMA_JSONLD}}": render_schema(m),
    }
    for k, v in repl.items():
        html_out = html_out.replace(k, v)

    leftovers = re.findall(r"\{\{[A-Z_]+\}\}", html_out)
    if leftovers:
        print(f"  ⚠️  {m['slug']}: не заменены {set(leftovers)}")
    return html_out


def generate_pages():
    print(f"Генерирую {len(MODELS)} страниц моделей…\n")
    for m in MODELS:
        out_dir = OUTPUT / m["slug"]
        out_dir.mkdir(exist_ok=True)
        (out_dir / "index.html").write_text(render_model(m, MODELS), encoding="utf-8")
        print(f"  ✓ /instruction/models/{m['slug']}/index.html")


def generate_hub():
    # 1. Группируем модели по объединённым группам
    grouped = {}
    for m in MODELS:
        grouped.setdefault(_group_of(m), []).append(m)

    # 2. Порядок групп: сначала известные по GROUP_ORDER, потом всё остальное
    ordered = [g for g in GROUP_ORDER if g in grouped]
    ordered += sorted(g for g in grouped if g not in GROUP_ORDER)

    nav_items, sections = [], []
    for i, group in enumerate(ordered):
        # Внутри группы сортируем:
        #   а) по порядку подсерии из SERIES_ORDER (L* вместе, ET* вместе и т.д.),
        #   б) по «естественному» имени (L120 перед L1300)
        def sort_key(m):
            raw = m.get("series", "Other")
            try:
                si = SERIES_ORDER.index(raw)
            except ValueError:
                si = len(SERIES_ORDER)
            return (si, _natural_key(m["name"]))

        items = sorted(grouped[group], key=sort_key)
        anchor = f"rs-series-{i}"
        title = html.escape(_group_title(group))

        nav_items.append(
            f'<a href="#{anchor}">{title}'
            f'<span class="rs-cnt">{len(items)}</span></a>'
        )

        links = "\n".join(
            f'      <a href="/instruction/models/{m["slug"]}/">'
            f'{html.escape(m["name"])}</a>'
            for m in items
        )

        sections.append(
            f'<section class="rs-series" id="{anchor}">\n'
            f'  <details class="rs-details">\n'
            f'    <summary><span>{title}</span>'
            f'<span class="rs-count">{len(items)} {_plural(len(items))}</span></summary>\n'
            f'    <div class="rs-models">\n{links}\n    </div>\n'
            f'  </details>\n'
            f'</section>'
        )

    hub = HUB_TEMPLATE.replace("{{SERIES_NAV}}", "\n".join(nav_items))
    hub = hub.replace("{{MODELS_LIST}}", "\n".join(sections))
    (OUTPUT / "index.html").write_text(hub, encoding="utf-8")
    print(f"\n  ✓ /instruction/models/index.html (каталог: {len(ordered)} групп)")


def generate_sitemap():
    today = date.today().isoformat()
    urls = [
        ("/", "1.0", "weekly"),
        ("/instruction/", "0.9", "monthly"),
        ("/instruction/models/", "0.9", "weekly"),
    ]
    for m in MODELS:
        urls.append((f"/instruction/models/{m['slug']}/", "0.8", "monthly"))

    xml = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for path, priority, freq in urls:
        xml.append(f"  <url>"
                   f"<loc>{SITE}{path}</loc>"
                   f"<lastmod>{today}</lastmod>"
                   f"<changefreq>{freq}</changefreq>"
                   f"<priority>{priority}</priority>"
                   f"</url>")
    xml.append("</urlset>")

    out = BASE / "sitemap-models.xml"
    out.write_text("\n".join(xml), encoding="utf-8")
    print(f"  ✓ {out.name} — сгенерирован (объедините с основным sitemap.xml)")


if __name__ == "__main__":
    generate_pages()
    generate_hub()
    generate_sitemap()
    print("\nГотово.")