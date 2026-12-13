#!/usr/bin/env python3
"""
gerar_video_comercial.py — Faro: o cão de guarda do seu firewall
Estilo: comercial cinematográfico com animações suaves, narração neural
Microsoft Antonio (pt-BR), ritmo de 1 ideia por cena.

Conceito: O Faro (cão de guarda) fala em 1ª pessoa e conta sua história.
Cada cena: fundo animado + número grande + texto curto + mascote persistente.
"""
import os, math, asyncio
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import subprocess

# ── Diretórios ────────────────────────────────────────────────────
FRAMES = Path("/tmp/faro_comercial_frames")
AUDIO  = Path("/tmp/faro_comercial_audio")
OUT    = Path("/home/aparecido/MESTRADO")
FRAMES.mkdir(exist_ok=True)
AUDIO.mkdir(exist_ok=True)

W, H = 1920, 1080
FPS  = 25

# ── Fontes ────────────────────────────────────────────────────────
FDIR = "/usr/share/fonts/truetype/liberation"
def F(size, bold=False):
    v = "Bold" if bold else "Regular"
    try: return ImageFont.truetype(f"{FDIR}/LiberationSans-{v}.ttf", size)
    except: return ImageFont.load_default()

# ── Paleta ────────────────────────────────────────────────────────
BG    = (5,   12,  22)
AZUL  = (79,  145, 255)
VERDE = (34,  214, 122)
AMAR  = (245, 197,  24)
VERM  = (240,  77,  77)
CZ    = (139, 163, 192)
BRAN  = (232, 240, 254)
ROSA  = (232, 121, 249)

# ── Roteiro: (id, dur_s, narração)
# Voz: Antonio Neural, ritmo comercial
# ─────────────────────────────────────────────────────────────────
ROTEIRO = [
    # Abertura — gancho emocional
    (0, 6.0,
     "Quarenta e oito mil, novecentos e quinze alertas. Numa única semana. "
     "Qual deles é o risco real?"),

    # Apresentação do personagem
    (1, 7.0,
     "Eu sou o Faro. O cão de guarda do seu firewall. "
     "Meu trabalho é farejar o que realmente importa — e deixar o resto de lado."),

    # O problema
    (2, 8.0,
     "O Suricata late pra tudo que passa. Mas oitenta e sete por cento "
     "desses alertas? O firewall já tratou. São barulho. Não são ameaça."),

    # A solução — Community ID
    (3, 8.0,
     "O meu segredo é o Community ID. Uma chave que une o alerta do Suricata "
     "com o log do firewall. Sei exatamente o que passou e o que foi bloqueado."),

    # As 3 trilhas
    (4, 9.0,
     "O que sobra, eu separo em três trilhas. "
     "A interna: falso positivo, o host da própria rede. "
     "A de reputação: divergência entre listas. "
     "E a que importa: comportamento real de exploit."),

    # O exploit — cena climática
    (5, 9.0,
     "Oito alertas. CVE-2021-35394. Realtek SDK. "
     "Um exploit ativo tentando entrar pela porta UDP nove mil e trinta e quatro. "
     "Eu identifiquei. Chamei a API do OPNsense. Cinco IPs bloqueados."),

    # Zero falso positivo
    (6, 7.0,
     "Trezentos e trinta e seis mil fluxos benignos testados. "
     "Zero falso positivo. Zero. "
     "O CrowdSec confirmou de forma independente."),

    # Encerramento — call to action
    (7, 7.0,
     "O Faro não substitui o analista. Ele elimina o trabalho mecânico. "
     "Para que você possa fazer o que só você consegue: decidir. "
     "liaa traço aparecido ponto github ponto io."),
]

# ═════════════════════════════════════════════════════════════════
# GERAÇÃO DE ÁUDIO (edge-tts Microsoft Antonio Neural)
# ═════════════════════════════════════════════════════════════════
async def gerar_audios():
    import edge_tts
    files = []
    for scene_id, dur_s, texto in ROTEIRO:
        p = AUDIO / f"c{scene_id}.mp3"
        if not p.exists():
            print(f"  TTS cena {scene_id}...")
            # Antonio: voz masculina natural, rate lento para comercial
            comm = edge_tts.Communicate(
                texto,
                "pt-BR-AntonioNeural",
                rate="-8%",    # um pouco mais lento — tom comercial
                pitch="-2Hz",  # levemente mais grave
                volume="+10%"
            )
            await comm.save(str(p))
        # Medir duração real do áudio
        result = subprocess.run(
            ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
             "-of", "csv=p=0", str(p)],
            capture_output=True, text=True
        )
        dur_real = float(result.stdout.strip()) if result.stdout.strip() else dur_s
        files.append((p, dur_real))
    return files

