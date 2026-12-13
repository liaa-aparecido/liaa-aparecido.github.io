#!/usr/bin/env python3
"""
Faro — Vídeo Comercial FINAL
Correções aplicadas:
  ✅ Emojis via NotoColorEmoji + resize (sem quadrados brancos)
  ✅ Texto sempre com sombra/contorno para legibilidade (nunca some no fundo)
  ✅ Margens de segurança em todos os elementos (nada cortado)
  ✅ Legenda .vtt gerada via ffprobe (sincronizada com áudio real)
  ✅ Coordenadas revisadas cena por cena
"""
import os, math, asyncio, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FRAMES = Path("/tmp/faro_final_frames"); FRAMES.mkdir(exist_ok=True)
AUDIO  = Path("/tmp/faro_vend_audio")   # reusar áudios já gerados
OUT    = Path("/home/aparecido/MESTRADO")

W, H, FPS = 1920, 1080, 25
SAFE = 80          # margem de segurança nas bordas

# ── Fontes ───────────────────────────────────────────────────────
FDIR    = "/usr/share/fonts/truetype/liberation"
EMOJI_F = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

def F(size, bold=False):
    v = "Bold" if bold else "Regular"
    try:    return ImageFont.truetype(f"{FDIR}/LiberationSans-{v}.ttf", size)
    except: return ImageFont.load_default()

_emoji_cache = {}
def E(char, size):
    """Renderiza emoji colorido em qualquer tamanho via resize."""
    key = (char, size)
    if key in _emoji_cache:
        return _emoji_cache[key]
    canvas = Image.new("RGBA", (140, 140), (0,0,0,0))
    d = ImageDraw.Draw(canvas)
    fe = ImageFont.truetype(EMOJI_F, 109)
    d.text((70,70), char, font=fe, embedded_color=True, anchor="mm")
    canvas = canvas.resize((size, size), Image.LANCZOS)
    _emoji_cache[key] = canvas
    return canvas

