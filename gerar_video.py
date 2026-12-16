#!/usr/bin/env python3
"""
Faro — Vídeo Final com números citados na narração (feedback 16/12)
Roteiro comercial B2B + resultados quantitativos na fala.
"""
import os, math, asyncio, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FRAMES = Path("/tmp/faro_final_frames"); FRAMES.mkdir(exist_ok=True)
AUDIO  = Path("/tmp/faro_vend_audio");  AUDIO.mkdir(exist_ok=True)
OUT    = Path("/home/aparecido/MESTRADO")

W, H, FPS = 1920, 1080, 25
SAFE = 80

FDIR    = "/usr/share/fonts/truetype/liberation"
EMOJI_F = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

def F(size, bold=False):
    v = "Bold" if bold else "Regular"
    try:    return ImageFont.truetype(f"{FDIR}/LiberationSans-{v}.ttf", size)
    except: return ImageFont.load_default()

_emoji_cache = {}
def E(char, size):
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
    e = E(char, size)
    x = max(0, min(img.width - size, cx - size//2))
    y = max(0, min(img.height - size, cy - size//2))
    rgba = img.convert("RGBA")
    rgba.paste(e, (x, y), e)
    return rgba.convert("RGB")

# Paleta
BG    = (8,  14, 26)
BG2   = (12, 22, 40)
CARD  = (18, 32, 58)
AZULC = (110,170,255)
VERDE = (34, 200,110)
BRAN  = (245,248,255)
CZ    = (160,180,210)
VERM  = (230, 65, 65)
AMAR  = (245,190, 35)
ESC   = (4,  8, 18)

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
    ov = Image.new("RGB",(W,H),(0,0,0))
    return Image.blend(img, ov, max(0.0, min(1.0, alpha)))

def sombra_texto(d, x, y, txt, font, fill, anchor="mm", sr=3):
    for dx in [-sr,0,sr]:
        for dy in [-sr,0,sr]:
            if dx==0 and dy==0: continue
            d.text((x+dx,y+dy), txt, font=font, fill=(0,0,0), anchor=anchor)
    d.text((x,y), txt, font=font, fill=fill, anchor=anchor)

def prog(d, frac, col=AZULC):
    d.rectangle([(0,H-6),(W,H)], fill=(15,25,45))
    d.rectangle([(0,H-6),(int(W*frac),H)], fill=col)

def logo(img, t=1.0):
    if t <= 0: return img
    et = ease(t*2)
    d = ImageDraw.Draw(img)
    d.rectangle([(SAFE-10,18),(SAFE+220,68)], fill=(BG[0],BG[1],BG[2]))
    img = paste_emoji(img, "🐕", SAFE+22, 44, 36)
    d = ImageDraw.Draw(img)
    a = lerp_col(BG, AZULC, et)
    sombra_texto(d, SAFE+70, 44, "FARO", F(28,bold=True), a, anchor="lm", sr=2)
    return img

# ── Roteiro COM NÚMEROS na fala ──────────────────────────────────
ROTEIRO = [
    (0, "Você lê isso no noticiário e se pergunta: será que a minha empresa está segura? "
        "O Faro responde a isso com números, não com achismo. Escuta só."),
    (1, "Em uma semana de operação real, o firewall recebeu quarenta e oito mil novecentos e quinze alertas de segurança. "
        "Desses, oitenta e sete vírgula três por cento — quarenta e dois mil seiscentos e trinta e nove — "
        "o firewall já tinha tratado sozinho. Barulho, não ameaça."),
    (2, "O Faro correlaciona o sistema de detecção com o firewall usando uma chave exata, o Community ID. "
        "Do que passou — seis mil e doze fluxos — quase tudo era tráfego legítimo de um host interno: "
        "seis mil quatrocentos e noventa e cinco alertas de falsos positivos."),
    (3, "Sobrou o que importava: oito alertas de exploit real. CVE vinte mil e vinte e um, três cinco três nove quatro — "
        "o Realtek SDK, atacando pela porta UDP nove mil e trinta e quatro."),
    (4, "O Faro identificou os cinco IPs de ataque, gerou as regras de bloqueio e aplicou direto no OPNsense pela API REST. "
        "A origem das regras é um script determinístico — o propor regra ponto p i — que age sobre os candidatos "
        "do correlacionador, sem LLM escrevendo no firewall."),
    (5, "Validação: trezentos e trinta e seis mil e quarenta e nove fluxos benignos rotulados — "
        "tráfego de saída da rede interna no firewall. Quantos foram bloqueados indevidamente? Zero. "
        "Zero por cento de falso positivo. E os cinco IPs do Realtek? Todos cobertos: cem por cento."),
    (6, "Com o Faro, você não precisa torcer para estar seguro. Você tem os números: "
        "quarenta e oito mil novecentos e quinze analisados, oitenta e sete por cento de ruído eliminado, "
        "cinco ameaças bloqueadas, zero falso alarme."),
    (7, "Faro. Proteção inteligente para quem tem o que proteger. "
        "liaa traço aparecido ponto github ponto io."),
]

async def gerar_audios():
    import edge_tts
    files = []
    for sid, texto in ROTEIRO:
        p = AUDIO / f"c{sid}.mp3"
        if not p.exists():
            print(f"  TTS cena {sid}...")
            comm = edge_tts.Communicate(texto, "pt-BR-AntonioNeural",
                                        rate="-8%", pitch="-3Hz", volume="+15%")
            await comm.save(str(p))
        r = subprocess.run(["ffprobe","-v","quiet","-show_entries","format=duration",
                            "-of","csv=p=0",str(p)], capture_output=True, text=True)
        dur = float(r.stdout.strip()) if r.stdout.strip() else 8.0
        files.append((p, dur))
        print(f"    cena {sid}: {dur:.1f}s")
    return files

# ════════════════════════════════════════════════════════════════
# CENAS
# ════════════════════════════════════════════════════════════════

def cena_0(t):
    img = Image.new("RGB",(W,H), ESC)
    d = ImageDraw.Draw(img)
    for y in range(H):
        v = int(8 + 6*math.sin(math.pi*y/H))
        d.line([(0,y),(W,y)], fill=(v,v,v+4))

    noticias = [
        ("ATAQUE",  "Dados de 2 milhões de clientes vazados",  VERM, 0.05, 180, 160),
        ("URGENTE", "Ataque paralisa operação por 3 dias",      AMAR, 0.28, 520, 390),
        ("ALERTA",  "Prejuízo de R$ 4 milhões após invasão",   VERM, 0.52, 200, 600),
    ]
    for tag_txt, corpo, cor, delay, x, y in noticias:
        if t <= delay: continue
        et = ease((t-delay)/0.35)
        d.rectangle([(x,y),(x+820,y+120)], fill=(12,18,30))
        d.rectangle([(x,y),(x+820,y+6)], fill=cor)
        a_tag = lerp_col((0,0,0), cor, et)
        sombra_texto(d, x+16, y+30, f"▶ {tag_txt}", F(22,bold=True), a_tag, anchor="lm", sr=2)
        words = corpo.split()
        l1 = " ".join(words[:7]); l2 = " ".join(words[7:])
        a_body = lerp_col(BG, CZ, ease(max(0,(et-0.3)/0.7)))
        sombra_texto(d, x+16, y+60, l1, F(26,bold=True), a_body, anchor="lm", sr=1)
        if l2 and et>0.5:
            a2 = lerp_col(BG, CZ, ease((et-0.5)/0.5))
            sombra_texto(d, x+16, y+92, l2, F(24), a2, anchor="lm", sr=1)

    if t > 0.76:
        a_q = lerp_col(BG, BRAN, ease((t-0.76)/0.24))
        sombra_texto(d, W//2, H-130, "Será que a minha empresa está segura?",
                     F(46,bold=True), a_q, sr=3)
    if t < 0.1:
        img = fade_img(img, 1 - t/0.1)
    img = logo(img, t)
    d = ImageDraw.Draw(img)
    prog(d, t/8)
    return img


def cena_1(t):
    """48.915 e a decomposição com números na tela."""
    img = Image.new("RGB",(W,H), BG)
    d = ImageDraw.Draw(img)
    grad(d, BG, BG2)
    img = logo(img)
    d = ImageDraw.Draw(img)
    prog(d, 1/8 + t/8)

    cx = W//2
    cy = 300
    if t > 0.08:
        et = ease((t-0.08)/0.5)
        s = int(170*et)
        if s > 20:
            try: fn = ImageFont.truetype(f"{FDIR}/LiberationSans-Bold.ttf", s)
            except: fn = F(s, True)
            sombra_texto(d, cx, cy, "48.915", fn, lerp_col(BG, AZULC, et), sr=4)

    # Decomposição aparece em sequência
    decomp = [
        ("42.639", "PF já tratou — SEM_REGISTRO",  "87,3%", VERM, 0.30),
        ("165",    "bloqueio explícito PF",        "0,3%",  VERM, 0.42),
        ("6.012",  "PASSOU pelo firewall",          "12,3%", AMAR, 0.54),
        ("99",     "AMBOS (passou + bloqueou)",     "0,2%",  CZ,   0.66),
    ]
    y_d = cy + 120
    for val, lbl, pct, cor, delay in decomp:
        if t > delay:
            et = ease((t-delay)/0.4)
            x0 = SAFE + 60
            bw = int(1100*et)
            d.rectangle([(x0,y_d),(x0+bw,y_d+58)], fill=lerp_col(BG2,CARD,et), outline=lerp_col(BG,cor,et), width=1)
            sombra_texto(d, x0+20, y_d+29, f"{val}  ·  {lbl}", F(30,bold=True),
                         lerp_col(BG, BRAN, et), anchor="lm", sr=2)
            sombra_texto(d, x0+1150+80, y_d+29, pct, F(30,bold=True),
                         lerp_col(BG, cor, et), anchor="mm", sr=2)
            y_d += 78
    return img


def cena_2(t):
    """Community ID + trilha interna com números."""
    img = Image.new("RGB",(W,H), BG)
    d = ImageDraw.Draw(img)
    grad(d, BG, BG2)
    img = logo(img)
    d = ImageDraw.Draw(img)
    prog(d, 2/8 + t/8)

    sombra_texto(d, W//2, 150, "Correlação exata: Community ID", F(52,bold=True),
                 lerp_col(BG, BRAN, ease(t/0.3)), sr=3)

    cy_mid = H//2 - 40
    if t > 0.15:
        et = ease((t-0.15)/0.4)
        x_eve = int((-500)*(1-et) + 140)
        d.rectangle([(x_eve,cy_mid-150),(x_eve+680,cy_mid+150)], fill=CARD,
                    outline=lerp_col(CARD, AMAR, et), width=2)
        sombra_texto(d, x_eve+340, cy_mid-110, "eve.json (Suricata)", F(26,bold=True),
                     lerp_col(BG, AMAR, et), sr=2)
        for i,l in enumerate(['"src_ip": "185.220.101.42"','"community_id": "1:abc=="','"alert": "ET EXPLOIT Realtek"']):
            sombra_texto(d, x_eve+20, cy_mid-60+i*44, l, F(20), lerp_col(BG2, CZ, et), anchor="lm", sr=1)
    if t > 0.30:
        et2 = ease((t-0.30)/0.4)
        x_pf = int((W+100)*(1-et2) + W-820)
        d.rectangle([(x_pf,cy_mid-150),(x_pf+680,cy_mid+150)], fill=CARD,
                    outline=lerp_col(CARD, VERDE, et2), width=2)
        sombra_texto(d, x_pf+340, cy_mid-110, "filterlog (OPNsense)", F(26,bold=True),
                     lerp_col(BG, VERDE, et2), sr=2)
        for i,l in enumerate(['src=185.220.101.42','community_id=1:abc==','action=block, proto=udp']):
            sombra_texto(d, x_pf+20, cy_mid-60+i*44, l, F(20), lerp_col(BG2, CZ, et2), anchor="lm", sr=1)
    if t > 0.5:
        et3 = ease((t-0.5)/0.3)
        sombra_texto(d, W//2, cy_mid+5, "🔗  MATCH", F(30,bold=True),
                     lerp_col(BG, AZULC, et3), sr=3)

    # Trilha interna com números reais
    if t > 0.65:
        et4 = ease((t-0.65)/0.35)
        y_t = cy_mid + 220
        d.rectangle([(SAFE,y_t),(W-SAFE,y_t+150)], fill=lerp_col(BG2,CARD,et4),
                    outline=lerp_col(BG, CZ, et4), width=1)
        sombra_texto(d, W//2, y_t+40, "Trilha interna — 6.495 alertas do host 192.168.15.200",
                     F(30,bold=True), lerp_col(BG, BRAN, et4), sr=2)
        sombra_texto(d, W//2, y_t+100, "5.994 com desfecho PASSOU · 501 SEM_REGISTRO · STUN, DNS .biz, Discord",
                     F(24), lerp_col(BG2, CZ, et4), sr=1)
    return img


def cena_3(t):
    """8 alertas CVE — cena climática."""
    img = Image.new("RGB",(W,H), BG)
    d = ImageDraw.Draw(img)
    grad(d, (5,8,18),(10,20,35))
    img = logo(img)
    d = ImageDraw.Draw(img)
    prog(d, 3/8 + t/8, VERM)

    pulse = math.sin(t*math.pi*4)*0.5+0.5
    if t > 0.1:
        et = ease((t-0.1)/0.5)
        for r in [340,240,150]:
            d.ellipse([(W//2-r,H//2-190-r),(W//2+r,H//2-190+r)],
                      outline=lerp_col(BG, VERM, et*(0.06+pulse*0.05)), width=1)
    if t > 0.1:
        et2 = ease((t-0.1)/0.5)
        s = int(220*et2)
        if s > 30:
            try: fn = ImageFont.truetype(f"{FDIR}/LiberationSans-Bold.ttf", s)
            except: fn = F(s, True)
            col = lerp_col(BG, VERM, et2)
            sombra_texto(d, W//2, H//2-190, "8", fn, col, sr=5)
    if t > 0.35:
        et3 = ease((t-0.35)/0.4)
        sombra_texto(d, W//2, H//2-70, "alertas de exploit real", F(40),
                     lerp_col(BG, CZ, et3), sr=2)
        sombra_texto(d, W//2, H//2-15, "CVE-2021-35394 · Realtek SDK · UDP porta 9034", F(30,bold=True),
                     lerp_col(BG, AMAR, et3), sr=2)
    # 5 IPs
    if t > 0.55:
        et4 = ease((t-0.55)/0.45)
        ips = ["118.31.169.106","121.171.129.37","165.245.187.19","74.81.97.18","94.154.43.117"]
        y0 = H//2 + 60
        for i, ip in enumerate(ips):
            dtt = t - 0.55 - i*0.05
            if dtt < 0: continue
            et_i = ease(dtt/0.3)
            xoff = int((1-et_i)*60)
            d.rectangle([(SAFE+80+xoff, y0+i*52),(W-SAFE-80+xoff, y0+i*52+40)],
                        fill=lerp_col(BG2,CARD,et_i), outline=lerp_col(BG, VERM, et_i*0.6), width=1)
            sombra_texto(d, W//2, y0+i*52+20, ip + "  →  BLOCK via API REST", F(24,bold=True),
                         lerp_col(BG, BRAN, et_i), sr=2)
    return img


def cena_4(t):
    """Origem das regras: propor_regra.py — com terminal."""
    img = Image.new("RGB",(W,H), BG)
    d = ImageDraw.Draw(img)
    grad(d, BG, BG2)
    img = logo(img)
    d = ImageDraw.Draw(img)
    prog(d, 4/8 + t/8, VERDE)

    sombra_texto(d, W//2, 130, "A origem das regras: script determinístico", F(44,bold=True),
                 lerp_col(BG, BRAN, ease(t/0.25)), sr=3)

    if t > 0.15:
        et = ease((t-0.15)/0.4)
        y0 = 200
        d.rectangle([(SAFE,y0),(W-SAFE,y0+560)], fill=(5,12,22),
                    outline=lerp_col((5,12,22), VERDE, et), width=2)
        d.rectangle([(SAFE,y0),(W-SAFE,y0+44)], fill=(10,22,38))
        sombra_texto(d, SAFE+20, y0+22, "● Terminal — propor_regra.py (heurística determinística)", F(20),
                     lerp_col(BG, VERDE, et), anchor="lm", sr=1)

        linhas = [
            ("$ python3 propor_regra.py --sid 2044008 --modo aplicar", CZ,   0.25),
            ("[Faro] Correlação: 8 alertas → 5 candidatos (desfecho BLOQUEADO)", AZULC, 0.38),
            ("[Faro] Gerando regra: block udp 118.31.169.106 porta 9034 (WAN)", AZULC, 0.48),
            ("[Faro] POST /api/firewall/filter/addRule → HTTP 200 saved ✅", VERDE, 0.58),
            ("[Faro] POST /api/firewall/filter/apply → HTTP 200 OK ✅", VERDE, 0.68),
            ("[Faro] 5 regras ativas — LLM fora deste caminho (H5 sem resíduo)", CZ, 0.80),
        ]
        for txt, cor, delay in linhas:
            if t > delay:
                et_l = ease((t-delay)/0.3)
                sombra_texto(d, SAFE+30, y0+80+linhas.index((txt,cor,delay))*44, txt, F(22),
                             lerp_col((5,12,22), cor, et_l), anchor="lm", sr=1)

    if t > 0.85:
        et_f = ease((t-0.85)/0.15)
        d.rectangle([(SAFE,H-140),(W-SAFE,H-60)], fill=lerp_col(BG,(5,12,22),et_f),
                    outline=lerp_col(BG, VERDE, et_f), width=1)
        sombra_texto(d, W//2, H-100, "Sem LLM escrevendo no firewall — simulador antes de aplicar (OWASP LLM01)",
                     F(24,bold=True), lerp_col(BG, BRAN, et_f), sr=2)
    return img


def cena_5(t):
    """Validação: 336.049 rotulados, 0% FP, 100% cobertura."""
    img = Image.new("RGB",(W,H), BG)
    d = ImageDraw.Draw(img)
    grad(d, BG, (8,18,36))
    img = logo(img)
    d = ImageDraw.Draw(img)
    prog(d, 5/8 + t/8, VERDE)

    sombra_texto(d, W//2, 140, "Validação com tráfego benigno rotulado", F(46,bold=True),
                 lerp_col(BG, BRAN, ease(t/0.25)), sr=3)

    metricas = [
        (SAFE+260,    "336.049", ["fluxos rotulados","benignos"],            AZULC, 0.12),
        (W//2,        "0",       ["bloqueados","indevidamente (0% FP)"],     VERDE, 0.35),
        (W-SAFE-260,  "100%",    ["cobertura dos 5 IPs","do CVE-2021-35394"],VERM,  0.58),
    ]
    yc = H//2 - 20
    for cx_m, val, label, cor, delay in metricas:
        if t <= delay: continue
        et2 = ease((t-delay)/0.5)
        yoff = int((1-et2)*50)
        for r in [150, 110]:
            d.ellipse([(cx_m-r,yc-r+yoff),(cx_m+r,yc+r+yoff)],
                      fill=lerp_col(BG,cor,et2*0.08), outline=lerp_col(BG,cor,et2*0.5), width=2)
        s_n = int(110*et2)
        if s_n > 20:
            try: fn = ImageFont.truetype(f"{FDIR}/LiberationSans-Bold.ttf", s_n)
            except: fn = F(s_n, True)
            d.rectangle([(cx_m-170,yc-s_n//2-16+yoff),(cx_m+170,yc+s_n//2+16+yoff)],
                        fill=(0,0,0))
            sombra_texto(d, cx_m, yc+yoff, val, fn, lerp_col(BG,cor,et2), sr=4)
        ly = yc + 165
        if et2 > 0.4:
            et3 = ease((et2-0.4)/0.6)
            for i,l in enumerate(label):
                sombra_texto(d, cx_m, ly+i*34+yoff, l, F(24,bold=True),
                             lerp_col(BG2, BRAN, et3), sr=2)

    if t > 0.78:
        et_b = ease((t-0.78)/0.22)
        d.rectangle([(0,H-110),(W,H-10)], fill=(5,12,22))
        d.rectangle([(0,H-110),(W,H-106)], fill=lerp_col((5,12,22), VERDE, et_b))
        sombra_texto(d, W//2, H-60, "Rótulo: tráfego com desfecho pass e origem RFC1918 no filterlog (7 dias) · exports/validacao_trafego_benigno.json",
                     F(22,bold=True), lerp_col(BG, BRAN, et_b), sr=2)
    return img


def cena_6(t):
    """Síntese dos números."""
    img = Image.new("RGB",(W,H), BG)
    d = ImageDraw.Draw(img)
    grad(d, (5,10,22),(10,20,42))
    img = logo(img)
    d = ImageDraw.Draw(img)
    prog(d, 6/8 + t/8, AZULC)

    pulse = math.sin(t*math.pi*1.5)*0.5+0.5
    if t > 0.2:
        et = ease((t-0.2)/0.6)
        for r in [280,200,130]:
            d.ellipse([(W//2-r,H//2-20-r),(W//2+r,H//2-20+r)],
                      outline=lerp_col(BG, VERDE, et*(0.07+pulse*0.06)), width=1)
    if t > 0.15:
        et2 = ease((t-0.15)/0.5)
        s = int(150*et2)
        if s > 40:
            img = paste_emoji(img, "🛡️", W//2, H//2-60, s)
            d = ImageDraw.Draw(img)
    if t > 0.5:
        et3 = ease((t-0.5)/0.5)
        sombra_texto(d, W//2, H//2+140, "Você não precisa torcer. Você tem os números:",
                     F(38,bold=True), lerp_col(BG, BRAN, et3), sr=3)
    nums = [("48.915","analisados",0.68),("87,3%","ruído eliminado",0.74),
            ("5","ameaças bloqueadas",0.80),("0%","falso alarme",0.86)]
    if t > 0.66:
        for i,(v,l,dl) in enumerate(nums):
            if t <= dl: continue
            et_n = ease((t-dl)/0.3)
            x = SAFE+200 + i*((W-2*SAFE-400)/3)
            sombra_texto(d, x, H//2+250, v, F(52,bold=True), lerp_col(BG, AZULC, et_n), sr=3)
            sombra_texto(d, x, H//2+305, l, F(22), lerp_col(BG2, CZ, et_n), sr=1)
    return img


def cena_7(t):
    img = Image.new("RGB",(W,H), ESC)
    d = ImageDraw.Draw(img)
    for y in range(H):
        v = int(8 + (y/H)*18)
        d.line([(0,y),(W,y)], fill=(v,v,v+6))
    cx, cy = W//2, H//2
    pulse = math.sin(t*math.pi*1.5)*0.5+0.5
    if t > 0.1:
        et = ease((t-0.1)/0.6)
        for r in [300,210,130]:
            d.ellipse([(cx-r,cy-80-r),(cx+r,cy-80+r)],
                      outline=lerp_col(ESC, AZULC, et*(0.08+pulse*0.07)), width=1)
    if t > 0.1:
        et2 = ease((t-0.1)/0.5)
        s = int(170*et2)
        bob = int(math.sin(t*math.pi*2)*8)
        if s > 40:
            img = paste_emoji(img, "🐕", cx, cy-80+bob, s)
            d = ImageDraw.Draw(img)
    if t > 0.38:
        et3 = ease((t-0.38)/0.4)
        try: fn = ImageFont.truetype(f"{FDIR}/LiberationSans-Bold.ttf", int(110*et3))
        except: fn = F(int(110*et3), True)
        sombra_texto(d, cx, cy+80, "FARO", fn, lerp_col(ESC, BRAN, et3), sr=4)
    if t > 0.58:
        sombra_texto(d, cx, cy+195, "Proteção inteligente para quem tem o que proteger.",
                     F(34), lerp_col(ESC, AZULC, ease((t-0.58)/0.4)), sr=2)
    if t > 0.72:
        sombra_texto(d, cx, cy+256, "liaa-aparecido.github.io",
                     F(30,bold=True), lerp_col(ESC, CZ, ease((t-0.72)/0.28)), sr=2)
    if t > 0.88:
        img = fade_img(img, (t-0.88)/0.12)
        d = ImageDraw.Draw(img)
    prog(d, min(1.0, 7/8 + t/8), AZULC)
    return img

CENAS = [cena_0, cena_1, cena_2, cena_3, cena_4, cena_5, cena_6, cena_7]

# ── VTT ──────────────────────────────────────────────────────────
def gerar_vtt(audio_data):
    lines = ["WEBVTT",""]
    t = 0.0
    for idx, (sid, texto) in enumerate(ROTEIRO):
        dur = audio_data[idx][1] if idx < len(audio_data) else 8.0
        palavras = texto.split()
        blocos, bloco = [], []
        for w in palavras:
            bloco.append(w)
            if len(bloco) >= 10:
                blocos.append(" ".join(bloco)); bloco=[]
        if bloco: blocos.append(" ".join(bloco))
        dpb = dur / max(len(blocos),1)
        for bt in blocos:
            t0,t1 = t, t+dpb
            h0,m0,s0 = int(t0//3600),int((t0%3600)//60),t0%60
            h1,m1,s1 = int(t1//3600),int((t1%3600)//60),t1%60
            lines += [f"{h0:02d}:{m0:02d}:{s0:06.3f} --> {h1:02d}:{m1:02d}:{s1:06.3f}", bt, ""]
            t = t1
    (OUT/"faro.vtt").write_text("\n".join(lines), encoding="utf-8")
    print("✅  faro.vtt")

# ── MAIN ─────────────────────────────────────────────────────────
def main():
    for f in FRAMES.glob("*.png"): f.unlink()

    print("Gerando narração com números (Antonio Neural)...")
    audio_data = asyncio.run(gerar_audios())
    print(f"  Total: {sum(d for _,d in audio_data):.1f}s")

    print("\nRenderizando frames 1080p...")
    total = 0
    for idx, (p, dur) in enumerate(audio_data):
        dur_cena = dur + 0.6
        n = int(dur_cena * FPS)
        for i in range(n):
            CENAS[idx](i/n).save(FRAMES / f"f{total:06d}.png")
            total += 1
        print(f"  Cena {idx}: {n} frames ({dur_cena:.1f}s)")
    print(f"  Total: {total} frames ({total/FPS:.1f}s)")

    gerar_vtt(audio_data)

    tmp = "/tmp/faro_tmp.mp4"
    subprocess.run(["ffmpeg","-y","-framerate",str(FPS),
        "-pattern_type","glob","-i",str(FRAMES/"f*.png"),
        "-c:v","libx264","-preset","medium","-crf","18",
        "-pix_fmt","yuv420p","-movflags","+faststart",tmp],
        check=True, capture_output=True)

    concat = "/tmp/faro_concat.txt"
    with open(concat,"w") as f:
        for p,_ in audio_data:
            f.write(f"file '{p}'\n")
    narr = "/tmp/faro_narr.mp3"
    subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",concat,"-c","copy",narr],
                   check=True, capture_output=True)

    final = str(OUT/"faro_video_novo.mp4")
    subprocess.run(["ffmpeg","-y","-i",tmp,"-i",narr,
        "-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","128k",
        "-shortest",final], check=True, capture_output=True)

    print(f"\n✅  {final}  ({os.path.getsize(final)//1024//1024} MB · {total/FPS:.0f}s · 1080p)")

if __name__ == "__main__":
    main()