# ═════════════════════════════════════════════════════════════════
# HELPERS DE ANIMAÇÃO
# ═════════════════════════════════════════════════════════════════
def ease_out(t): return 1 - (1-t)**3
def ease_in_out(t): return t*t*(3-2*t)

def bg_gradient(d, col1=BG, col2=(10,25,45)):
    """Gradiente vertical suave."""
    for y in range(H):
        t = y/H
        r = int(col1[0]*(1-t) + col2[0]*t)
        g = int(col1[1]*(1-t) + col2[1]*t)
        b = int(col1[2]*(1-t) + col2[2]*t)
        d.line([(0,y),(W,y)], fill=(r,g,b))

def glow_circle(d, cx, cy, r, col, alpha=40):
    """Círculo com glow."""
    for ri in range(r, 0, -8):
        a = int(alpha * (1 - ri/r))
        d.ellipse([(cx-ri,cy-ri),(cx+ri,cy+ri)],
                  outline=(*col, a), width=1)

def mascote(d, x, y, size=90, col=AZUL, t_anim=1.0):
    """Cão de guarda — mascote consistente em todas as cenas."""
    # Bob suave
    bob = int(math.sin(t_anim * math.pi * 2) * 6)
    y += bob
    # Corpo oval
    d.ellipse([(x-size,y-int(size*0.7)),(x+size,y+int(size*0.7))],
              fill=(*col,20), outline=col, width=2)
    # Texto do ícone
    d.text((x, y), "🐕", font=F(int(size*1.1)), fill=BRAN, anchor="mm")

def numero_grande(d, cx, cy, texto, subtexto, col, t=1.0):
    """Número animado que cresce de baixo."""
    offset = int((1-ease_out(t)) * 60)
    d.text((cx, cy+offset), texto, font=F(140,bold=True), fill=col, anchor="mm")
    d.text((cx, cy+95+offset), subtexto, font=F(32), fill=CZ, anchor="mm")

def linha_divisoria(d, y=76):
    d.rectangle([(0,y),(W,y+3)], fill=AZUL)

def tag_canto(d, texto, col=AZUL):
    """Tag no canto superior esquerdo."""
    d.rectangle([(30,20),(30+len(texto)*14+20,60)],
                fill=(*col,15), outline=col, width=1)
    d.text((40,40), texto, font=F(22,bold=True), fill=col, anchor="lm")

def subtitulo_canto(d, texto):
    """Texto de subtítulo no canto direito."""
    d.text((W-40, 40), texto, font=F(20), fill=CZ, anchor="rm")

def barra_progresso(d, pct, col=AZUL):
    """Barra de progresso no fundo."""
    d.rectangle([(0,H-6),(W,H)], fill=(20,30,45))
    d.rectangle([(0,H-6),(int(W*pct),H)], fill=col)

def texto_entrada(d, texto, cx, cy, t, col=BRAN, size=38, direcao="baixo"):
    """Texto que entra com movimento."""
    et = ease_out(min(t,1))
    offset_map = {"baixo": int((1-et)*50), "cima": -int((1-et)*50),
                  "esq": int((1-et)*80), "dir": -int((1-et)*80)}
    off = offset_map.get(direcao, 0)
    alpha = int(255 * min(et*1.5, 1))
    if off == 0 and alpha >= 255:
        d.text((cx, cy), texto, font=F(size), fill=col, anchor="mm")
    else:
        # Simular com cor mais clara para fade
        fade_col = tuple(int(c * et) for c in col)
        dy = cy + (off if direcao in ["baixo","cima"] else 0)
        dx = cx + (off if direcao in ["esq","dir"] else 0)
        d.text((dx, dy), texto, font=F(size), fill=fade_col, anchor="mm")