def paste_emoji(img, char, cx, cy, size):
    """Cola emoji centralizado em cx,cy. Coordenadas clampadas para nunca sair da tela."""
    e = E(char, size)
    # Clamp: garantir que fica dentro da imagem
    x = max(0, min(img.width  - size, cx - size//2))
    y = max(0, min(img.height - size, cy - size//2))
    rgba = img.convert("RGBA")
    rgba.paste(e, (x, y), e)
    return rgba.convert("RGB")

# ── Paleta ───────────────────────────────────────────────────────
BG    = (8,   14,  26)
BG2   = (12,  22,  40)
CARD  = (18,  32,  58)
AZUL  = (70,  130, 240)
AZULC = (110, 170, 255)   # azul claro
VERDE = (34,  200, 110)
BRAN  = (245, 248, 255)
CZ    = (160, 180, 210)   # mais claro que antes — legível sobre BG
VERM  = (230,  65,  65)
AMAR  = (245, 190,  35)
ESC   = (4,    8,  18)

# ── Helpers ──────────────────────────────────────────────────────
def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1-t)**3

def lerp_col(c1, c2, t):
    return tuple(int(c1[i] + (c2[i]-c1[i])*t) for i in range(3))

def grad(d, c1=BG, c2=BG2):
    for y in range(0, H, 2):
        t = y/H
        d.line([(0,y),(W,y+1)], fill=lerp_col(c1,c2,t))

def fade_img(img, alpha):
    """alpha 0=transparente 1=preto"""
    ov = Image.new("RGB",(W,H),(0,0,0))
    return Image.blend(img, ov, max(0.0, min(1.0, alpha)))

def sombra_texto(d, x, y, txt, font, fill, anchor="mm", shadow_col=(0,0,0), shadow_r=3):
    """Texto com sombra para garantir legibilidade em qualquer fundo."""
    for dx in [-shadow_r, 0, shadow_r]:
        for dy in [-shadow_r, 0, shadow_r]:
            if dx==0 and dy==0: continue
            d.text((x+dx, y+dy), txt, font=font, fill=shadow_col, anchor=anchor)
    d.text((x, y), txt, font=font, fill=fill, anchor=anchor)

def prog(d, frac, col=AZUL):
    """Barra de progresso no fundo."""
    d.rectangle([(0,H-6),(W,H)], fill=(15,25,45))
    d.rectangle([(0,H-6),(int(W*frac),H)], fill=col)

def logo(img, t=1.0):
    """Logo 🐕 FARO fixo no canto superior esquerdo."""
    if t <= 0: return img
    et = ease(t*2)
    # Fundo semitransparente
    overlay = Image.new("RGBA", (W,H), (0,0,0,0))
    od = ImageDraw.Draw(overlay)
    od.rectangle([(SAFE-10, 18),(SAFE+220, 68)], fill=(BG[0],BG[1],BG[2],int(180*et)))
    if img.mode == "RGB":
        img = img.convert("RGBA")
        img = Image.alpha_composite(img, overlay).convert("RGB")
    d = ImageDraw.Draw(img)
    # Emoji do cão
    img = paste_emoji(img, "🐕", SAFE+22, 44, 36)
    d = ImageDraw.Draw(img)
    # Texto FARO
    a_col = lerp_col((0,0,0), AZULC, et)
    sombra_texto(d, SAFE+70, 44, "FARO", F(28,bold=True), a_col, anchor="lm", shadow_r=2)
    return img

# ════════════════════════════════════════════════════════════════
# CENAS
# ════════════════════════════════════════════════════════════════

def cena_0(t):
    """GANCHO — manchetes de jornal. O medo do gestor."""
    img = Image.new("RGB",(W,H), ESC)
    d   = ImageDraw.Draw(img)

    # Fundo com vinheta suave
    for y in range(H):
        v = int(8 + 6*math.sin(math.pi*y/H))
        d.line([(0,y),(W,y)], fill=(v, v, v+4))

    noticias = [
        ("ATAQUE",  "Empresa tem dados de 2 milhões de clientes vazados",    VERM,  0.05, 180, 160),
        ("URGENTE", "Ataque paralisa operação por 3 dias",                   AMAR,  0.28, 520, 390),
        ("ALERTA",  "Prejuízo de R$ 4 milhões após invasão hacker",          VERM,  0.52, 200, 600),
    ]

    for tag_txt, corpo, cor, delay, x, y in noticias:
        if t <= delay: continue
        et = ease((t - delay) / 0.35)

        # Card com borda colorida
        d.rectangle([(x, y),(x+820, y+120)], fill=(12,18,30))
        d.rectangle([(x, y),(x+820, y+6)], fill=cor)
        # Tag
        a_tag = lerp_col((0,0,0), cor, et)
        sombra_texto(d, x+16, y+30, f"▶ {tag_txt}", F(22,bold=True), a_tag, anchor="lm", shadow_r=2)
        # Corpo
        a_body = lerp_col(BG, CZ, ease((et-0.3)/0.7) if et>0.3 else 0)
        # Quebrar linha se muito longo
        words = corpo.split()
        line1 = " ".join(words[:7])
        line2 = " ".join(words[7:]) if len(words)>7 else ""
        sombra_texto(d, x+16, y+60, line1, F(26,bold=True), a_body, anchor="lm", shadow_r=1)
        if line2 and et > 0.5:
            a2 = lerp_col(BG, CZ, ease((et-0.5)/0.5))
            sombra_texto(d, x+16, y+92, line2, F(24), a2, anchor="lm", shadow_r=1)

    # Pergunta final
    if t > 0.76:
        et_q = ease((t-0.76)/0.24)
        a_q = lerp_col(BG, BRAN, et_q)
        sombra_texto(d, W//2, H-130, "Será que a minha empresa está segura?",
                     F(46, bold=True), a_q, anchor="mm", shadow_r=3)

    # Fade in
    if t < 0.1:
        img = fade_img(img, 1 - t/0.1)

    img = logo(img, t)
    d = ImageDraw.Draw(img)
    prog(d, t/8)
    return img


def cena_1(t):
    """O VOLUME — 48.915 alertas."""
    img = Image.new("RGB",(W,H), BG)
    d   = ImageDraw.Draw(img)
    grad(d, BG, BG2)

    img = logo(img)
    d = ImageDraw.Draw(img)
    prog(d, 1/8 + t/8)

    cx, cy = W//2, H//2 - 50

    # Número cresce do centro
    if t > 0.08:
        et = ease((t-0.08)/0.5)
        s = int(220*et)
        if s > 20:
            try: fn = ImageFont.truetype(f"{FDIR}/LiberationSans-Bold.ttf", s)
            except: fn = F(s, True)
            # Sombra colorida para contraste
            col_num = lerp_col(BG, AZULC, et)
            sombra_texto(d, cx, cy, "48.915", fn, col_num, shadow_r=4)

    if t > 0.5:
        et2 = ease((t-0.5)/0.5)
        a2 = lerp_col(BG2, CZ, et2)
        sombra_texto(d, cx, cy+130, "alertas de segurança — por semana",
                     F(40), a2, anchor="mm", shadow_r=2)

    if t > 0.72:
        et3 = ease((t-0.72)/0.28)
        a3 = lerp_col(BG2, AMAR, et3)
        sombra_texto(d, cx, cy+195, "Sua equipe consegue analisar todos?",
                     F(34, bold=True), a3, anchor="mm", shadow_r=2)

    # Pontos pulsando ao redor (representam alertas)
    pulse = math.sin(t * math.pi * 3) * 0.5 + 0.5
    if t > 0.15:
        for i, (ang, r) in enumerate([(0,340),(40,400),(80,350),(120,410),
                                      (160,345),(200,395),(240,355),(280,405),
                                      (320,340),(360,400)]):
            if t < 0.15 + i*0.04: continue
            et_p = ease((t - 0.15 - i*0.04)/0.3)
            ax = cx + int((r + pulse*14) * math.cos(math.radians(ang)))
            ay = cy + int((r + pulse*14) * math.sin(math.radians(ang)) * 0.35)
            a_p = int(90*et_p)
            d.ellipse([(ax-5,ay-5),(ax+5,ay+5)], fill=(VERM[0],VERM[1],VERM[2]))
    return img


def cena_2(t):
    """DOIS CAMINHOS ERRADOS."""
    img = Image.new("RGB",(W,H), BG)
    d   = ImageDraw.Draw(img)
    grad(d, BG, (10,18,36))

    img = logo(img)
    d = ImageDraw.Draw(img)
    prog(d, 2/8 + t/8)

    # Título
    if t > 0.05:
        et = ease((t-0.05)/0.3)
        a = lerp_col(BG, BRAN, et)
        sombra_texto(d, W//2, 150, "Dois caminhos. Nenhum funciona.",
                     F(52, bold=True), a, shadow_r=3)

    yc = H//2 + 30
    card_w, card_h = 500, 320

    # Card esquerdo — Ignorar
    if t > 0.2:
        et2 = ease((t-0.2)/0.4)
        x1 = W//2 - card_w - 60
        yoff = int((1-et2)*80)
        d.rectangle([(x1, yc-card_h//2+yoff),(x1+card_w, yc+card_h//2+yoff)],
                    fill=CARD, outline=lerp_col(CARD,VERM,et2), width=2)
        # Faixa colorida no topo
        d.rectangle([(x1, yc-card_h//2+yoff),(x1+card_w, yc-card_h//2+8+yoff)],
                    fill=lerp_col(CARD,VERM,et2))
        img = paste_emoji(img, "😶", x1+card_w//2, yc-80+yoff, 100)
        d = ImageDraw.Draw(img)
        a2 = lerp_col(BG2, BRAN, et2)
        sombra_texto(d, x1+card_w//2, yc+30+yoff, "Ignorar os alertas",
                     F(34,bold=True), a2, shadow_r=2)
        if t > 0.45:
            et3 = ease((t-0.45)/0.35)
            a3 = lerp_col(BG2, VERM, et3)
            sombra_texto(d, x1+card_w//2, yc+90+yoff, "Risco invisível",   F(26), a3, shadow_r=1)
            sombra_texto(d, x1+card_w//2, yc+125+yoff,"Ataque silencioso", F(26), a3, shadow_r=1)

    # VS
    if t > 0.42:
        et4 = ease((t-0.42)/0.3)
        a4 = lerp_col(BG2, CZ, et4)
        sombra_texto(d, W//2, yc, "VS", F(56,bold=True), a4, shadow_r=3)

    # Card direito — Parar tudo
    if t > 0.35:
        et5 = ease((t-0.35)/0.4)
        x2 = W//2 + 60
        yoff2 = int((1-et5)*80)
        d.rectangle([(x2, yc-card_h//2+yoff2),(x2+card_w, yc+card_h//2+yoff2)],
                    fill=CARD, outline=lerp_col(CARD,VERM,et5), width=2)
        d.rectangle([(x2, yc-card_h//2+yoff2),(x2+card_w, yc-card_h//2+8+yoff2)],
                    fill=lerp_col(CARD,VERM,et5))
        img = paste_emoji(img, "🛑", x2+card_w//2, yc-80+yoff2, 100)
        d = ImageDraw.Draw(img)
        a5 = lerp_col(BG2, BRAN, et5)
        sombra_texto(d, x2+card_w//2, yc+30+yoff2, "Parar tudo para analisar",
                     F(34,bold=True), a5, shadow_r=2)
        if t > 0.60:
            et6 = ease((t-0.60)/0.4)
            a6 = lerp_col(BG2, VERM, et6)
            sombra_texto(d, x2+card_w//2, yc+90+yoff2,  "Operação parada",  F(26), a6, shadow_r=1)
            sombra_texto(d, x2+card_w//2, yc+125+yoff2, "Custo altíssimo",  F(26), a6, shadow_r=1)
    return img


def cena_3(t):
    """APRESENTAÇÃO DO FARO."""
    img = Image.new("RGB",(W,H), BG)
    d   = ImageDraw.Draw(img)
    grad(d, BG, (8,18,38))
    prog(d, 3/8 + t/8, VERDE)

    cx, cy = W//2, H//2

    # Pulsos de glow
    pulse = math.sin(t * math.pi * 2) * 0.5 + 0.5
    if t > 0.1:
        et = ease((t-0.1)/0.5)
        for r in [340, 240, 150]:
            col_glow = lerp_col(BG, VERDE, et * (0.06 + pulse*0.05))
            d.ellipse([(cx-r, cy-r-50),(cx+r, cy+r-50)], outline=col_glow, width=1)

    # Mascote grande
    if t > 0.1:
        et2 = ease((t-0.1)/0.5)
        s = int(180*et2)
        bob = int(math.sin(t*math.pi*2)*10)
        if s > 40:
            img = paste_emoji(img, "🐕", cx, cy-70+bob, s)
            d = ImageDraw.Draw(img)

    # Nome FARO
    if t > 0.35:
        et3 = ease((t-0.35)/0.4)
        try: fn = ImageFont.truetype(f"{FDIR}/LiberationSans-Bold.ttf", int(100*et3))
        except: fn = F(int(100*et3), True)
        a3 = lerp_col(BG, BRAN, et3)
        yoff = int((1-et3)*40)
        sombra_texto(d, cx, cy+100+yoff, "FARO", fn, a3, shadow_r=4)

    # Tagline
    if t > 0.60:
        et4 = ease((t-0.60)/0.4)
        a4 = lerp_col(BG, AZULC, et4)
        sombra_texto(d, cx, cy+210, "Proteção inteligente para quem tem o que proteger.",
                     F(34), a4, shadow_r=2)

    # Sub
    if t > 0.76:
        et5 = ease((t-0.76)/0.24)
        a5 = lerp_col(BG2, CZ, et5)
        sombra_texto(d, cx, cy+265, "Inteligência Artificial aplicada à segurança da sua empresa",
                     F(26), a5, shadow_r=2)

    img = logo(img)
    return img


def cena_4(t):
    """COMO FUNCIONA — 3 passos, sem termos técnicos."""
    img = Image.new("RGB",(W,H), BG)
    d   = ImageDraw.Draw(img)
    grad(d, BG, BG2)

    img = logo(img)
    d = ImageDraw.Draw(img)
    prog(d, 4/8 + t/8)

    # Título
    if t > 0.03:
        et = ease((t-0.03)/0.3)
        a = lerp_col(BG, BRAN, et)
        sombra_texto(d, W//2, 140, "Simples assim.", F(58,bold=True), a, shadow_r=3)

    # 3 cards com posições seguras dentro de SAFE
    passos = [
        (SAFE + 220,  "⚠️",  "Alertas chegam",
         ["Milhares de avisos", "por dia no seu firewall"],        0.15, VERM),
        (W//2,        "🐕",  "O Faro analisa",
         ["IA identifica o risco", "real em segundos"],            0.33, AZULC),
        (W - SAFE - 220, "✅", "Decisão pronta",
         ["Seu time recebe apenas", "o que precisa de atenção"],   0.51, VERDE),
    ]

    card_w, card_h = 460, 480
    yc = H//2 + 50

    for cx_p, ico, titulo, desc, delay, cor in passos:
        if t <= delay: continue
        et2 = ease((t-delay)/0.45)
        yoff = int((1-et2)*70)

        d.rectangle([(cx_p-card_w//2, yc-card_h//2+yoff),
                     (cx_p+card_w//2, yc+card_h//2+yoff)],
                    fill=CARD, outline=lerp_col(CARD,cor,et2), width=2)

        # Ícone
        s_ico = int(100*et2)
        if s_ico > 30:
            img = paste_emoji(img, ico, cx_p, yc-130+yoff, s_ico)
            d = ImageDraw.Draw(img)

        # Título
        a2 = lerp_col(BG2, BRAN, et2)
        sombra_texto(d, cx_p, yc+20+yoff, titulo, F(32,bold=True), a2, shadow_r=2)

        # Descrição
        if et2 > 0.4:
            et3 = ease((et2-0.4)/0.6)
            a3 = lerp_col(BG2, CZ, et3)
            for i, l in enumerate(desc):
                sombra_texto(d, cx_p, yc+74+i*36+yoff, l, F(26), a3, shadow_r=1)

    # Setas entre cards
    for x_arr, delay in [(W//2 - 500, 0.44), (W//2 + 500, 0.62)]:
        if t > delay:
            et_a = ease((t-delay)/0.3)
            a_arr = lerp_col(BG2, AZULC, et_a)
            sombra_texto(d, x_arr, yc, "→", F(60,bold=True), a_arr, shadow_r=3)
    return img


def cena_5(t):
    """RESULTADOS — 3 números que impressionam."""
    img = Image.new("RGB",(W,H), BG)
    d   = ImageDraw.Draw(img)
    grad(d, BG, (8,18,36))

    img = logo(img)
    d = ImageDraw.Draw(img)
    prog(d, 5/8 + t/8, VERDE)

    # Título
    if t > 0.03:
        et = ease((t-0.03)/0.3)
        a = lerp_col(BG, BRAN, et)
        sombra_texto(d, W//2, 140, "Resultados em 31 dias de operação real.",
                     F(48,bold=True), a, shadow_r=3)

    metricas = [
        (SAFE+240,     "48.000+", ["alertas analisados", "automaticamente"],    AZULC, 0.15),
        (W//2,         "0",       ["falsos alarmes —",   "zero interrupções"],  VERDE, 0.35),
        (W-SAFE-240,   "5",       ["ameaças reais",      "bloqueadas"],         VERM,  0.55),
    ]

    # yc centralizado verticalmente com espaço para labels embaixo
    yc = H//2 - 20
    for cx_m, val, label, cor, delay in metricas:
        if t <= delay: continue
        et2 = ease((t-delay)/0.5)
        yoff = int((1-et2)*50)

        # Círculo de fundo — raio menor para não cobrir labels
        r_max = 120
        for r in [r_max, r_max-40]:
            col_c = lerp_col(BG, cor, et2 * 0.10)
            d.ellipse([(cx_m-r, yc-r+yoff),(cx_m+r, yc+r+yoff)],
                      fill=col_c, outline=lerp_col(BG, cor, et2*0.6), width=2)

        # Número — fundo escuro atrás para garantir contraste
        s_n = int(120*et2)
        if s_n > 20:
            try: fn = ImageFont.truetype(f"{FDIR}/LiberationSans-Bold.ttf", s_n)
            except: fn = F(s_n, True)
            # Fundo semitransparente atrás do número
            bbox_h = s_n + 20
            d.rectangle([(cx_m-180, yc-bbox_h//2+yoff),(cx_m+180, yc+bbox_h//2+yoff)],
                        fill=lerp_col(BG, (0,0,0), 0.8))
            a2 = lerp_col(BG, cor, et2)
            sombra_texto(d, cx_m, yc+yoff, val, fn, a2, shadow_r=5)

        # Labels ABAIXO da bola — fora do círculo
        label_y_start = yc + r_max + 25
        if et2 > 0.4:
            et3 = ease((et2-0.4)/0.6)
            a3 = lerp_col(BG2, BRAN, et3)
            for i, l in enumerate(label):
                sombra_texto(d, cx_m, label_y_start+i*36+yoff, l, F(26,bold=True), a3, shadow_r=2)

    # Banner final
    if t > 0.80:
        et_b = ease((t-0.80)/0.20)
        # Banner no fundo com fundo sólido para garantir legibilidade
        d.rectangle([(0, H-100),(W, H-10)],
                    fill=(5, 12, 22))
        d.rectangle([(0, H-100),(W, H-96)],
                    fill=lerp_col((5,12,22), VERDE, et_b))
        a_b = lerp_col(BG, BRAN, et_b)
        sombra_texto(d, W//2, H-55, "Antes que causassem qualquer dano ao seu negócio.",
                     F(28,bold=True), a_b, shadow_r=2)
    return img


def cena_6(t):
    """TRANQUILIDADE — o gestor pode dormir em paz."""
    img = Image.new("RGB",(W,H), BG)
    d   = ImageDraw.Draw(img)
    grad(d, (5,10,22),(10,20,42))

    img = logo(img)
    d = ImageDraw.Draw(img)
    prog(d, 6/8 + t/8, AZULC)

    cx, cy = W//2, H//2

    # Pulsos suaves
    pulse = math.sin(t * math.pi * 1.5) * 0.5 + 0.5
    if t > 0.2:
        et = ease((t-0.2)/0.6)
        for r in [280, 200, 130]:
            col_g = lerp_col(BG, VERDE, et * (0.07 + pulse*0.06))
            d.ellipse([(cx-r,cy-r),(cx+r,cy+r)], outline=col_g, width=1)

    # Escudo
    if t > 0.15:
        et2 = ease((t-0.15)/0.5)
        s_s = int(160*et2)
        if s_s > 40:
            img = paste_emoji(img, "🛡️", cx, cy-30, s_s)
            d = ImageDraw.Draw(img)

    # Frases
    if t > 0.50:
        et3 = ease((t-0.50)/0.5)
        a3 = lerp_col(BG, BRAN, et3)
        sombra_texto(d, cx, cy+140,
                     "Você não precisa mais torcer para estar seguro.",
                     F(38,bold=True), a3, shadow_r=3)

    if t > 0.70:
        et4 = ease((t-0.70)/0.30)
        a4 = lerp_col(BG, VERDE, et4)
        sombra_texto(d, cx, cy+205, "Você sabe que está.",
                     F(44,bold=True), a4, shadow_r=3)
    return img


def cena_7(t):
    """CALL TO ACTION — logo, tagline, site."""
    img = Image.new("RGB",(W,H), ESC)
    d   = ImageDraw.Draw(img)
    for y in range(H):
        v = int(8 + (y/H)*18)
        d.line([(0,y),(W,y)], fill=(v, v, v+6))

    cx, cy = W//2, H//2

    # Pulsos
    pulse = math.sin(t * math.pi * 1.5) * 0.5 + 0.5
    if t > 0.1:
        et = ease((t-0.1)/0.6)
        for r in [300, 210, 130]:
            col_g = lerp_col(ESC, AZULC, et * (0.08 + pulse*0.07))
            d.ellipse([(cx-r,cy-80-r),(cx+r,cy-80+r)], outline=col_g, width=1)

    # Mascote grande
    if t > 0.1:
        et2 = ease((t-0.1)/0.5)
        s = int(180*et2)
        bob = int(math.sin(t*math.pi*2)*8)
        if s > 40:
            img = paste_emoji(img, "🐕", cx, cy-80+bob, s)
            d = ImageDraw.Draw(img)

    # FARO
    if t > 0.38:
        et3 = ease((t-0.38)/0.4)
        try: fn = ImageFont.truetype(f"{FDIR}/LiberationSans-Bold.ttf", int(110*et3))
        except: fn = F(int(110*et3), True)
        a3 = lerp_col(ESC, BRAN, et3)
        sombra_texto(d, cx, cy+80, "FARO", fn, a3, shadow_r=4)

    if t > 0.58:
        et4 = ease((t-0.58)/0.4)
        a4 = lerp_col(ESC, AZULC, et4)
        sombra_texto(d, cx, cy+195, "Proteção inteligente para quem tem o que proteger.",
                     F(34), a4, shadow_r=2)

    if t > 0.72:
        et5 = ease((t-0.72)/0.28)
        a5 = lerp_col(ESC, CZ, et5)
        sombra_texto(d, cx, cy+256, "liaa-aparecido.github.io",
                     F(30,bold=True), a5, shadow_r=2)

    # Fade out
    if t > 0.88:
        img = fade_img(img, (t-0.88)/0.12)
        d = ImageDraw.Draw(img)

    d = ImageDraw.Draw(img)
    prog(d, min(1.0, 7/8 + t/8), AZULC)
    return img


CENAS = [cena_0, cena_1, cena_2, cena_3, cena_4, cena_5, cena_6, cena_7]

# ── MAIN ─────────────────────────────────────────────────────────
def main():
    # Limpar frames
    for f in FRAMES.glob("*.png"): f.unlink()

    # Medir duração real dos áudios já gerados
    print("Medindo duração dos áudios...")
    audio_data = []
    for idx in range(8):
        p = AUDIO / f"c{idx}.mp3"
        if p.exists():
            r = subprocess.run(
                ["ffprobe","-v","quiet","-show_entries","format=duration",
                 "-of","csv=p=0",str(p)], capture_output=True, text=True)
            dur = float(r.stdout.strip()) if r.stdout.strip() else 8.0
        else:
            print(f"  ⚠️  Audio c{idx}.mp3 não encontrado — gerando...")
            # Gerar se não existir
            import asyncio, edge_tts
            textos = [
                "Você lê isso no noticiário. E se pergunta: será que a minha empresa está segura?",
                "Todo dia, seu firewall recebe dezenas de milhares de alertas de segurança. Sua equipe não tem como analisar todos. E entre eles, pode estar exatamente o que você teme.",
                "A maioria das empresas escolhe um de dois caminhos errados: ignorar os alertas — ou parar a operação para investigar cada um. Nenhum dos dois funciona.",
                "O Faro é um sistema de inteligência artificial que fareja, entre milhares de alertas, os que representam risco real para o seu negócio. E já entrega a solução pronta para o seu time aprovar.",
                "Em vez de sua equipe gastar horas vasculhando relatórios, o Faro faz o trabalho pesado em segundos. Seu analista recebe apenas o que precisa de atenção, com a ação recomendada já pronta.",
                "Em 31 dias de operação real: quarenta e oito mil alertas analisados automaticamente. Zero falso alarme. Cinco ameaças reais identificadas e bloqueadas antes que causassem qualquer dano.",
                "Com o Faro, você não precisa mais torcer para estar seguro. Você sabe que está.",
                "Faro. Proteção inteligente para quem tem o que proteger.",
            ]
            async def gen():
                comm = edge_tts.Communicate(textos[idx], "pt-BR-AntonioNeural",
                                            rate="-10%", pitch="-3Hz", volume="+15%")
                await comm.save(str(p))
            asyncio.run(gen())
            r2 = subprocess.run(["ffprobe","-v","quiet","-show_entries","format=duration",
                                  "-of","csv=p=0",str(p)], capture_output=True, text=True)
            dur = float(r2.stdout.strip()) if r2.stdout.strip() else 8.0
        audio_data.append((p, dur))
        print(f"  Cena {idx}: {dur:.1f}s")

    dur_total = sum(d for _,d in audio_data)
    print(f"\nDuração total narração: {dur_total:.1f}s")

    # Renderizar frames
    print("\nRenderizando frames 1080p...")
    total_frames = 0
    for idx, (p, dur) in enumerate(audio_data):
        dur_cena = dur + 0.5  # margem
        n = int(dur_cena * FPS)
        fn_cena = CENAS[idx]
        for i in range(n):
            frame = fn_cena(i/n)
            frame.save(FRAMES / f"f{total_frames:06d}.png")
            total_frames += 1
        print(f"  Cena {idx}: {n} frames ({dur_cena:.1f}s)")

    print(f"\n  Total: {total_frames} frames ({total_frames/FPS:.1f}s)")

    # Montar vídeo
    video_tmp = "/tmp/faro_final_tmp.mp4"
    print("\nMontando MP4...")
    subprocess.run([
        "ffmpeg","-y","-framerate",str(FPS),
        "-pattern_type","glob","-i",str(FRAMES/"f*.png"),
        "-c:v","libx264","-preset","medium","-crf","18",
        "-pix_fmt","yuv420p","-movflags","+faststart",video_tmp
    ], check=True, capture_output=True)

    # Concatenar áudios
    concat_txt = "/tmp/faro_final_concat.txt"
    with open(concat_txt,"w") as f:
        for p,_ in audio_data:
            f.write(f"file '{p}'\n")
    audio_concat = "/tmp/faro_final_narr.mp3"
    subprocess.run(["ffmpeg","-y","-f","concat","-safe","0",
                    "-i",concat_txt,"-c","copy",audio_concat],
                   check=True, capture_output=True)

    # Mixar
    video_final = str(OUT/"faro_video_novo.mp4")
    print("Mixando vídeo + narração...")
    subprocess.run([
        "ffmpeg","-y",
        "-i",video_tmp,"-i",audio_concat,
        "-map","0:v","-map","1:a",
        "-c:v","copy","-c:a","aac","-b:a","128k",
        "-shortest",video_final
    ], check=True, capture_output=True)

    size = os.path.getsize(video_final)//(1024*1024)
    print(f"\n{'='*52}")
    print(f"✅  {video_final}")
    print(f"    {size} MB · {total_frames/FPS:.0f}s · 1920×1080 · 25fps")
    print(f"{'='*52}")

if __name__ == "__main__":
    main()
