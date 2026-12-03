"""Renderizado del memo de AGENT-000002 · Fase 2 (ruta renderizar_memo).

Convierte memo_largo.json y memo_corto.json en dos HTML autocontenidos. No cambia una sola palabra: lo que
escribió el agente es lo que sale. Sin dependencias: solo la librería estándar.

Formato del memo largo: el sistema visual del skill atomo-deck-generator (láminas de 960×540, paleta azul de
análisis de inversión, portada de montañas de Andino, Lora + Inter + JetBrains Mono). El CSS base, los tokens
de la paleta, el motivo de portada, el logo y el pie están copiados de ese skill. El skill termina en un PDF
hecho con Chromium; aquí el flujo se queda en el HTML, que ya lleva el tamaño de página 960×540 para que
"Imprimir → Guardar como PDF" produzca el mismo deck.

Formato del memo corto: tres hojas tamaño carta con la misma paleta (banda azul con logo, secciones numeradas
en dorado, fichas, cajas de lectura, tarjetas, caja oscura y tablas resumen).

Las fuentes se cargan de Google Fonts: sin internet el navegador usa Georgia y Arial.
"""
import html
import random

from entrada import como_objeto

VERSION_RENDER = "1.6"   # 1.6 (2026-12-03): las etiquetas de los gráficos no se montan (cascada, barras, recta, mapa)
                         # 1.3 (2026-12-02): resumen ejecutivo al inicio, con el valor de empresa de la valoración

# Paleta azul del skill (investment analysis). No mezclar con las otras paletas.
PAL = {
    "bg": "#0c1f33", "bg2": "#091829", "radial_from": "#163650", "radial_to": "#081525",
    "dark": "#0c1f33", "dark2": "#091829",
    "gold": "#b98f3a", "gold_soft": "#cda75a", "sage": "#cda75a",
    "body_light": "#c7d3de", "dark_text": "#ffffff",
    "motif_a": "rgba(205,167,90,0.65)", "motif_b": "rgba(140,170,200,0.55)",
    "subtitle_color": "#d6dfe8", "caption_color": "#93a4b3", "bu_tag_color": "#c7d0da",
}
FUENTES_WEB = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
               '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
               '<link href="https://fonts.googleapis.com/css2?family=Lora:ital,wght@0,400;0,500;0,600;1,400;1,500'
               '&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">')

ROOT_CSS = f""":root{{
  --cream:#f5f1e7;
  --cream-panel:#ece3d1;
  --dark:{PAL['dark']};
  --dark-2:{PAL['dark2']};
  --ink:#1f3229;
  --body:#5c6a61;
  --body-light:{PAL['body_light']};
  --gold:{PAL['gold']};
  --gold-soft:{PAL['gold_soft']};
  --sage:{PAL['sage']};
  --line:#dcd4bf;
  --line-dark:rgba(255,255,255,0.16);
  --white:#ffffff;
  --offwhite:{PAL['dark_text']};
}}"""

# CSS base del skill, copiado tal cual.
CSS_BASE = """
*{box-sizing:border-box;margin:0;padding:0;}
html,body{background:#3a3a3a;}
body{font-family:'Inter',Arial,sans-serif;}
.slide{
  width:960px;height:540px;position:relative;overflow:hidden;
  background:var(--cream); color:var(--ink);
  page-break-after:always;
}
.slide.dark{ background:var(--dark); color:var(--offwhite); }
div.dark{ background:var(--dark); color:var(--offwhite); }
.pad{ padding:42px 52px; height:100%; }
.kicker{
  font-family:'Inter',Arial,sans-serif; font-weight:700; font-size:10px; letter-spacing:1.6px;
  text-transform:uppercase; color:var(--gold);
}
.dark .kicker{ color:var(--gold-soft); }
h1.title{
  font-family:'Lora',Georgia,serif; font-weight:500; font-size:26px; line-height:1.22;
  color:var(--ink); margin-top:8px; max-width:760px;
}
.dark h1.title{ color:var(--offwhite); }
.rule{
  width:42px;height:2.4px;background:var(--gold); margin-top:13px;
}
.subtitle{
  font-family:'Inter',Arial,sans-serif; font-size:12.5px; line-height:1.55; color:var(--body);
  max-width:720px; margin-top:14px;
}
.dark .subtitle{ color:var(--body-light); }
.footer{
  position:absolute; left:52px; right:52px; bottom:22px;
  display:flex; align-items:center; gap:10px;
}
.footer .brand{
  font-family:'JetBrains Mono',Consolas,monospace; font-size:8.5px; letter-spacing:1.6px; font-weight:500;
  color:var(--body); white-space:nowrap;
}
.dark .footer .brand{ color:var(--body-light); opacity:.8;}
.footer .pageno{
  font-family:'Inter',Arial,sans-serif; font-size:10px; color:var(--body); margin-left:auto;
}
.dark .footer .pageno{ color:var(--body-light); }
.footer svg{ flex:1; height:11px; }
.wave-line path{ fill:none; stroke-width:1.1; }
.wave-line .w1{ stroke:#b7ae95; }
.wave-line .w2{ stroke:var(--gold); }
.dark .wave-line .w1{ stroke:var(--dark-2); }
.dark .wave-line .w2{ stroke:var(--gold-soft); }

.source-note{
  position:absolute; left:52px; right:52px; bottom:44px;
  font-family:'Inter',Arial,sans-serif; font-size:8.5px; line-height:1.4; color:var(--body);
}
.dark .source-note{ color:var(--body-light); opacity:.75; }

.logo-mark{ display:inline-flex; align-items:center; gap:8px; }
.logo-mark .ring{ width:20px;height:20px; }
.logo-word{ font-family:'Inter',Arial,sans-serif; font-weight:700; letter-spacing:2.4px; font-size:13px; }
.logo-word small{ display:block; font-weight:400; letter-spacing:2.4px; font-size:7px; opacity:.75; margin-top:1px;}

table.att{ width:100%; border-collapse:separate; border-spacing:0; border-radius:8px; overflow:hidden; box-shadow:0 1px 3px rgba(31,50,41,.08); }
table.att th, table.att td{ text-align:left; padding:5px 10px; vertical-align:top; }
table.att thead th{
  background:var(--dark); color:var(--offwhite); font-family:'Inter',Arial,sans-serif; font-weight:600; font-size:9.5px;
}
table.att tbody th{
  font-family:'Inter',Arial,sans-serif; font-weight:700; font-size:9.5px; color:var(--ink); background:var(--white);
}
table.att tbody td{ font-size:9px; line-height:1.32; color:var(--body); border-top:1px solid var(--line); background:var(--white); }
table.att tbody tr th{ border-top:1px solid var(--line); }
table.att tbody tr:nth-child(even) th, table.att tbody tr:nth-child(even) td{ background:#faf7ef; }

.panel-dark{ background:var(--dark); color:var(--offwhite); border-radius:8px; padding:18px 20px; }
.panel-dark h3{ font-family:'Inter',Arial,sans-serif; font-weight:700; font-size:10.5px; letter-spacing:1.2px; text-transform:uppercase; color:var(--gold-soft); margin-bottom:12px;}
.panel-dark .item{ font-size:10.8px; line-height:1.5; color:var(--body-light); margin-bottom:11px; }
.panel-dark .item b{ color:var(--offwhite); font-weight:700; }
.panel-dark .item:last-child{ margin-bottom:0; }

.card{ background:var(--white); border-top:2.4px solid var(--gold); padding:14px 16px; border-radius:0 8px 8px 8px; box-shadow:0 2px 10px rgba(31,50,41,.07); }
.card h4{ font-family:'Inter',Arial,sans-serif; font-weight:700; font-size:12px; color:var(--ink); margin-bottom:5px;}
.card p{ font-size:10.5px; line-height:1.45; color:var(--body); }

.chip{ display:inline-block; padding:4px 11px; border-radius:20px; font-weight:700; font-size:8.5px; letter-spacing:.8px; text-transform:uppercase; }
.chip-gold{ background:rgba(185,143,58,.14); color:var(--gold); }
.chip-dark{ background:var(--dark); color:var(--gold-soft); }
.stat-pill{ background:var(--cream-panel); border-radius:8px; padding:11px 14px; }

.pad-flex{ display:flex; flex-direction:column; height:100%; }
.head-block{ flex:none; }
.body-center{ flex:1; display:flex; flex-direction:column; justify-content:center; min-height:0; }

.numrow{ display:flex; gap:14px; align-items:flex-start; }
.numrow .n{ font-family:'Lora',Georgia,serif; font-weight:600; font-size:22px; color:var(--gold); flex:none; width:34px; }
.dark .numrow .n{ color:var(--gold-soft); }
.numrow .t{ font-weight:700; font-size:12px; color:var(--ink); margin-bottom:2px; }
.dark .numrow .t{ color:var(--offwhite); }
.numrow .d{ font-size:10.5px; line-height:1.42; color:var(--body); }
.dark .numrow .d{ color:var(--body-light); }
"""