def linha_codigo(d, linhas, x, y, t):
    """Bloco de código animado — linhas aparecem em sequência."""
    n_vis = max(1, int(t * len(linhas)))
    d.rectangle([(x-20,y-15),(x+1200,y+len(linhas)*32+15)],
                fill=(5,15,28), outline=(30,50,80), width=1)
    for i,l in enumerate(linhas[:n_vis]):
        col = VERDE if l.startswith("#") or "✅" in l else (AZUL if "POST" in l or "regra" in l else CZ)
        d.text((x, y+i*30), l, font=F(21), fill=col)

# ═════════════════════════════════════════════════════════════════
# GERAÇÃO DO VTT
# ═════════════════════════════════════════════════════════════════
def gerar_vtt(audio_data):
    lines = ["WEBVTT", ""]
    t = 0.0
    for idx, (scene_id, _, texto) in enumerate(ROTEIRO):
        dur = audio_data[idx][1] if idx < len(audio_data) else 7.0
        # Dividir em blocos de ~15 palavras
        palavras = texto.split()
        blocos, bloco = [], []
        for p in palavras:
            bloco.append(p)
            if len(bloco) >= 12:
                blocos.append(" ".join(bloco)); bloco = []
        if bloco: blocos.append(" ".join(bloco))
        dpb = dur / max(len(blocos),1)
        for bt in blocos:
            t0, t1 = t, t+dpb
            h0,m0,s0 = int(t0//3600),int((t0%3600)//60),t0%60
            h1,m1,s1 = int(t1//3600),int((t1%3600)//60),t1%60
            lines += [f"{h0:02d}:{m0:02d}:{s0:06.3f} --> {h1:02d}:{m1:02d}:{s1:06.3f}", bt, ""]
            t = t1
        t = sum(d for _,d in audio_duracoes[:idx+1]) if idx < len(audio_duracoes) else t
    (OUT/"faro.vtt").write_text("\n".join(lines), encoding="utf-8")
    print(f"✅  Legendas: {OUT}/faro.vtt")

# ═════════════════════════════════════════════════════════════════
# CENAS — cada uma recebe t (0→1) para animação
# ═════════════════════════════════════════════════════════════════

def cena_0(t):
    """ABERTURA — 48.915 alertas. Qual é o risco real?"""
    img, d = Image.new("RGB",(W,H),BG), None
    d = ImageDraw.Draw(img)
    bg_gradient(d, BG, (8,20,38))
    # Ondas de radar saindo do centro
    cx, cy = W//2, H//2
    for i in range(5):
        r = int((t*1.2 + i*0.18) % 1.0 * 500) + 50
        alpha = max(0, int(60 * (1 - r/550)))
        glow_circle(d, cx, cy, r, AZUL, alpha)
    # Número central
    et = ease_out(min(t*2,1))
    s_num = int(180 * et)
    if s_num > 20:
        try: fn = ImageFont.truetype(f"{FDIR}/LiberationSans-Bold.ttf", s_num)
        except: fn = F(s_num, True)
        d.text((cx, cy-60), "48.915", font=fn, fill=BRAN, anchor="mm")
    # Subtexto aparece depois
    if t > 0.4:
        t2 = ease_out((t-0.4)/0.6)
        alpha_col = tuple(int(c*t2) for c in CZ)
        d.text((cx, cy+70), "alertas em uma semana", font=F(42), fill=alpha_col, anchor="mm")
    # Pergunta
    if t > 0.65:
        t3 = ease_out((t-0.65)/0.35)
        alpha_col2 = tuple(int(c*t3) for c in AMAR)
        d.text((cx, cy+140), "Qual deles é o risco real?", font=F(38,bold=True), fill=alpha_col2, anchor="mm")
    # Fade in geral
    if t < 0.15:
        overlay = Image.new("RGB",(W,H),(0,0,0))
        img = Image.blend(img, overlay, 1-t/0.15)
        d = ImageDraw.Draw(img)
    barra_progresso(d, t/8, AZUL)
    return img

def cena_1(t):
    """APRESENTAÇÃO — Eu sou o Faro."""
    img = Image.new("RGB",(W,H),BG)
    d   = ImageDraw.Draw(img)
    bg_gradient(d, BG, (6,18,34))
    tag_canto(d, "🛡 FARO", AZUL)
    subtitulo_canto(d, "LIAA 2026 · UNIPAMPA")
    linha_divisoria(d)
    # Mascote grande, centralizado, com bob
    bob = int(math.sin(t * 2 * math.pi * 1.5) * 10)
    cx, cy = W//2, H//2 - 60
    # Glow atrás do mascote
    glow_circle(d, cx, cy+bob, 200, VERDE, 25)
    glow_circle(d, cx, cy+bob, 120, VERDE, 40)
    d.text((cx, cy+bob), "🐕", font=F(220), fill=BRAN, anchor="mm")
    # Nome e tagline
    if t > 0.2:
        et = ease_out((t-0.2)/0.4)
        a = tuple(int(c*et) for c in BRAN)
        d.text((cx, cy+180+bob), "FARO", font=F(90,bold=True), fill=a, anchor="mm")
    if t > 0.5:
        et2 = ease_out((t-0.5)/0.5)
        a2 = tuple(int(c*et2) for c in CZ)
        d.text((cx, cy+265+bob), "O cão de guarda do seu firewall", font=F(38), fill=a2, anchor="mm")
    barra_progresso(d, 1/8 + t/8, AZUL)
    return img

def cena_2(t):
    """O PROBLEMA — 87,3% é barulho."""
    img = Image.new("RGB",(W,H),BG)
    d   = ImageDraw.Draw(img)
    bg_gradient(d, BG, (8,20,38))
    tag_canto(d, "O PROBLEMA", VERM)
    subtitulo_canto(d, "Por que 87% não importa")
    linha_divisoria(d)
    # Mascote pequeno no canto
    mascote(d, 160, H//2+200, size=55, col=AZUL, t_anim=t*2)
    # Número 87,3% central — enorme
    cx, cy = W//2, H//2 - 30
    if t > 0.1:
        et = ease_out((t-0.1)/0.5)
        s = int(220*et)
        if s > 20:
            try: fn = ImageFont.truetype(f"{FDIR}/LiberationSans-Bold.ttf", s)
            except: fn = F(s,True)
            d.text((cx, cy), "87,3%", font=fn, fill=VERM, anchor="mm")
    if t > 0.5:
        et2 = ease_out((t-0.5)/0.5)
        a = tuple(int(c*et2) for c in CZ)
        d.text((cx, cy+120), "dos alertas já foi tratado pelo firewall", font=F(38), fill=a, anchor="mm")
        d.text((cx, cy+170), "antes do Faro sequer olhar", font=F(32), fill=a, anchor="mm")
    # Barra visual mostrando proporção
    if t > 0.6:
        et3 = ease_out((t-0.6)/0.4)
        bar_x, bar_y, bar_w, bar_h = 200, cy+230, int(1520*et3), 48
        d.rectangle([(200,cy+230),(1720,cy+278)], fill=(20,30,45))
        # 87,3% vermelho = tratado
        d.rectangle([(200,cy+230),(200+int(bar_w*0.873),cy+278)], fill=(*VERM,80))
        # 12,7% amarelo = passou
        d.rectangle([(200+int(bar_w*0.873),cy+230),(200+bar_w,cy+278)], fill=(*AMAR,80))
        if t > 0.75:
            d.text((200+int(1520*0.873/2), cy+254), "87,3%  já tratado", font=F(22,bold=True), fill=VERM, anchor="mm")
            d.text((200+int(1520*0.873)+int(1520*0.127/2), cy+254), "12,7%  passa", font=F(22,bold=True), fill=AMAR, anchor="mm")
    barra_progresso(d, 2/8 + t/8, VERM)
    return img

def cena_3(t):
    """COMMUNITY ID — a chave que une."""
    img = Image.new("RGB",(W,H),BG)
    d   = ImageDraw.Draw(img)
    bg_gradient(d, BG, (6,16,32))
    tag_canto(d, "COMO FUNCIONA", AZUL)
    subtitulo_canto(d, "Community ID: a chave exata")
    linha_divisoria(d)
    mascote(d, 160, H//2+180, size=55, col=AZUL, t_anim=t*2)
    # Dois blocos de log lado a lado conectados
    cy_mid = H//2 - 50
    # eve.json à esquerda
    if t > 0.1:
        et = ease_out((t-0.1)/0.4)
        x_eve = int((-400)*(1-et) + 80)  # slide da esquerda
        d.rectangle([(x_eve, cy_mid-130),(x_eve+620, cy_mid+130)],
                    fill=(10,22,38), outline=AMAR, width=2)
        d.text((x_eve+310, cy_mid-110), "eve.json  (Suricata)", font=F(26,bold=True), fill=AMAR, anchor="mm")
        for i,l in enumerate([
            '"src_ip": "185.220.101.42"',
            '"community_id": "1:abc123=="',
            '"signature": "ET EXPLOIT Realtek"',
        ]):
            d.text((x_eve+20, cy_mid-70+i*38), l, font=F(21), fill=CZ)
    # filterlog à direita
    if t > 0.2:
        et2 = ease_out((t-0.2)/0.4)
        x_pf = int((W+100)*(1-et2) + W-700)  # slide da direita
        d.rectangle([(x_pf, cy_mid-130),(x_pf+620, cy_mid+130)],
                    fill=(10,22,38), outline=VERDE, width=2)
        d.text((x_pf+310, cy_mid-110), "filterlog  (OPNsense)", font=F(26,bold=True), fill=VERDE, anchor="mm")
        for i,l in enumerate([
            'src=185.220.101.42',
            'community_id=1:abc123==',
            'action=block, dport=9034',
        ]):
            d.text((x_pf+20, cy_mid-70+i*38), l, font=F(21), fill=CZ)
    # Seta de junção central
    if t > 0.5:
        et3 = ease_out((t-0.5)/0.5)
        cx_arrow = W//2
        d.rectangle([(cx_arrow-120, cy_mid-35),(cx_arrow+120, cy_mid+35)],
                    fill=(*AZUL,int(30*et3)), outline=AZUL, width=2)
        a_col = tuple(int(c*et3) for c in BRAN)
        d.text((cx_arrow, cy_mid), "🔗  MATCH", font=F(28,bold=True), fill=a_col, anchor="mm")
    # Resultado
    if t > 0.7:
        et4 = ease_out((t-0.7)/0.3)
        a4 = tuple(int(c*et4) for c in VERDE)
        d.rectangle([(200, cy_mid+150),(W-200, cy_mid+220)],
                    fill=(*VERDE,int(15*et4)), outline=(*VERDE,int(100*et4)), width=1)
        d.text((W//2, cy_mid+185), "→  Desfecho conhecido para cada alerta, sem heurística",
               font=F(28,bold=True), fill=a4, anchor="mm")
    barra_progresso(d, 3/8 + t/8, AZUL)
    return img

def cena_4(t):
    """3 TRILHAS — separando o que importa."""
    img = Image.new("RGB",(W,H),BG)
    d   = ImageDraw.Draw(img)
    bg_gradient(d, BG, (6,18,34))
    tag_canto(d, "O FUNIL", VERDE)
    subtitulo_canto(d, "3 trilhas, 3 causas")
    linha_divisoria(d)
    mascote(d, W-120, H//2+200, size=55, col=VERDE, t_anim=t*2)
    cy_topo = 160
    trilhas = [
        (W//2-580, CZ,   "⬜", "INTERNA",    "6.495 alertas",  "Host legítimo 192.168.15.200\nFalso positivo — STUN, Discord",   0.0),
        (W//2,     AMAR, "📋", "REPUTAÇÃO",  "1.377 alertas",  "Divergência entre feeds\nET CINS / DShield",                      0.15),
        (W//2+580, VERM, "🚨", "EXPLORAÇÃO", "8 alertas",      "CVE-2021-35394 Realtek\nExploit ativo — porta UDP 9034",          0.30),
    ]
    for cx_t, col, ico, nome, num, desc, delay in trilhas:
        if t > delay:
            et = ease_out((t-delay)/0.5)
            yoff = int((1-et)*80)
            alpha_c = tuple(int(c*et) for c in col)
            # Card
            d.rectangle([(cx_t-240, cy_topo+yoff),(cx_t+240, cy_topo+500+yoff)],
                        fill=(*col,int(10*et)), outline=(*col,int(150*et)), width=2)
            d.text((cx_t, cy_topo+40+yoff), ico, font=F(72), fill=alpha_c, anchor="mm")
            d.text((cx_t, cy_topo+120+yoff), nome, font=F(32,bold=True), fill=alpha_c, anchor="mm")
            d.text((cx_t, cy_topo+175+yoff), num, font=F(52,bold=True), fill=BRAN, anchor="mm")
            for i,l in enumerate(desc.split("\n")):
                d.text((cx_t, cy_topo+240+i*44+yoff), l, font=F(24), fill=CZ, anchor="mm")
    # Seta para trilha de exploit
    if t > 0.7:
        et5 = ease_out((t-0.7)/0.3)
        a5 = tuple(int(c*et5) for c in VERM)
        d.text((W//2+580, cy_topo+480), "→ IA actua aqui", font=F(28,bold=True), fill=a5, anchor="mm")
    barra_progresso(d, 4/8 + t/8, VERDE)
    return img

def cena_5(t):
    """O EXPLOIT — cena climática, CVE-2021-35394."""
    img = Image.new("RGB",(W,H),BG)
    d   = ImageDraw.Draw(img)
    bg_gradient(d, (5,8,18), (10,20,35))
    tag_canto(d, "🚨 AMEAÇA REAL", VERM)
    subtitulo_canto(d, "CVE-2021-35394 · Realtek SDK RCE")
    linha_divisoria(d)
    # Glow vermelho pulsante
    pulse = (math.sin(t*math.pi*4)*0.5+0.5)
    glow_circle(d, W//2, H//2-100, int(300+pulse*60), VERM, int(20+pulse*20))
    # Número 8 central — enorme
    if t > 0.05:
        et = ease_out((t-0.05)/0.3)
        s_n = int(260*et)
        if s_n > 30:
            try: fn = ImageFont.truetype(f"{FDIR}/LiberationSans-Bold.ttf", s_n)
            except: fn = F(s_n, True)
            col_n = tuple(int(VERM[i]*0.6 + BRAN[i]*0.4) for i in range(3))
            d.text((W//2, H//2-150), "8", font=fn, fill=col_n, anchor="mm")
    if t > 0.3:
        et2 = ease_out((t-0.3)/0.4)
        a2 = tuple(int(c*et2) for c in CZ)
        d.text((W//2, H//2+60), "alertas de exploit real", font=F(42), fill=a2, anchor="mm")
        d.text((W//2, H//2+115), "CVE-2021-35394 · Realtek SDK · UDP porta 9034", font=F(30,bold=True), fill=a2, anchor="mm")
    # Terminal aparece
    if t > 0.55:
        et3 = ease_out((t-0.55)/0.45)
        linhas = [
            "# propor_regra.py → API REST OPNsense",
            "POST /api/firewall/filter/addRule",
            '  { "src": "118.31.169.106", "proto": "udp", "dport": "9034", "action": "block" }',
            "→ HTTP 200  {'result': 'saved'}  ✅",
            "→ 5 regras IA-aparecido ativas no PF",
        ]
        n_linhas = max(1, int(et3 * len(linhas)))
        x0, y0 = 200, H-320
        d.rectangle([(x0-15, y0-10),(W-200, y0+n_linhas*32+10)],
                    fill=(5,12,22), outline=VERDE, width=1)
        for i,l in enumerate(linhas[:n_linhas]):
            col_l = VERDE if ("HTTP" in l or "✅" in l or l.startswith("#")) else (AZUL if "POST" in l or "block" in l else CZ)
            d.text((x0, y0+i*30), l, font=F(21), fill=col_l)
    mascote(d, W-150, H-150, size=60, col=VERDE, t_anim=t*3)
    barra_progresso(d, 5/8 + t/8, VERM)
    return img

def cena_6(t):
    """ZERO FALSO POSITIVO — resultado da validação."""
    img = Image.new("RGB",(W,H),BG)
    d   = ImageDraw.Draw(img)
    bg_gradient(d, BG, (6,20,36))
    tag_canto(d, "✅ RESULTADO", VERDE)
    subtitulo_canto(d, "336.049 fluxos testados")
    linha_divisoria(d)
    mascote(d, W//2, 200, size=70, col=VERDE, t_anim=t*2)
    cy = H//2 + 50
    # 0% grande
    if t > 0.1:
        et = ease_out((t-0.1)/0.5)
        s_n = int(260*et)
        if s_n > 30:
            try: fn = ImageFont.truetype(f"{FDIR}/LiberationSans-Bold.ttf", s_n)
            except: fn = F(s_n, True)
            d.text((W//2, cy-40), "0%", font=fn, fill=VERDE, anchor="mm")
    if t > 0.5:
        et2 = ease_out((t-0.5)/0.5)
        a2 = tuple(int(c*et2) for c in BRAN)
        d.text((W//2, cy+100), "falso positivo", font=F(50), fill=a2, anchor="mm")
    # 4 métricas menores
    if t > 0.65:
        et3 = ease_out((t-0.65)/0.35)
        metricas = [
            (380,  "336.049", "fluxos benignos testados", VERDE),
            (780,  "5",       "regras ativas no PF",       AZUL),
            (1180, "100%",    "cobertura CVE-2021-35394",  VERDE),
            (1580, "0%",      "cobertura incremental\n(CrowdSec confirma)", CZ),
        ]
        for xm, val, lbl, col in metricas:
            yoff = int((1-et3)*40)
            d.rectangle([(xm-170, cy+170+yoff),(xm+170, cy+290+yoff)],
                        fill=(*col,int(15*et3)), outline=(*col,int(120*et3)), width=1)
            d.text((xm, cy+205+yoff), val, font=F(36,bold=True), fill=col, anchor="mm")
            for i,sl in enumerate(lbl.split("\n")):
                d.text((xm, cy+248+i*28+yoff), sl, font=F(20), fill=CZ, anchor="mm")
    barra_progresso(d, 6/8 + t/8, VERDE)
    return img

def cena_7(t):
    """ENCERRAMENTO — call to action."""
    img = Image.new("RGB",(W,H),BG)
    d   = ImageDraw.Draw(img)
    bg_gradient(d, BG, (8,22,40))
    cx, cy = W//2, H//2
    # Glow verde pulsante
    pulse = (math.sin(t*math.pi*2)*0.5+0.5)
    for r in [350,250,160]:
        glow_circle(d, cx, cy-50, int(r+pulse*20), VERDE, int(15+pulse*10))
    # Mascote central grande
    bob = int(math.sin(t*math.pi*3)*8)
    d.text((cx, cy-80+bob), "🐕", font=F(200), fill=BRAN, anchor="mm")
    # Textos com fade in sequencial
    if t > 0.2:
        et = ease_out((t-0.2)/0.4)
        a = tuple(int(c*et) for c in BRAN)
        d.text((cx, cy+120), "FARO", font=F(90,bold=True), fill=a, anchor="mm")
    if t > 0.4:
        et2 = ease_out((t-0.4)/0.4)
        a2 = tuple(int(c*et2) for c in AZUL)
        d.text((cx, cy+210), "Regras de Firewall com IA", font=F(42), fill=a2, anchor="mm")
    if t > 0.6:
        et3 = ease_out((t-0.6)/0.4)
        a3 = tuple(int(c*et3) for c in VERDE)
        d.text((cx, cy+280), "liaa-aparecido.github.io", font=F(36,bold=True), fill=a3, anchor="mm")
    if t > 0.75:
        et4 = ease_out((t-0.75)/0.25)
        a4 = tuple(int(c*et4) for c in CZ)
        d.text((cx, cy+340), "Aparecido de Souza Vieira Junior · LIAA 2026/2 · UNIPAMPA", font=F(26), fill=a4, anchor="mm")
    # Fade out final
    if t > 0.85:
        fade = (t-0.85)/0.15
        overlay = Image.new("RGB",(W,H),(0,0,0))
        img = Image.blend(img, overlay, fade)
        d = ImageDraw.Draw(img)
    barra_progresso(d, min(8/8, 7/8 + t/8), VERDE)
    return img

CENAS = [cena_0, cena_1, cena_2, cena_3, cena_4, cena_5, cena_6, cena_7]

# ═════════════════════════════════════════════════════════════════
# RENDER PRINCIPAL
# ═════════════════════════════════════════════════════════════════
def main():
    # Limpar frames antigos
    for f in FRAMES.glob("*.png"):
        f.unlink()

    # 1. Gerar áudios
    print("Gerando narração Microsoft Antonio Neural (pt-BR)...")
    audio_data = asyncio.run(gerar_audios())
    audio_duracoes = [d for _,d in audio_data]
    duracao_total = sum(audio_duracoes)
    print(f"  Duração total da narração: {duracao_total:.1f}s")

    # Ajustar durações das cenas para o áudio real
    cenas_dur = []
    for idx, (scene_id, dur_estimado, _) in enumerate(ROTEIRO):
        dur_real = audio_duracoes[idx] if idx < len(audio_duracoes) else dur_estimado
        # Dar 0.5s de margem após o áudio
        dur_cena = dur_real + 0.5
        cenas_dur.append(dur_cena)

    # 2. Renderizar frames com animação
    print(f"\nRenderizando {len(CENAS)} cenas em 1920×1080...")
    total_frames = 0
    for idx, (scene_fn, dur_cena) in enumerate(zip(CENAS, cenas_dur)):
        n = int(dur_cena * FPS)
        for i in range(n):
            t = i / n
            frame = scene_fn(t)
            frame.save(FRAMES / f"f{total_frames:06d}.png")
            total_frames += 1
        print(f"  Cena {idx}: {n} frames ({dur_cena:.1f}s)")

    print(f"\n  Total: {total_frames} frames  ({total_frames/FPS:.1f}s)")

    # 3. Gerar legendas
    print("\nGerando legendas .vtt...")
    gerar_vtt(audio_data)

    # 4. Montar vídeo sem áudio
    video_tmp = "/tmp/faro_sem_audio2.mp4"
    print("\nMontando MP4...")
    subprocess.run([
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-pattern_type", "glob",
        "-i", str(FRAMES/"f*.png"),
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        video_tmp
    ], check=True, capture_output=True)

    # 5. Concatenar áudios
    concat_txt = "/tmp/faro_concat2.txt"
    with open(concat_txt, "w") as f:
        for p, dur in audio_data:
            if p.exists():
                f.write(f"file '{p}'\n")

    audio_concat = "/tmp/faro_narr2.mp3"
    r = subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0",
         "-i", concat_txt, "-c", "copy", audio_concat],
        capture_output=True
    )

    video_final = str(OUT / "faro_video_novo.mp4")

    if r.returncode == 0:
        # 6. Mixar vídeo + narração + trilha suave
        # Trilha suave de fundo (gerada inline com sine waves)
        trilha_cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi",
            "-i", f"sine=frequency=180:duration={total_frames/FPS+2}",
            "-f", "lavfi",
            "-i", f"sine=frequency=270:duration={total_frames/FPS+2}",
            "-filter_complex",
            "[0]volume=0.04[a];[1]volume=0.025[b];[a][b]amix=inputs=2[bg];"
            "[bg]afade=t=in:st=0:d=3,afade=t=out:st={:.0f}:d=4[bgf]".format(
                total_frames/FPS-4),
            "-map", "[bgf]",
            "-c:a", "aac", "-b:a", "64k",
            "/tmp/faro_trilha2.aac"
        ]
        subprocess.run(trilha_cmd, capture_output=True)

        print("Mixando vídeo + narração + trilha...")
        mix_inputs = [
            "ffmpeg", "-y",
            "-i", video_tmp,
            "-i", audio_concat,
        ]
        # Adicionar trilha se foi gerada
        trilha_ok = os.path.exists("/tmp/faro_trilha2.aac")
        if trilha_ok:
            mix_inputs += ["-i", "/tmp/faro_trilha2.aac"]
            filter_audio = "[1:a]volume=1.0[narr];[2:a]volume=0.15[bg];[narr][bg]amix=inputs=2[audio]"
            mix_inputs += [
                "-filter_complex", filter_audio,
                "-map", "0:v", "-map", "[audio]",
            ]
        else:
            mix_inputs += ["-map", "0:v", "-map", "1:a"]

        mix_inputs += [
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "128k",
            "-shortest",
            video_final
        ]
        subprocess.run(mix_inputs, check=True, capture_output=True)
        print(f"✅  Vídeo com narração + trilha: {video_final}")
    else:
        import shutil
        shutil.copy(video_tmp, video_final)
        print(f"⚠️  Sem áudio: {video_final}")

    size = os.path.getsize(video_final) // (1024*1024)
    dur  = total_frames / FPS
    print(f"\n{'='*55}")
    print(f"✅  CONCLUÍDO")
    print(f"   Vídeo:      {video_final}  ({size} MB)")
    print(f"   Duração:    {dur:.1f}s")
    print(f"   Resolução:  1920×1080 (1080p)")
    print(f"   Narração:   Microsoft Antonio Neural pt-BR")
    print(f"   Legendas:   {OUT}/faro.vtt")
    print(f"{'='*55}")

if __name__ == "__main__":
    main()