# Lo propio de este renderizador: cómo se ve en pantalla, cómo se imprime y los componentes del memo.
CSS_MEMO = """
body{ display:flex; flex-direction:column; align-items:center; gap:18px; padding:18px 0; }
.body-center{ gap:10px; padding-bottom:4px; justify-content:safe center; }
.body-center > .contenido{ display:flex; flex-direction:column; gap:10px; }
/* La nota de fuente ocupa su lugar al pie de la columna (deja libre la franja del pie de página). */
.pad-flex > .source-note{ position:static; flex:none; margin:6px 0 4px; }
/* Encabezado compacto: deja más alto para el cuerpo. */
.pad-flex{ padding-top:32px; }
h1.title{ max-width:840px; }
h1.title.larga{ font-size:23px; line-height:1.2; }
.head-block .rule{ margin-top:10px; }
.head-block .subtitle{ font-size:11.5px; line-height:1.45; max-width:none; margin-top:10px; }
/* El cuerpo nunca se pinta sobre la nota de fuente ni sobre el pie: lo que no cabe se recorta. AJUSTE_JS evita
   llegar a eso: reduce la escala hasta 80%, pone el gráfico al lado del texto o abre una lámina de continuación. */
.body-center{ overflow:hidden; margin:0 -8px; padding-left:8px; padding-right:8px; }
.slide.compacta .contenido{ zoom:.9; }
.slide.muy-compacta .contenido{ zoom:.8; }
.lado{ display:grid; grid-template-columns:60% minmax(0,1fr); gap:14px; align-items:start; }
.lado .resto{ display:flex; flex-direction:column; gap:10px; min-width:0; }
/* Un gráfico ocupa el ancho disponible: con zoom no baja de alto, así que se limita su alto directamente. */
.slide.compacta .graf svg{ max-height:200px; width:auto; max-width:100%; margin:0 auto; }
.slide.muy-compacta .graf svg{ max-height:150px; width:auto; max-width:100%; margin:0 auto; }
@media screen{ .slide[data-desborda]{ outline:3px solid #c0392b; outline-offset:-3px; } }
.fila{ display:flex; flex-direction:row; gap:12px; align-items:stretch; }
.fila > *{ flex:1; min-width:0; }
.card .etq{ font-weight:700; font-size:8px; letter-spacing:.9px; text-transform:uppercase; color:var(--gold); margin-bottom:4px; }
.card .cifra{ font-family:'Lora',Georgia,serif; font-weight:500; font-size:18px; color:var(--ink); margin-bottom:4px; }
.stat-pill .v{ font-family:'Lora',Georgia,serif; font-weight:500; font-size:24px; color:var(--ink); line-height:1.1; }
.stat-pill .e{ font-weight:700; font-size:8px; letter-spacing:.9px; text-transform:uppercase; color:var(--gold); margin-top:5px; }
.stat-pill .x{ font-size:9.5px; line-height:1.4; color:var(--body); margin-top:3px; }
.dark .stat-pill{ background:rgba(255,255,255,.07); }
.dark .stat-pill .v{ color:var(--offwhite); } .dark .stat-pill .x{ color:var(--body-light); }
.dark .card{ background:rgba(255,255,255,.06); box-shadow:none; }
.dark .card h4, .dark .card .cifra{ color:var(--offwhite); } .dark .card p{ color:var(--body-light); }
table.att tr.res th, table.att tr.res td{ background:var(--cream-panel) !important; font-weight:700; color:var(--ink); }
.leyenda{ font-size:8.5px; color:var(--body); margin-top:5px; }
.banner{ border-left:3px solid var(--gold); background:var(--cream-panel); border-radius:0 6px 6px 0; padding:8px 12px; font-size:10px; line-height:1.45; color:var(--ink); }
.banner b{ font-weight:700; color:var(--gold); text-transform:uppercase; font-size:8.5px; letter-spacing:.9px; margin-right:6px; }
.dark .banner{ background:rgba(255,255,255,.07); color:var(--offwhite); }
.lista{ display:flex; flex-direction:column; gap:7px; }
.graf{ background:var(--white); border-radius:8px; padding:10px 12px 6px; box-shadow:0 2px 10px rgba(31,50,41,.07); }
.graf svg{ width:100%; height:auto; display:block; }
.graf .nota{ font-size:8.5px; color:var(--body); margin-top:4px; }
.divisor h1{ font-family:'Lora',Georgia,serif; font-weight:400; font-size:44px; line-height:1.08; color:var(--offwhite); margin-top:10px; }
.divisor .frase{ font-family:'Lora',Georgia,serif; font-size:17px; line-height:1.4; color:var(--body-light); margin-top:22px; max-width:640px; }
@page{ size:960px 540px; margin:0; }
@media print{
  html,body{ background:none; }
  body{ display:block; padding:0; }
  .slide{ break-after:page; }
  *{ -webkit-print-color-adjust:exact; print-color-adjust:exact; }
}
"""

CSS_CORTO = """
*{box-sizing:border-box;margin:0;padding:0;}
html,body{background:#3a3a3a;}
body{ font-family:Calibri,'Inter',Arial,sans-serif; font-size:10pt; line-height:1.38; color:#1f2a33;
      display:flex; flex-direction:column; align-items:center; gap:18px; padding:18px 0; }
.hoja{ width:816px; min-height:1056px; background:#fff; padding:0 58px 46px; position:relative; }
.banda{ background:#0F2035; color:#fff; margin:0 -58px 22px; padding:20px 58px 18px; }
.banda .logo-word{ font-family:'Inter',Arial,sans-serif; font-weight:700; letter-spacing:2.4px; font-size:11px; }
.banda h1{ font-family:Georgia,'Lora',serif; font-weight:400; font-size:25pt; margin-top:10px; }
.banda .sub{ font-size:10pt; color:#c7d3de; margin-top:3px; }
.cabeza{ height:34px; }
h2{ font-family:Georgia,'Lora',serif; font-weight:400; font-size:14pt; color:#0F2035; border-bottom:1.5px solid #B88E3E;
    padding-bottom:3px; margin:16px 0 9px; break-after:avoid; }
h2 .n{ color:#B88E3E; margin-right:9px; }
h3{ font-family:Georgia,'Lora',serif; font-weight:600; font-size:10.5pt; color:#0F2035; margin:11px 0 5px; break-after:avoid; }
p{ margin-bottom:6px; text-align:justify; }
.bloque{ break-inside:avoid; }
.fichas, .tarjetas{ display:flex; flex-wrap:wrap; gap:8px; margin:7px 0; }
.ficha{ flex:1; min-width:120px; background:#f3f0e8; padding:9px 11px; }
.ficha .c{ font-family:Georgia,'Lora',serif; font-size:16pt; color:#0F2035; line-height:1.1; }
.ficha .e{ font-size:7pt; font-weight:700; letter-spacing:.8px; text-transform:uppercase; color:#B88E3E; margin-top:4px; }
.ficha .x{ font-size:8.5pt; color:#5c6670; margin-top:2px; }
.tarjeta{ flex:1 1 45%; border-top:2.4px solid #B88E3E; background:#f8f6f0; padding:8px 11px; }
.tarjeta .nm{ font-weight:700; color:#0F2035; } .tarjeta .rol{ font-size:7pt; font-weight:700; letter-spacing:.8px; text-transform:uppercase; color:#B88E3E; }
.tarjeta .tx{ font-size:9pt; color:#3c4650; margin-top:2px; }
.caja{ border-left:4px solid #B88E3E; background:#f3f0e8; padding:8px 12px; margin:7px 0; break-inside:avoid; }
.caja.oscura{ border-left:none; background:#0F2035; color:#fff; }
.caja.oscura b{ color:#cda75a; }
table{ width:100%; border-collapse:collapse; margin:6px 0; font-size:9pt; break-inside:avoid; }
th{ text-align:left; font-size:7.5pt; letter-spacing:.7px; text-transform:uppercase; color:#B88E3E; border-bottom:1.5px solid #B88E3E; padding:4px 6px; }
td{ padding:4px 6px; border-bottom:1px solid #e6e1d4; vertical-align:top; }
tr:nth-child(even) td{ background:#faf8f3; }
tr.res td{ background:#ece6d6 !important; font-weight:700; }
.nota{ font-size:7.5pt; color:#6b7480; border-top:1px solid #d9d3c3; margin-top:14px; padding-top:5px; }
.pie{ position:absolute; left:58px; right:58px; bottom:18px; display:flex; justify-content:space-between;
      font-size:7pt; letter-spacing:1.2px; color:#8a929b; }
@page{ size:letter; margin:0; }
@media print{ html,body{ background:none; } body{ display:block; padding:0; } .hoja{ break-after:page; }
  *{ -webkit-print-color-adjust:exact; print-color-adjust:exact; } }
"""

WAVE_SVG = """<svg class="wave-line" viewBox="0 0 1000 20" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">
<path class="w1" d="M0,10 C 20,0 40,20 60,10 C 80,0 100,20 120,10 C140,0 160,20 180,10 C200,0 220,20 240,10 C260,0 280,20 300,10 C320,0 340,20 360,10 C380,0 400,20 420,10 C440,0 460,20 480,10 C500,0 520,20 540,10 C560,0 580,20 600,10 C620,0 640,20 660,10 C680,0 700,20 720,10 C740,0 760,20 780,10 C800,0 820,20 840,10 C860,0 880,20 900,10 C920,0 940,20 960,10 C980,0 1000,20 1000,10" />
<path class="w2" d="M0,10 C 30,20 50,0 70,10 C 90,20 110,0 130,10 C150,20 170,0 190,10 C210,20 230,0 250,10 C270,20 290,0 310,10 C330,20 350,0 370,10 C390,20 410,0 430,10 C450,20 470,0 490,10 C510,20 530,0 550,10 C570,20 590,0 610,10 C630,20 650,0 670,10 C690,20 710,0 730,10 C750,20 770,0 790,10 C810,20 830,0 850,10 C870,20 890,0 910,10 C930,20 950,0 970,10 C990,20 1000,10 1000,10" />
</svg>"""

OSCURAS = {"compuerta", "lectura_final"}


def e(texto):
    return html.escape("" if texto is None else str(texto), quote=True)


def _lista(v):
    v = como_objeto(v)
    return v if isinstance(v, list) else []


def _dict(v):
    v = como_objeto(v)
    return v if isinstance(v, dict) else {}


# ---------------------------------------------------------------------------
# Piezas del skill
# ---------------------------------------------------------------------------
def footer(page="", brand="ATOMO PARTNERS &middot; 2026 &middot; CONFIDENTIAL"):
    return f"""<div class="footer">
<span class="brand">{brand}</span>
{WAVE_SVG}
<span class="pageno">{page}</span>
</div>"""


def logo_mark(color="white"):
    return f"""<span class="logo-mark">
<svg class="ring" viewBox="0 0 40 40" xmlns="http://www.w3.org/2000/svg">
<circle cx="20" cy="20" r="17" fill="none" stroke="{color}" stroke-width="1.4"/>
<circle cx="20" cy="20" r="3.2" fill="{color}"/>
</svg>
<span class="logo-word" style="color:{color}">ATOMO<small>PARTNERS</small></span>
</span>"""


TITULO_DE_UNA_LINEA = 64            # con más caracteres el título ocupa dos líneas y baja de 26 a 23 px


def head(kicker, title, subtitle=None):
    sub = f'<div class="subtitle">{e(subtitle)}</div>' if subtitle else ""
    larga = " larga" if len(str(title or "")) > TITULO_DE_UNA_LINEA else ""
    return f"""<div class="head-block">
    <div class="kicker">{e(kicker)}</div>
    <h1 class="title{larga}">{e(title)}</h1>
    <div class="rule"></div>
    {sub}
    </div>"""


def _mountain_motif(seed_base=1):
    def ridge_points(base_y, amp, step, seed_offset):
        random.seed(seed_base + seed_offset)
        pts = [(-15, 540), (-15, base_y)]
        x = -15
        while x < 975:
            x += step
            y = base_y + random.randint(-amp, amp // 3)
            pts.append((x, y))
        pts.append((975, base_y))
        pts.append((975, 540))
        return pts
    layer_defs = [(450, 49, 113, 4), (480, 44, 94, 1), (506, 36, 75, 2), (533, 29, 60, 3)]
    fills = [PAL["motif_b"].replace("0.55", "0.20"), PAL["motif_a"].replace("0.65", "0.24"),
             "rgba(80,120,140,0.55)", "rgba(9,24,41,0.95)"]
    polys, highlights = [], []
    for (base_y, amp, step, seed), fill in zip(layer_defs, fills):
        pts = ridge_points(base_y, amp, step, seed)
        polys.append(f'<polygon points="{" ".join(f"{px},{py}" for px, py in pts)}" fill="{fill}"/>')
        ridge = pts[1:-2]
        highlights.append(f'<polyline points="{" ".join(f"{px},{py}" for px, py in ridge)}" fill="none" '
                          f'stroke="{PAL["motif_a"]}" stroke-width="1"/>')
    return "".join(polys) + "".join(highlights)


def cover_bg_svg():
    return f"""<div style="position:absolute;inset:0;background:radial-gradient(ellipse at 70% 35%, {PAL['radial_from']} 0%, {PAL['radial_to']} 62%);"></div>
<svg style="position:absolute;inset:0;opacity:.9;" viewBox="0 0 960 540" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">
{_mountain_motif()}
</svg>"""


def cover_slide(title, subtitle, caption):
    largo = len(str(title or ""))
    size = "58px" if largo <= 22 else "44px" if largo <= 44 else "34px"
    return f"""
<section class="slide dark" style="background:{PAL['bg2']};">
  {cover_bg_svg()}
  <div style="position:absolute;left:42px;right:42px;top:32px;display:flex;flex-direction:row;align-items:center;justify-content:space-between;">
    {logo_mark()}
    <div style="font-family:'Inter',Arial,sans-serif;font-weight:600;font-size:9px;letter-spacing:2px;text-transform:uppercase;color:{PAL['bu_tag_color']};opacity:.85;">Atomo Andino</div>
  </div>
  <div style="position:absolute;left:60px;right:60px;top:132px;">
    <h1 style="font-family:'Lora',Georgia,serif;font-weight:400;font-size:{size};line-height:1.08;color:{PAL['dark_text']};">{e(title)}</h1>
    <div style="width:56px;height:3px;background:var(--gold);margin-top:18px;"></div>
    <div style="font-family:'Lora',Georgia,serif;font-weight:400;font-size:18px;line-height:1.36;color:{PAL['subtitle_color']};margin-top:20px;max-width:640px;">{e(subtitle)}</div>
  </div>
  <div style="position:absolute;left:60px;bottom:50px;width:461px;">
    <div style="height:1px;background:rgba(255,255,255,.72);"></div>
    <div style="font-family:'Inter',Arial,sans-serif;font-size:12.4px;color:{PAL['caption_color']};margin-top:13px;">{e(caption)}</div>
  </div>
</section>
"""


# ---------------------------------------------------------------------------
# Bloques del memo largo
# ---------------------------------------------------------------------------
def _tabla(d):
    columnas, filas = _lista(d.get("columnas")), _lista(d.get("filas"))
    resaltada = d.get("fila_resaltada")
    cab = "".join(f"<th>{e(c)}</th>" for c in columnas)
    cuerpo = ""
    for i, fila in enumerate(filas):
        celdas = fila if isinstance(fila, list) else list(_dict(fila).values())
        clase = ' class="res"' if resaltada is not None and str(resaltada) in (str(i), str(i - len(filas))) else ""
        cuerpo += f"<tr{clase}>" + "".join(
            (f"<th>{e(c)}</th>" if j == 0 else f"<td>{e(c)}</td>") for j, c in enumerate(celdas)) + "</tr>"
    leyenda = f'<div class="leyenda">{e(d.get("leyenda"))}</div>' if d.get("leyenda") else ""
    return f'<div><table class="att"><thead><tr>{cab}</tr></thead><tbody>{cuerpo}</tbody></table>{leyenda}</div>'


def _tarjetas(d):
    tarjetas = [t for t in _lista(d.get("tarjetas")) if isinstance(t, dict)]
    return '<div class="fila">' + "".join(
        '<div class="card">'
        + (f'<div class="etq">{e(t.get("etiqueta"))}</div>' if t.get("etiqueta") else "")
        + (f'<div class="cifra">{e(t.get("cifra"))}</div>' if t.get("cifra") else "")
        + f'<h4>{e(t.get("titulo") or t.get("nombre"))}</h4><p>{e(t.get("texto"))}</p></div>'
        for t in tarjetas) + "</div>"


def _cifra(d):
    return ('<div class="stat-pill">'
            f'<div class="v">{e(d.get("valor"))}</div><div class="e">{e(d.get("etiqueta"))}</div>'
            + (f'<div class="x">{e(d.get("explicacion"))}</div>' if d.get("explicacion") else "") + "</div>")


def _items(d):
    items = _lista(d.get("items"))
    filas = "".join(
        f'<div class="numrow"><div class="n">{i:02d}</div><div><div class="d">{e(t)}</div></div></div>'
        if not isinstance(t, dict) else
        f'<div class="numrow"><div class="n">{i:02d}</div><div><div class="t">{e(t.get("titulo"))}</div>'
        f'<div class="d">{e(t.get("texto"))}</div></div></div>'
        for i, t in enumerate(items, 1))
    return f'<div class="lista">{filas}</div>'


def a_numero(texto):
    """'USD 16,6 M', '−21,6%', '5,25x' o 1318.2 -> número. None si no hay cifra."""
    if isinstance(texto, (int, float)) and not isinstance(texto, bool):
        return float(texto)
    limpio, numero, visto = str(texto or "").replace("−", "-").replace("–", "-"), "", False
    for c in limpio:
        if c.isdigit() or (c in ",." and visto) or (c == "-" and not visto and not numero):
            numero += c
            visto = visto or c.isdigit()
        elif visto:
            break
        else:
            numero = ""
    if not visto:
        return None
    try:
        return float(numero.replace(".", "").replace(",", ".").rstrip("."))
    except ValueError:
        return None


def _lineas(texto, ancho_px, tamano=8.5, maximo=3):
    """(líneas, tamaño de letra) para escribir una etiqueta dentro de ancho_px. Parte por palabras y no quita ni
    corta texto. El ancho se estima por caracteres (0,55 del tamaño de letra por carácter). Si no cabe en `maximo`
    líneas, las líneas se alargan lo mínimo necesario y la letra baja en proporción, hasta 6 px."""
    palabras = str(texto or "").split()
    if not palabras:
        return [""], tamano
    cabe = max(6, int(ancho_px / (tamano * 0.55)))

    def partir(tope):
        lineas, actual = [], ""
        for w in palabras:
            if actual and len(actual) + 1 + len(w) > tope:
                lineas.append(actual)
                actual = w
            else:
                actual = (actual + " " + w) if actual else w
        return lineas + [actual]

    tope = cabe
    lineas = partir(tope)
    while len(lineas) > maximo:
        tope += 1
        lineas = partir(tope)
    mas_larga = max(len(x) for x in lineas)
    if mas_larga > cabe:
        tamano = max(6.0, round(tamano * cabe / mas_larga, 1))
    return lineas, tamano


def _etiqueta_en_lineas(x, y, lineas, tamano, color="#5c6a61"):
    """<text> centrado en x con una línea por <tspan>; y es la línea base de la primera."""
    tspans = "".join(f'<tspan x="{x:.1f}" dy="{0 if i == 0 else 10}">{e(linea)}</tspan>' for i, linea in enumerate(lineas))
    return f'<text x="{x:.1f}" y="{y}" text-anchor="middle" font-size="{tamano}" fill="{color}">{tspans}</text>'


def _se_cruzan(a, b):
    """Cajas (x0, y0, x1, y1)."""
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _grafico(d, sin_molde):
    """Barras agrupadas y cascada en SVG, con los colores de la paleta. Los demás tipos no tienen dibujo
    todavía: salen como tabla de sus series, sin perder una cifra."""
    tipo = str(d.get("grafico") or "barras").lower()
    series = [s for s in _lista(d.get("series")) if isinstance(s, dict)]
    puntos = [[p for p in _lista(s.get("puntos")) if isinstance(p, dict)] for s in series]
    valores = [[a_numero(p.get("y")) for p in ps] for ps in puntos]
    nota = f'<div class="nota">{e(d.get("notas"))}</div>' if d.get("notas") else ""
    dibujable = tipo in ("barras", "cascada") and series and all(ps and all(v is not None for v in vs)
                                                                 for ps, vs in zip(puntos, valores))
    if not dibujable:
        if tipo not in ("barras", "cascada"):
            sin_molde.append(tipo)
        etiquetas = list(dict.fromkeys(str(p.get("x")) for ps in puntos for p in ps))
        filas = [[s.get("nombre")] + [next((p.get("y") for p in ps if str(p.get("x")) == x), "") for x in etiquetas]
                 for s, ps in zip(series, puntos)]
        return _tabla({"columnas": [""] + etiquetas, "filas": filas, "leyenda": d.get("notas")})

    # Las etiquetas del eje van en hasta tres líneas dentro del ancho de su columna; cada línea extra suma 10 px
    # al pie del gráfico, así que el área de las barras no cambia.
    ancho, izq, arriba = 856, 8, 22
    del_eje = [str(p.get("x")) for p in puntos[0]] if tipo == "cascada" else \
        list(dict.fromkeys(str(p.get("x")) for ps in puntos for p in ps))
    paso = (ancho - 2 * izq) / len(del_eje)
    rotulos = {x_et: _lineas(x_et, paso - 8) for x_et in del_eje}
    extra = 10 * (max(len(lineas) for lineas, _ in rotulos.values()) - 1)
    alto, abajo = 200 + extra, 26 + extra
    util = alto - arriba - abajo
    colores = [PAL["dark"], PAL["gold"], "#8caac8", PAL["gold_soft"]]
    svg = []
    if tipo == "cascada":
        ps, vs = puntos[0], valores[0]
        acumulado, tramos = 0.0, []
        for i, v in enumerate(vs):
            total = i == 0 or i == len(vs) - 1
            ini, fin = (0.0, v) if total else (acumulado, acumulado + v)
            acumulado = v if total else acumulado + v
            tramos.append((ini, fin, total))
        maximo = max(max(a, b) for a, b, _ in tramos) or 1.0
        minimo = min(0.0, min(min(a, b) for a, b, _ in tramos))
        paso = (ancho - 2 * izq) / len(tramos)
        y = lambda v: arriba + util * (1 - (v - minimo) / (maximo - minimo))  # noqa: E731
        for i, ((ini, fin, total), p) in enumerate(zip(tramos, ps)):
            x = izq + i * paso + paso * 0.18
            color = PAL["dark"] if total else (PAL["gold"] if fin >= ini else "#8caac8")
            svg.append(f'<rect x="{x:.1f}" y="{min(y(ini), y(fin)):.1f}" width="{paso * 0.64:.1f}" '
                       f'height="{max(abs(y(ini) - y(fin)), 1):.1f}" rx="2" fill="{color}"/>')
            svg.append(f'<text x="{x + paso * 0.32:.1f}" y="{min(y(ini), y(fin)) - 5:.1f}" text-anchor="middle" '
                       f'font-size="9" font-weight="700" fill="#1f3229">{e(p.get("y"))}</text>')
            svg.append(_etiqueta_en_lineas(x + paso * 0.32, alto - abajo + 18, *rotulos[str(p.get("x"))]))
    else:
        etiquetas = list(dict.fromkeys(str(p.get("x")) for ps in puntos for p in ps))
        todos = [v for vs in valores for v in vs]
        maximo, minimo = max(max(todos), 0.0) or 1.0, min(min(todos), 0.0)
        paso = (ancho - 2 * izq) / len(etiquetas)
        barra = paso * 0.7 / len(series)
        y = lambda v: arriba + util * (1 - (v - minimo) / (maximo - minimo))  # noqa: E731
        for j, (ps, vs) in enumerate(zip(puntos, valores)):
            por_x = {str(p.get("x")): (v, p.get("y")) for p, v in zip(ps, vs)}
            for i, x_et in enumerate(etiquetas):
                if x_et not in por_x:
                    continue
                v, texto = por_x[x_et]
                x = izq + i * paso + paso * 0.15 + j * barra
                svg.append(f'<rect x="{x:.1f}" y="{min(y(v), y(0)):.1f}" width="{barra * 0.9:.1f}" '
                           f'height="{max(abs(y(v) - y(0)), 1):.1f}" rx="2" fill="{colores[j % len(colores)]}"/>')
                svg.append(f'<text x="{x + barra * 0.45:.1f}" y="{min(y(v), y(0)) - 4:.1f}" text-anchor="middle" '
                           f'font-size="8.5" font-weight="700" fill="#1f3229">{e(texto)}</text>')
        for i, x_et in enumerate(etiquetas):
            svg.append(_etiqueta_en_lineas(izq + i * paso + paso / 2, alto - abajo + 18, *rotulos[x_et]))
        svg.append(f'<line x1="{izq}" x2="{ancho - izq}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="#dcd4bf"/>')
    leyenda = ""
    if tipo == "barras" and len(series) > 1:
        leyenda = '<div class="nota">' + " &nbsp; ".join(
            f'<span style="display:inline-block;width:8px;height:8px;border-radius:2px;background:{colores[j % len(colores)]};'
            f'margin-right:4px;"></span>{e(s.get("nombre"))}' for j, s in enumerate(series)) + "</div>"
    return (f'<div class="graf"><svg viewBox="0 0 {ancho} {alto}" xmlns="http://www.w3.org/2000/svg" '
            f'font-family="Inter,Arial,sans-serif">{"".join(svg)}</svg>{leyenda}{nota}</div>')


# ---------------------------------------------------------------------------
# Gráficos de la valoración: se dibujan con los números de la Function (valoracion_v1.json), no con lo que
# transcribe el agente de memo. El formato de cada cifra es el de la convención del memo.
# ---------------------------------------------------------------------------
def fmt(valor, decimales=1):
    """6.5 -> '6,5'; 16612.4 -> '16.612,4'."""
    if valor is None:
        return "n.d."
    texto = f"{abs(valor):,.{decimales}f}".replace(",", "#").replace(".", ",").replace("#", ".")
    return ("−" if valor < 0 else "") + texto


def _usd_m(ambas):
    """{'moneda_valoracion', 'usd'} en miles -> 'USD 64,6 M'."""
    usd = _dict(ambas).get("usd")
    return "n.d." if usd is None else f"USD {fmt(usd / 1000)} M"


def _marco_svg(contenido, alto, nota=""):
    nota = f'<div class="nota">{e(nota)}</div>' if nota else ""
    return (f'<div class="graf"><svg viewBox="0 0 856 {alto}" xmlns="http://www.w3.org/2000/svg" '
            f'font-family="Inter,Arial,sans-serif">{"".join(contenido)}</svg>{nota}</div>')


NOMBRE_BARRA = {"bolsa": "Comparables de bolsa", "transacciones": "Transacciones precedentes",
                "techo_de_la_tesis": "Techo que fija la tesis"}
ESTADO_DESPEJE = {"finito": "techo", "piso_por_quema_caja": "piso por quema de caja", "inviable": "inviable",
                  "sin_techo_finito": "sin techo finito", "no_aplica": "no aplica"}


def _football(val):
    calc = _dict(val.get("calculo"))
    barras = [b for b in _lista(calc.get("football_field")) if isinstance(b, dict) and b.get("multiplo_max") is not None]
    if not barras:
        return None
    metrica = _dict(calc.get("ancla")).get("metrica") or "ancla"
    todos = [m for b in barras for m in (b.get("multiplo_min"), b["multiplo_max"]) if m is not None]
    base, tope = min(todos) * 0.85, max(todos) * 1.05
    x0, x1, x_texto, paso = 210, 560, 574, 34          # nombre | barra | cifras, cada uno en su columna
    x = lambda m: x0 + (x1 - x0) * (m - base) / (tope - base)  # noqa: E731
    svg = []
    for i, b in enumerate(barras):
        y = 16 + i * paso
        nombre = NOMBRE_BARRA.get(b.get("barra"), str(b.get("barra")))
        if b.get("indicativa"):
            nombre += " (indicativa)"
        svg.append(f'<text x="0" y="{y + 12}" font-size="9.5" font-weight="700" fill="#1f3229">{e(nombre)}</text>')
        if b.get("multiplo_min") is None:        # el techo de la tesis es un punto, no un rango
            svg.append(f'<rect x="{x0}" y="{y + 6}" width="{x(b["multiplo_max"]) - x0:.1f}" height="4" rx="2" fill="{PAL["gold_soft"]}" opacity=".45"/>')
            svg.append(f'<rect x="{x(b["multiplo_max"]) - 1.5:.1f}" y="{y}" width="3" height="16" fill="{PAL["gold"]}"/>')
            texto = f'{fmt(b["multiplo_max"])}x · {_usd_m(b.get("ev_max"))} · {ESTADO_DESPEJE.get(b.get("estado"), "")}'
            svg.append(f'<text x="{x_texto}" y="{y + 12}" font-size="9" fill="#1f3229">{e(texto)}</text>')
        else:
            estilo = (f'fill="none" stroke="{PAL["dark"]}" stroke-dasharray="4 3"' if b.get("indicativa")
                      else f'fill="{PAL["dark"]}"')
            svg.append(f'<rect x="{x(b["multiplo_min"]):.1f}" y="{y}" width="{max(x(b["multiplo_max"]) - x(b["multiplo_min"]), 2):.1f}" '
                       f'height="16" rx="3" {estilo}/>')
            texto = (f'{fmt(b["multiplo_min"])}x a {fmt(b["multiplo_max"])}x · {_usd_m(b.get("ev_min"))} a '
                     f'{_usd_m(b.get("ev_max"))} · n = {b.get("n")}')
            svg.append(f'<text x="{x_texto}" y="{y + 12}" font-size="9" fill="#1f3229">{e(texto)}</text>')
    alto = 22 + len(barras) * paso
    svg.append(f'<line x1="{x0}" x2="{x1}" y1="{alto - 4}" y2="{alto - 4}" stroke="#dcd4bf"/>')
    return _marco_svg(svg, alto, f"Múltiplo sobre {metrica}; valor de empresa en USD a la tasa de conversión final. "
                                 "Las barras de mercado van del percentil 25 al 75.")


def _etiquetas_de_la_recta(marcas):
    """marcas: [(x, nombre, valor escrito)] de piso, medio y techo. Devuelve [(x, rótulo, valor)] sin rótulos
    montados: las marcas que quedan a menos del ancho de sus rótulos se unen en uno solo ('Piso y medio')."""
    grupos = [[m] for m in sorted(marcas)]

    def ancho(g):
        nombres, valores = _rotulo_del_grupo(g)
        return max(len(nombres) * 5.2, len(valores) * 6.2) + 10

    def centro(g):
        return sum(m[0] for m in g) / len(g)

    unido = True
    while unido and len(grupos) > 1:
        unido = False
        for i in range(len(grupos) - 1):
            if centro(grupos[i + 1]) - centro(grupos[i]) < (ancho(grupos[i]) + ancho(grupos[i + 1])) / 2:
                grupos[i:i + 2] = [grupos[i] + grupos[i + 1]]
                unido = True
                break
    return [(centro(g),) + _rotulo_del_grupo(g) for g in grupos]


def _rotulo_del_grupo(g):
    nombres = [m[1] for m in g]
    texto = nombres[0] if len(nombres) == 1 else ", ".join(nombres[:-1]) + " y " + nombres[-1]
    valores = list(dict.fromkeys(m[2] for m in g))
    return texto.capitalize(), (valores[0] if len(valores) == 1 else f"{valores[0]} a {valores[-1]}")


def _recta(val):
    calc = _dict(val.get("calculo"))
    corredor, despeje = _dict(calc.get("corredor")), _dict(calc.get("multiplo_maximo_de_entrada"))
    if any(corredor.get(k) is None for k in ("piso", "medio", "techo")):
        return None
    maximo = despeje.get("valor")
    puntos = [corredor["piso"], corredor["medio"], corredor["techo"]] + ([maximo] if maximo is not None else [])
    ini, fin = min(puntos), max(puntos)
    margen = (fin - ini) * 0.18 or 1.0
    ini, fin = max(0.0, ini - margen), fin + margen
    x = lambda m: 40 + 776 * (m - ini) / (fin - ini)  # noqa: E731
    svg = [f'<line x1="40" x2="816" y1="62" y2="62" stroke="#dcd4bf" stroke-width="2"/>',
           f'<rect x="{x(corredor["piso"]):.1f}" y="56" width="{x(corredor["techo"]) - x(corredor["piso"]):.1f}" height="12" rx="3" fill="{PAL["dark"]}"/>']
    for clave in ("piso", "medio", "techo"):
        px = x(corredor[clave])
        svg.append(f'<line x1="{px:.1f}" x2="{px:.1f}" y1="50" y2="74" stroke="{PAL["dark"]}" stroke-width="1.5"/>')
    for px, nombre, valor in _etiquetas_de_la_recta([(x(corredor[k]), k, fmt(corredor[k]) + "x")
                                                     for k in ("piso", "medio", "techo")]):
        svg.append(f'<text x="{px:.1f}" y="90" text-anchor="middle" font-size="9" fill="#5c6a61">{nombre}</text>')
        svg.append(f'<text x="{px:.1f}" y="103" text-anchor="middle" font-size="10" font-weight="700" fill="#1f3229">{valor}</text>')
    estado = ESTADO_DESPEJE.get(despeje.get("estado"), str(despeje.get("estado") or ""))
    if maximo is not None:
        px = x(maximo)
        svg.append(f'<polygon points="{px - 6:.1f},30 {px + 6:.1f},30 {px:.1f},46" fill="{PAL["gold"]}"/>')
        px = min(max(px, 130.0), 726.0)        # el rótulo no se sale del gráfico cuando la marca cae en un extremo
        svg.append(f'<text x="{px:.1f}" y="22" text-anchor="middle" font-size="10" font-weight="700" fill="{PAL["gold"]}">'
                   f'Múltiplo máximo de entrada: {fmt(maximo)}x ({e(estado)})</text>')
    else:
        svg.append(f'<text x="428" y="24" text-anchor="middle" font-size="10" font-weight="700" fill="{PAL["gold"]}">'
                   f'Múltiplo máximo de entrada: {e(estado)}</text>')
    return _marco_svg(svg, 112, "Corredor de la muestra de referencia y múltiplo máximo que soporta la senda B media "
                                "al retorno mínimo. Salida al mismo múltiplo de entrada.")


def _grilla(val):
    calc = _dict(val.get("calculo"))
    celdas = [c for c in _lista(_dict(calc.get("sensibilidad")).get("celdas")) if isinstance(c, dict)]
    tasa = _dict(_dict(calc.get("marco")).get("tasa_conversion_final")).get("valor")
    if not celdas or not tasa:
        return None
    multiplos = sorted({c["multiplo"] for c in celdas})
    variaciones = sorted({c["variacion_ancla"] for c in celdas})
    por = {(c["multiplo"], c["variacion_ancla"]): c for c in celdas}
    metrica = _dict(calc.get("ancla")).get("metrica") or "ancla"
    cab = "".join(f'<th>{metrica} {"base" if v == 0 else ("+" if v > 0 else "−") + fmt(abs(v) * 100, 0) + "%"}</th>'
                  for v in variaciones)
    filas = ""
    for m in multiplos:
        filas += f"<tr><th>{fmt(m)}x</th>"
        for v in variaciones:
            c = por.get((m, v))
            if c is None or c.get("patrimonio") is None:
                filas += "<td>n.d.</td>"
                continue
            estilo = f' style="background:{PAL["dark"]};color:#fff;font-weight:700;"' if c.get("es_base") else ""
            filas += f'<td{estilo}>{fmt(c["patrimonio"] / tasa / 1000)}</td>'
        filas += "</tr>"
    return (f'<div><table class="att"><thead><tr><th>Múltiplo de entrada</th>{cab}</tr></thead><tbody>{filas}</tbody></table>'
            '<div class="leyenda">Patrimonio en USD M a la tasa de conversión final. La celda oscura es el caso base: '
            'punto medio del corredor y ancla real.</div></div>')


def _donde_cabe(cx, cy, radio, nombre, ocupadas, alto, limites=(52, 834)):
    """Posición del nombre de una burbuja: arriba, abajo, a la derecha o a la izquierda, la primera que no cruce
    una caja ocupada ni se salga del gráfico. Si ninguna queda libre, la que cruce menos cajas. Devuelve
    (x, y, text-anchor, caja). El ancho del texto se estima en 4,5 px por carácter a 8 px de letra."""
    w, h = len(nombre) * 4.5, 9
    medio_x = min(max(cx, limites[0] + w / 2), limites[1] - w / 2)
    candidatas = [
        (medio_x, cy - radio - 3, "middle", (medio_x - w / 2, cy - radio - 3 - h, medio_x + w / 2, cy - radio - 1)),
        (medio_x, cy + radio + 10, "middle", (medio_x - w / 2, cy + radio + 2, medio_x + w / 2, cy + radio + 12)),
        (cx + radio + 4, cy + 3, "start", (cx + radio + 4, cy - 5, cx + radio + 4 + w, cy + 5)),
        (cx - radio - 4, cy + 3, "end", (cx - radio - 4 - w, cy - 5, cx - radio - 4, cy + 5)),
    ]
    propia = (cx - radio, cy - radio, cx + radio, cy + radio)
    otras = [c for c in ocupadas if c != propia]

    def costo(c):
        caja = c[3]
        fuera = caja[0] < limites[0] - 2 or caja[2] > limites[1] + 2 or caja[1] < 2 or caja[3] > alto - 30
        return sum(_se_cruzan(caja, o) for o in otras) + (10 if fuera else 0)

    return min(candidatas, key=costo)


def _burbujas(val):
    """Múltiplo traducido contra margen de cada comparable incluido; el tamaño es su venta relativa. No usa las
    ventas del target en el eje porque las fuentes reportan las de los comparables en unidades distintas."""
    calc, sel = _dict(val.get("calculo")), _dict(val.get("seleccion"))
    ancla = _dict(calc.get("ancla"))
    clave_margen = "margen_ebitda" if str(ancla.get("metrica")).upper() == "EBITDA" else "margen_ebit"
    ejes = {}
    for muestra in ("bolsa", "transacciones"):
        for c in _lista(_dict(sel.get("comparables")).get(muestra)):
            if isinstance(c, dict):
                ejes[str(c.get("id"))] = _dict(c.get("ejes"))
    puntos = []
    for t in _lista(_dict(calc.get("comparables")).get("multiplos_traducidos")):
        if not isinstance(t, dict) or t.get("multiplo_traducido") is None:
            continue
        eje = ejes.get(str(t.get("id")), {})
        margen, ventas = a_numero(eje.get(clave_margen)), a_numero(eje.get("ventas"))
        if margen is None:
            continue
        margen = margen / 100 if abs(margen) > 1 else margen
        puntos.append((t["multiplo_traducido"], margen, ventas, t))
    if len(puntos) < 2:
        return None
    xs, ys = [p[0] for p in puntos], [p[1] for p in puntos] + ([ancla["margen"]] if ancla.get("margen") is not None else [])
    medio = _dict(calc.get("corredor")).get("medio")
    if medio is not None:
        xs = xs + [medio]
    xi, xf, yi, yf = min(xs), max(xs), min(ys), max(ys)
    dx, dy = (xf - xi) * 0.15 or 1.0, (yf - yi) * 0.2 or 0.05
    xi, xf, yi, yf = xi - dx, xf + dx, yi - dy, yf + dy
    alto = 196
    x = lambda v: 50 + 786 * (v - xi) / (xf - xi)  # noqa: E731
    y = lambda v: 12 + (alto - 44) * (1 - (v - yi) / (yf - yi))  # noqa: E731
    mayor = max((p[2] for p in puntos if p[2]), default=None)
    svg = [f'<line x1="50" x2="836" y1="{alto - 30}" y2="{alto - 30}" stroke="#dcd4bf"/>',
           f'<line x1="50" x2="50" y1="10" y2="{alto - 30}" stroke="#dcd4bf"/>',
           f'<text x="443" y="{alto - 4}" text-anchor="middle" font-size="8.5" fill="#5c6a61">Múltiplo sobre {e(ancla.get("metrica"))}, ya traducido</text>',
           f'<text x="46" y="{y(yf) + 9:.1f}" text-anchor="end" font-size="8.5" fill="#5c6a61">{fmt(yf * 100, 0)}%</text>',
           f'<text x="46" y="{y(yi):.1f}" text-anchor="end" font-size="8.5" fill="#5c6a61">{fmt(yi * 100, 0)}%</text>']
    # Cajas ya ocupadas por texto o por burbujas: cada nombre se pone donde no cruce ninguna.
    ocupadas = []
    if ancla.get("margen") is not None:
        py = y(ancla["margen"])
        rotulo = f'Margen del target: {fmt(ancla["margen"] * 100)}%'
        svg.append(f'<line x1="50" x2="836" y1="{py:.1f}" y2="{py:.1f}" stroke="{PAL["gold"]}" stroke-dasharray="5 3" stroke-width="1.2"/>')
        svg.append(f'<text x="56" y="{py + 11:.1f}" font-size="8.5" font-weight="700" fill="{PAL["gold"]}">{rotulo}</text>')
        ocupadas.append((56, py + 2, 56 + len(rotulo) * 5.0, py + 14))
    if medio is not None:
        rotulo = f"Medio del corredor: {fmt(medio)}x"
        a_la_izquierda = x(medio) + 4 + len(rotulo) * 4.7 > 836
        tx = x(medio) - 4 if a_la_izquierda else x(medio) + 4
        svg.append(f'<line x1="{x(medio):.1f}" x2="{x(medio):.1f}" y1="10" y2="{alto - 30}" stroke="{PAL["gold"]}" stroke-dasharray="2 3"/>')
        svg.append(f'<text x="{tx:.1f}" y="20" text-anchor="{"end" if a_la_izquierda else "start"}" font-size="8.5" '
                   f'fill="{PAL["gold"]}">{rotulo}</text>')
        ocupadas.append((tx - len(rotulo) * 4.7, 11, tx, 23) if a_la_izquierda else (tx, 11, tx + len(rotulo) * 4.7, 23))
    burbujas = []
    for mult, margen, ventas, t in puntos:
        radio = 6 + 12 * (ventas / mayor) ** 0.5 if ventas and mayor else 8
        burbujas.append((x(mult), y(margen), radio, f'{t.get("nombre") or t.get("id")} · {fmt(mult)}x',
                         t.get("muestra") == "bolsa"))
        ocupadas.append((x(mult) - radio, y(margen) - radio, x(mult) + radio, y(margen) + radio))
    for cx, cy, radio, _, bolsa in burbujas:
        svg.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radio:.1f}" fill="{PAL["dark"] if bolsa else "#8caac8"}" '
                   f'fill-opacity=".8" stroke="#fff"/>')
    for cx, cy, radio, nombre, _ in burbujas:
        tx, ty, ancla_texto, caja = _donde_cabe(cx, cy, radio, nombre, ocupadas, alto)
        ocupadas.append(caja)
        svg.append(f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="{ancla_texto}" font-size="8" fill="#1f3229">{e(nombre)}</text>')
    return _marco_svg(svg, alto, "Azul oscuro: comparables de bolsa; azul claro: transacciones. Eje vertical: margen de "
                                 "cada comparable; el tamaño es su venta relativa dentro de la muestra.")


def _multiplos(val):
    """Tabla de múltiplos con rangos (valoración 1.1): lo que pagaríamos en piso, medio y techo, en cada múltiplo,
    frente a los comparables en su base original. La dibuja la Function desde calculo.tabla_multiplos."""
    t = _dict(_dict(val.get("calculo")).get("tabla_multiplos"))
    filas_t = [f for f in _lista(t.get("filas")) if isinstance(f, dict)]
    if not filas_t:
        return None
    minimo = t.get("minimo_muestra") or 3

    def x(v):
        return "n.d." if v is None else f"{fmt(v)}x"

    def comp(c):
        c = _dict(c)
        if not c or not c.get("n"):
            return "sin comparables"
        texto = f'{x(c.get("p25"))} · {x(c.get("mediana"))} · {x(c.get("p75"))}'
        return texto + (f' <span style="color:{PAL["gold"]};">(n={c["n"]}, indicativo)</span>'
                        if c["n"] < minimo else f" (n={c['n']})")

    cuerpo = ""
    for f in filas_t:
        tgt = _dict(f.get("target"))
        clase = ' class="res"' if f.get("es_ancla") else ""
        nombre = e(f.get("multiplo")) + (" · ancla" if f.get("es_ancla") else "")
        if f.get("no_significativo"):
            celdas_t = '<td colspan="3">no significativo (denominador cero o negativo)</td>'
        else:
            celdas_t = "".join(f"<td>{x(tgt.get(k))}</td>" for k in ("piso", "medio", "techo"))
        cc = f.get("comparables")
        if cc is None:
            celdas_c = '<td colspan="2">no aplica (múltiplo sobre patrimonio)</td>'
        else:
            celdas_c = f'<td>{comp(_dict(cc).get("bolsa"))}</td><td>{comp(_dict(cc).get("transacciones"))}</td>'
        estilo = ' style="font-weight:700;background:#ece6d6;"' if f.get("es_ancla") else ""
        cuerpo += f"<tr{clase}{estilo}><th>{nombre}</th>{celdas_t}{celdas_c}</tr>"
    cab = ("<th>Múltiplo</th><th>Piso</th><th>Medio</th><th>Techo</th>"
           "<th>Bolsa p25 · mediana · p75</th><th>Transacciones p25 · mediana · p75</th>")
    return (f'<div><table class="att"><thead><tr>{cab}</tr></thead><tbody>{cuerpo}</tbody></table>'
            f'<div class="leyenda">Piso, medio y techo: lo que se pagaría en cada escenario del corredor, expresado en '
            f'cada múltiplo sobre las cifras de {e(t.get("anio"))}. Comparables: su múltiplo original en esa base, sin '
            f'traducir. Con menos de {minimo} comparables la muestra es indicativa.</div></div>')


def _mult(valor):
    """8.9 -> '8,9'; 14.75 -> '14,75': el múltiplo con hasta dos decimales, sin ceros de relleno ni redondeo a uno."""
    texto = fmt(valor, 2)
    return texto.rstrip("0").rstrip(",") if "," in texto else texto


def _valor_empresa(val):
    """Franja del resumen ejecutivo: cuánto vale la empresa y a qué múltiplo, en piso, medio y techo del corredor.
    Sale de valoracion.calculo (corredor, valor_de_empresa, patrimonio y ancla); el agente no la escribe."""
    calc = _dict(val.get("calculo"))
    corredor, ev, pat, ancla = (_dict(calc.get(k)) for k in ("corredor", "valor_de_empresa", "patrimonio", "ancla"))
    escenarios = (("piso", "Piso"), ("medio", "Medio"), ("techo", "Techo"))
    if any(corredor.get(k) is None or _dict(ev.get(k)).get("usd") is None for k, _ in escenarios):
        return None
    metrica = ancla.get("metrica") or "ancla"
    anio = ancla.get("anio") or _dict(calc.get("marco")).get("anio_base") or ""
    fichas = ""
    for clave, nombre in escenarios:
        detalle = f"{_mult(corredor[clave])}x {metrica} {anio}".strip()
        if _dict(pat.get(clave)).get("usd") is not None:
            detalle += f" · patrimonio {_usd_m(pat.get(clave))}"
        fichas += (f'<div class="stat-pill"><div class="v">{e(_usd_m(ev.get(clave)))}</div>'
                   f'<div class="e">Valor de empresa · {nombre}</div><div class="x">{e(detalle)}</div></div>')
    muestra = str(corredor.get("muestra_de_referencia") or "").replace("_", " ")
    nota = f"Valor de empresa: múltiplo del corredor por {metrica} {anio}."
    if muestra:
        nota += f" Corredor de la muestra de {muestra}" + (", indicativo." if corredor.get("indicativo") else ".")
    nota += " USD a la tasa de conversión final."
    return f'<div class="valor-empresa"><div class="fila">{fichas}</div><div class="leyenda">{e(nota)}</div></div>'


GRAFICOS_VALORACION = {"football": _football, "veredicto": _recta, "sensibilidad": _grilla, "muestras": _burbujas,
                       "multiplos": _multiplos, "resumen": _valor_empresa}
# Láminas cuya tabla la arma la Function: la tabla que haya transcrito el agente no se repite.
TABLA_DE_LA_FUNCTION = {"multiplos"}
TIPOS_DE_VALORACION = {"football", "recta", "grilla", "burbujas"}


def _bloques(bloques, sin_molde, de_valoracion=None, sin_tablas=False):
    """Bloques apilados en la zona de contenido. Las cifras consecutivas van en una misma fila. Si la lámina
    tiene gráfico de valoración dibujado por la Function, va primero y reemplaza al que transcribió el agente."""
    partes, cifras = ([de_valoracion] if de_valoracion else []), []

    def cerrar():
        if cifras:
            partes.append('<div class="fila">' + "".join(cifras) + "</div>")
            cifras.clear()

    for b in _lista(bloques):
        if not isinstance(b, dict):
            continue
        tipo, d = str(b.get("tipo") or "").lower(), _dict(b.get("datos"))
        if tipo == "cifra":
            cifras.append(_cifra(d))
            continue
        cerrar()
        if tipo == "tabla":
            if de_valoracion and sin_tablas:
                continue
            partes.append(_tabla(d))
        elif tipo == "tarjetas":
            partes.append(_tarjetas(d))
        elif tipo == "grafico":
            if de_valoracion and str(d.get("grafico") or "").lower() in TIPOS_DE_VALORACION:
                continue
            partes.append(_grafico(d, sin_molde))
        elif tipo == "lista":
            partes.append(_items(d))
        elif d:
            partes.append(_items({"items": [f"{k}: {v}" for k, v in d.items()]}))
    cerrar()
    return "".join(partes)


def _banner(banner):
    b = _dict(banner)
    if not str(b.get("texto") or "").strip():
        return ""
    etiqueta = f'<b>{e(b.get("etiqueta"))}</b>' if b.get("etiqueta") else ""
    return f'<div class="banner">{etiqueta}{e(b.get("texto"))}</div>'


def _lamina(l, pagina, sin_molde, valoracion=None, dibujados=None):
    lid = str(l.get("id") or "")
    de_valoracion = None
    if valoracion and lid in GRAFICOS_VALORACION:
        de_valoracion = GRAFICOS_VALORACION[lid](valoracion)
        if de_valoracion and dibujados is not None:
            dibujados.append(lid)
    if lid.startswith("divider"):
        frase = l.get("subtitulo") or _dict(l.get("banner")).get("texto")
        return f"""
<section class="slide dark" id="{e(lid)}">
  <div class="pad pad-flex"><div class="body-center divisor">
    <div class="kicker">{e(l.get("kicker") or ("Sección " + str(l.get("seccion") or "")))}</div>
    <h1>{e(l.get("titulo"))}</h1><div class="rule"></div>
    <div class="frase">{e(frase)}</div>
  </div></div>
  {footer(page=str(pagina))}
</section>
"""
    oscura = " dark" if lid in OSCURAS else ""
    fuente = f'<div class="source-note">{e(l.get("fuente"))}</div>' if l.get("fuente") else ""
    # La nota de fuente va dentro de la columna, debajo del cuerpo: el cuerpo termina donde ella empieza y no
    # pasa por debajo. Si el cuerpo no cabe, AJUSTE_JS lo compacta (ver CSS_MEMO).
    return f"""
<section class="slide{oscura}" id="{e(lid)}">
  <div class="pad pad-flex">
    {head(l.get("kicker"), l.get("titulo"), l.get("subtitulo"))}
    <div class="body-center"><div class="contenido">
      {_bloques(l.get("bloques"), sin_molde, de_valoracion, lid in TABLA_DE_LA_FUNCTION)}
      {_banner(l.get("banner"))}
    </div></div>
    {fuente}
  </div>
  {footer(page=str(pagina))}
</section>
"""


def _indice(l, laminas, paginas):
    filas = ""
    divisores = [x for x in laminas if str(x.get("id") or "").startswith("divider")]
    for i, d in enumerate(divisores):
        borde = "border-top:1px solid var(--line);" if i else ""
        frase = d.get("subtitulo") or _dict(d.get("banner")).get("texto")
        filas += f"""<div style="display:flex;flex-direction:row;align-items:baseline;gap:16px;padding:9px 0;{borde}">
          <div style="width:28px;font-family:'Lora',Georgia,serif;font-weight:500;font-size:16px;color:var(--gold);flex:none;">{e(d.get("seccion") or "")}</div>
          <div style="width:190px;font-weight:700;font-size:11.5px;color:var(--ink);line-height:1.3;flex:none;">{e(d.get("titulo"))}</div>
          <div style="flex:1;font-size:9.5px;line-height:1.4;color:var(--body);">{e(frase)}</div>
          <div data-pag="{e(d.get("id"))}" style="width:52px;text-align:right;font-size:9px;color:var(--body);white-space:nowrap;flex:none;">{paginas.get(d.get("id"), "")}</div>
        </div>"""
    return f"""
<section class="slide" id="indice">
  <div class="pad pad-flex">
    {head(l.get("kicker") or "Contenido", l.get("titulo") or "Qué cubre esta nota", l.get("subtitulo"))}
    <div class="body-center" style="gap:0;">{filas}</div>
  </div>
  {footer(page=str(paginas.get("indice", 2)))}
</section>
"""


# Ajuste de texto en el navegador (también al imprimir a PDF): el tamaño real del texto solo se conoce al dibujarlo.
# Por lámina, en este orden: 1) escala de 100% a 80%; 2) gráfico a la izquierda y el resto a la derecha; 3) lámina de
# continuación con los bloques que sobran (las tablas se parten por filas y las listas por ítems). Al final se
# renumeran las páginas y el índice. Solo si un bloque que no se puede partir no cabe solo, la lámina queda marcada
# (data-desborda) y su cuerpo recortado.
AJUSTE_JS = """<script>
(function () {
  var PASOS = [0.95, 0.9, 0.85, 0.8], original = null;
  function cabe(s) { var b = s.querySelector('.body-center'); return b.scrollHeight <= b.clientHeight + 1; }
  function escala(s, z) {
    var c = s.querySelector('.contenido');
    s.classList.remove('compacta', 'muy-compacta');
    c.style.zoom = z < 1 ? z : '';
    if (z < 1) s.classList.add(z >= 0.9 ? 'compacta' : 'muy-compacta');
  }
  function encoger(s) {
    escala(s, 1);
    if (cabe(s)) return true;
    for (var i = 0; i < PASOS.length; i++) { escala(s, PASOS[i]); if (cabe(s)) return true; }
    return false;
  }
  function alLado(s) {
    var c = s.querySelector('.contenido'), g = c.querySelector(':scope > .graf');
    if (!g || !g.querySelector('svg')) return false;
    var otros = [].filter.call(c.children, function (x) { return x !== g && !x.classList.contains('banner'); });
    if (!otros.length) return false;
    var antes = c.innerHTML, lado = document.createElement('div'), resto = document.createElement('div');
    lado.className = 'lado'; resto.className = 'resto';
    c.insertBefore(lado, c.firstChild); lado.appendChild(g); lado.appendChild(resto);
    otros.forEach(function (x) { resto.appendChild(x); });
    if (encoger(s)) return true;
    c.innerHTML = antes;
    return false;
  }
  function partir(s, nivel) {
    var c = s.querySelector('.contenido'), n = s.cloneNode(true), nc = n.querySelector('.contenido');
    n.id = s.id + '_cont'; n.setAttribute('data-continuacion', '1'); n.removeAttribute('data-desborda');
    n.classList.remove('compacta', 'muy-compacta'); nc.style.zoom = ''; nc.innerHTML = '';
    var k = n.querySelector('.kicker'), sub = n.querySelector('.subtitle');
    if (k && k.textContent.indexOf('continuación') < 0) k.textContent += ' · continuación';
    if (sub) sub.parentNode.removeChild(sub);
    s.parentNode.insertBefore(n, s.nextSibling);
    escala(s, 0.9);
    while (!cabe(s) && c.children.length > 1) nc.insertBefore(c.lastElementChild, nc.firstChild);
    if (!cabe(s)) {
      var el = c.firstElementChild, filas = el.querySelectorAll('tbody > tr');
      var unidades = filas.length > 1 ? filas : (el.classList.contains('lista') && el.children.length > 1 ? el.children : null);
      if (unidades) {
        var copia = el.cloneNode(true), destino = filas.length > 1 ? copia.querySelector('tbody') : copia;
        var ley = copia.querySelector('.leyenda'), cola = [].slice.call(unidades);
        if (ley) ley.parentNode.removeChild(ley);
        destino.innerHTML = '';
        while (!cabe(s) && cola.length > 1) destino.insertBefore(cola.pop(), destino.firstChild);
        if (destino.children.length) nc.insertBefore(copia, nc.firstChild);
      }
    }
    if (!nc.children.length) {
      n.parentNode.removeChild(n); escala(s, 0.8); s.setAttribute('data-desborda', '1');
      return;
    }
    if (!encoger(s)) s.setAttribute('data-desborda', '1');
    procesar(n, nivel + 1);
  }
  function procesar(s, nivel) {
    s.removeAttribute('data-desborda');
    if (encoger(s) || alLado(s)) return;
    if (nivel < 6) partir(s, nivel); else s.setAttribute('data-desborda', '1');
  }
  function numerar() {
    var pag = {};
    [].forEach.call(document.querySelectorAll('.slide'), function (s, i) {
      var p = s.querySelector('.footer .pageno');
      if (s.id) pag[s.id] = i + 1;
      if (p) p.textContent = i + 1;
    });
    [].forEach.call(document.querySelectorAll('[data-pag]'), function (x) {
      var p = pag[x.getAttribute('data-pag')];
      if (p) x.textContent = p;
    });
  }
  function ajustar() {
    if (!original) {
      original = [];
      [].forEach.call(document.querySelectorAll('.slide'), function (s) {
        var c = s.querySelector('.body-center > .contenido');
        if (c) original.push([s, c.innerHTML]);
      });
    } else {
      [].forEach.call(document.querySelectorAll('.slide[data-continuacion]'), function (s) { s.parentNode.removeChild(s); });
      original.forEach(function (o) { o[0].querySelector('.contenido').innerHTML = o[1]; });
    }
    original.forEach(function (o) { procesar(o[0], 0); });
    numerar();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', ajustar); else ajustar();
  window.addEventListener('load', ajustar);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(ajustar);
})();
</script>"""


def _documento(titulo, css, cuerpo, script=""):
    return (f'<!DOCTYPE html>\n<html lang="es">\n<head>\n<meta charset="UTF-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>{e(titulo)}</title>\n'
            f'{FUENTES_WEB}\n<style>\n{css}\n</style>\n</head>\n<body>\n{cuerpo}\n{script}</body>\n</html>\n')


def _resumen_al_inicio(laminas):
    """El resumen ejecutivo abre el memo: va justo después del índice (o de la portada), antes del primer divider.
    Solo cambia el orden; no toca el texto de ninguna lámina."""
    resumen = next((l for l in laminas if str(l.get("id")) == "resumen"), None)
    if resumen is None:
        return laminas
    resto = [l for l in laminas if l is not resumen]
    ids = [str(l.get("id")) for l in resto]
    pos = ids.index("indice") + 1 if "indice" in ids else (1 if ids[:1] == ["portada"] else 0)
    return resto[:pos] + [resumen] + resto[pos:]


AL_ANEXO = ("ficha", "calidad")      # contexto general: abren el anexo, en este orden


def _contexto_al_anexo(laminas):
    """La ficha societaria y la calidad del dato salen del cuerpo y abren el anexo, justo después de divider_anexo.
    Solo cambia el orden; no toca el texto. Sin divider_anexo no hay a dónde llevarlas y se quedan donde están."""
    ids = [str(l.get("id")) for l in laminas]
    if "divider_anexo" not in ids:
        return laminas
    movidas = [l for lid in AL_ANEXO for l in laminas if str(l.get("id")) == lid]
    if not movidas:
        return laminas
    resto = [l for l in laminas if str(l.get("id")) not in AL_ANEXO]
    pos = [str(l.get("id")) for l in resto].index("divider_anexo") + 1
    return resto[:pos] + movidas + resto[pos:]


def html_memo_largo(memo_largo, empresa="", valoracion=None, dibujados=None):
    largo = como_objeto(memo_largo)
    valoracion = _dict(valoracion)
    laminas = [l for l in _lista(largo.get("laminas") if isinstance(largo, dict) else largo) if isinstance(l, dict)]
    if not laminas:
        raise ValueError("memo_largo debe traer la lista laminas")
    laminas = _contexto_al_anexo(_resumen_al_inicio(laminas))
    paginas ={str(l.get("id")): i for i, l in enumerate(laminas, 1)}
    sin_molde, cuerpo = [], []
    for i, l in enumerate(laminas, 1):
        lid = str(l.get("id") or "")
        if lid == "portada":
            cuerpo.append(cover_slide(l.get("titulo"), l.get("subtitulo"),
                                      l.get("kicker") or "Nota de inversión · Confidencial"))
        elif lid == "indice":
            cuerpo.append(_indice(l, laminas, paginas))
        else:
            cuerpo.append(_lamina(l, i, sin_molde, valoracion, dibujados))
    titulo = f"Memo · {empresa}" if empresa else "Memo de inversión"
    return (_documento(titulo, ROOT_CSS + CSS_BASE + CSS_MEMO, "\n".join(cuerpo), AJUSTE_JS), len(laminas),
            sorted(set(sin_molde)))


# ---------------------------------------------------------------------------
# Memo intermedio: una selección fija de láminas del memo largo, sin texto nuevo del agente
# ---------------------------------------------------------------------------
INTERMEDIO = ("resumen", "base", "trayectoria", "crecimiento_real", "margenes", "balance", "kpis_3", "scorecard",
              "firmeza", "mercado", "competencia", "puente", "credibilidad", "evaluacion", "corredor", "muestras",
              "football", "retorno", "veredicto", "sensibilidad", "riesgos", "preguntas", "lectura_final")


def html_memo_intermedio(memo_largo, empresa="", valoracion=None):
    """(html, número de láminas, ids de INTERMEDIO que el memo largo no trae). Las láminas salen tal cual del memo
    largo, así que las cifras son las mismas por construcción. Abre con la portada y una lámina de contexto y
    contenido; cada lámina dice en su nota de fuente en qué sección del memo largo está el detalle.
    Si el memo largo no trae ninguna de las láminas de la lista, el html es None."""
    largo = como_objeto(memo_largo)
    valoracion = _dict(valoracion)
    todas = [l for l in _lista(largo.get("laminas") if isinstance(largo, dict) else largo) if isinstance(l, dict)]
    por_id, seccion, actual = {}, {}, None
    for l in todas:
        lid = str(l.get("id") or "")
        por_id.setdefault(lid, l)
        if lid.startswith("divider"):
            actual = l
        elif actual is not None:
            seccion.setdefault(lid, actual)
    elegidas = [por_id[i] for i in INTERMEDIO if i in por_id]
    faltan = [i for i in INTERMEDIO if i not in por_id]
    if not elegidas:
        return None, 0, faltan

    portada, ficha = por_id.get("portada"), _dict(por_id.get("ficha"))
    cuerpo = []
    if portada:
        cuerpo.append(cover_slide(portada.get("titulo"), portada.get("subtitulo"), "Resumen ejecutivo · Confidencial"))
    pagina_contexto = len(cuerpo) + 1
    primera = pagina_contexto + 1

    filas, vistos = "", []
    for i, l in enumerate(elegidas):
        d = seccion.get(str(l.get("id")))
        if d is None or any(d is v for v in vistos):
            continue
        borde = "border-top:1px solid var(--line);" if vistos else ""
        vistos.append(d)
        frase = d.get("subtitulo") or _dict(d.get("banner")).get("texto")
        filas += f"""<div style="display:flex;flex-direction:row;align-items:baseline;gap:16px;padding:8px 0;{borde}">
          <div style="width:28px;font-family:'Lora',Georgia,serif;font-weight:500;font-size:16px;color:var(--gold);flex:none;">{e(d.get("seccion") or "")}</div>
          <div style="width:190px;font-weight:700;font-size:11.5px;color:var(--ink);line-height:1.3;flex:none;">{e(d.get("titulo"))}</div>
          <div style="flex:1;font-size:9.5px;line-height:1.4;color:var(--body);">{e(frase)}</div>
          <div data-pag="{e(l.get("id"))}" style="width:52px;text-align:right;font-size:9px;color:var(--body);white-space:nowrap;flex:none;">{primera + i}</div>
        </div>"""
    nota = (f"Este resumen reúne {len(elegidas)} de las {len(todas)} láminas del memo largo, sin cambiarles el texto. "
            "El detalle de cada tema y el anexo están en el memo largo.")
    cuerpo.append(f"""
<section class="slide" id="contexto">
  <div class="pad pad-flex">
    {head("Contexto y contenido", ficha.get("titulo") or "Qué cubre este resumen", ficha.get("subtitulo"))}
    <div class="body-center"><div class="contenido">
      <div>{filas}</div>
      <div class="banner"><b>Cómo leerlo</b>{e(nota)}</div>
    </div></div>
  </div>
  {footer(page=str(pagina_contexto))}
</section>
""")
    for i, l in enumerate(elegidas):
        d = seccion.get(str(l.get("id")))
        donde = "Detalle en el memo largo" + (
            f", sección {d.get('seccion') or ''} ({d.get('titulo')})." if d is not None and d.get("titulo") else ".")
        fuente = str(l.get("fuente") or "").strip()
        copia = dict(l, fuente=(fuente + " " if fuente else "") + donde)
        cuerpo.append(_lamina(copia, primera + i, [], valoracion))
    titulo = f"Resumen ejecutivo · {empresa}" if empresa else "Resumen ejecutivo"
    return _documento(titulo, ROOT_CSS + CSS_BASE + CSS_MEMO, "\n".join(cuerpo), AJUSTE_JS), len(cuerpo), faltan


# ---------------------------------------------------------------------------
# Memo corto
# ---------------------------------------------------------------------------
def _bloque_corto(b):
    tipo = str(b.get("tipo") or "").lower()
    contenido = [c for c in _lista(b.get("contenido"))]
    titulo = f'<h3>{e(b.get("titulo_afirmacion"))}</h3>' if b.get("titulo_afirmacion") else ""
    partes = []
    if tipo == "tabla_resumen":
        for t in contenido:
            t = _dict(t)
            filas, resaltada = _lista(t.get("filas")), t.get("fila_resaltada")
            cab = "".join(f"<th>{e(c)}</th>" for c in _lista(t.get("columnas")))
            cuerpo = ""
            for i, fila in enumerate(filas):
                celdas = fila if isinstance(fila, list) else list(_dict(fila).values())
                clase = ' class="res"' if resaltada is not None and str(resaltada) in (str(i), str(i - len(filas))) else ""
                cuerpo += f"<tr{clase}>" + "".join(f"<td>{e(c)}</td>" for c in celdas) + "</tr>"
            partes.append(f"<table><thead><tr>{cab}</tr></thead><tbody>{cuerpo}</tbody></table>")
    elif tipo == "fichas":
        partes.append('<div class="fichas">' + "".join(
            f'<div class="ficha"><div class="c">{e(_dict(f).get("cifra"))}</div><div class="e">{e(_dict(f).get("etiqueta"))}</div>'
            f'<div class="x">{e(_dict(f).get("explicacion"))}</div></div>' for f in contenido) + "</div>")
    elif tipo == "tarjetas":
        partes.append('<div class="tarjetas">' + "".join(
            f'<div class="tarjeta"><div class="rol">{e(_dict(t).get("rol"))}</div><div class="nm">{e(_dict(t).get("nombre"))}</div>'
            f'<div class="tx">{e(_dict(t).get("texto"))}</div></div>' for t in contenido) + "</div>")
    elif tipo == "caja":
        for c in contenido:
            c = _dict(c)
            oscura = " oscura" if str(c.get("variante") or "").lower().startswith("osc") else ""
            negrilla = f'<b>{e(c.get("negrilla"))}</b> ' if c.get("negrilla") else ""
            partes.append(f'<div class="caja{oscura}">{negrilla}{e(c.get("texto"))}</div>')
    else:
        for c in contenido:
            partes.append(f'<p>{e(c.get("texto") if isinstance(c, dict) else c)}</p>')
    return f'<div class="bloque">{titulo}{"".join(partes)}</div>'


def html_memo_corto(memo_corto, empresa=""):
    corto = _dict(memo_corto)
    secciones = [s for s in _lista(corto.get("secciones")) if isinstance(s, dict)]
    if not secciones:
        raise ValueError("memo_corto debe traer la lista secciones")
    por_pagina = {}
    for s in secciones:
        try:
            pagina = int(s.get("pagina") or 1)
        except (TypeError, ValueError):
            pagina = 1
        por_pagina.setdefault(pagina, []).append(s)
    hojas = []
    for n, pagina in enumerate(sorted(por_pagina), 1):
        cabeza = (f'<div class="banda"><span class="logo-word">ATOMO PARTNERS</span><h1>{e(corto.get("titulo") or empresa)}</h1>'
                  f'<div class="sub">{e(corto.get("subtitulo"))}</div></div>') if n == 1 else '<div class="cabeza"></div>'
        cuerpo, notas = "", []
        for s in por_pagina[pagina]:
            cuerpo += f'<h2><span class="n">{e(s.get("n"))}</span>{e(s.get("titulo"))}</h2>'
            cuerpo += "".join(_bloque_corto(b) for b in _lista(s.get("bloques")) if isinstance(b, dict))
            if s.get("nota_de_fuente"):
                notas.append(str(s["nota_de_fuente"]))
        nota = f'<div class="nota">{e(" ".join(notas))}</div>' if notas else ""
        hojas.append(f'<section class="hoja">{cabeza}{cuerpo}{nota}'
                     f'<div class="pie"><span>ATOMO PARTNERS · CONFIDENCIAL</span><span>{n}</span></div></section>')
    titulo = f"Memo corto · {corto.get('titulo') or empresa}"
    return _documento(titulo, CSS_CORTO, "\n".join(hojas)), len(hojas)


def renderizar_memo(payload, cfg=None):
    empresa = str(payload.get("empresa") or "")
    dibujados = []
    largo_html, laminas, sin_molde = html_memo_largo(payload.get("memo_largo"), empresa, payload.get("valoracion"),
                                                     dibujados)
    intermedio_html, laminas_intermedio, intermedio_sin = html_memo_intermedio(
        payload.get("memo_largo"), empresa, payload.get("valoracion"))
    salida = {"version_render": VERSION_RENDER, "memo_largo_html": largo_html, "memo_corto_html": None,
              "memo_intermedio_html": intermedio_html,
              "resumen": {"laminas": laminas, "hojas_corto": 0, "laminas_intermedio": laminas_intermedio,
                          "intermedio_sin": intermedio_sin, "graficos_como_tabla": sin_molde,
                          "graficos_de_valoracion": dibujados,
                          "formato": "HTML 960×540, paleta azul, portada de montañas (atomo-deck-generator)",
                          "ajuste_de_texto": "en el navegador: si el cuerpo de una lámina no cabe se reduce hasta 80%, se pone el gráfico al lado del texto o se abre una lámina de continuación (el número de láminas puede subir); solo un bloque que no se puede partir queda marcado (data-desborda) y recortado"}}
    if payload.get("memo_corto"):
        salida["memo_corto_html"], salida["resumen"]["hojas_corto"] = html_memo_corto(payload.get("memo_corto"), empresa)
    return salida
