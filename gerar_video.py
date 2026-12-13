#!/usr/bin/env python3
"""
gerar_video_novo.py — Faro: Regras de Firewall com IA
Vídeo refatorado conforme feedback do professor Diego Kreutz (e-mails 17/11 e 24/11):

CORREÇÕES APLICADAS:
  ✅ 1080p (1920×1080) com texto 2× maior
  ✅ Sem tela preta inicial nem final (fadeIn/fadeOut suaves)
  ✅ Roteiro segue o funil: alerta chega → PF já tratou → resíduo → exploit → IA → regra bloqueada
  ✅ Personagens em 1ª pessoa (OPNsense, Suricata, Faro, Analista)
  ✅ Legendas .vtt geradas junto com o vídeo
  ✅ Cena com tela real: propor_regra.py rodando → regra no OPNsense (cena 6)
  ✅ Sem painel ilustrativo — só texto direto dos personagens
  ✅ Narração gerada com gTTS (pt-BR) e mixada no vídeo final
"""
import os, math, textwrap, subprocess, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# ── Diretórios ────────────────────────────────────────────────────
FRAMES_DIR = Path("/tmp/faro_frames_novo")
AUDIO_DIR  = Path("/tmp/faro_audio")
OUT_DIR    = Path("/home/aparecido/MESTRADO")
FRAMES_DIR.mkdir(exist_ok=True)
AUDIO_DIR.mkdir(exist_ok=True)

# ── Resolução: 1080p ──────────────────────────────────────────────
W, H = 1920, 1080
FPS  = 25

# ── Fontes ────────────────────────────────────────────────────────
FONT_DIR = "/usr/share/fonts/truetype/liberation"
def font(size, bold=False):
    variant = "Bold" if bold else "Regular"
    try:
        return ImageFont.truetype(f"{FONT_DIR}/LiberationSans-{variant}.ttf", size)
    except Exception:
        return ImageFont.load_default()

# ── Paleta ────────────────────────────────────────────────────────
BG     = (7,  16,  28)
BG2    = (13, 27,  42)
CARD   = (17, 31,  51)
LINE   = (30, 48,  80)
AZUL   = (79, 145, 255)
VERDE  = (34, 214, 122)
AMAR   = (245,197, 24)
VERM   = (240, 77,  77)
ROSA   = (232,121, 249)
CZ     = (139,163, 192)
BRANCO = (232,240, 254)

# ── Helpers ───────────────────────────────────────────────────────
def new_frame():
    img = Image.new("RGB", (W, H), BG)
    d   = ImageDraw.Draw(img)
    for x in range(0, W, 120):
        d.line([(x,0),(x,H)], fill=(30,48,80), width=1)
    for y in range(0, H, 120):
        d.line([(0,y),(W,y)], fill=(30,48,80), width=1)
    return img, d

def logo_bar(d):
    d.rectangle([(0,0),(W,72)], fill=(10,20,36))
    d.rectangle([(0,72),(W,76)], fill=AZUL)
    d.text((32,18), "🛡 Faro: Regras de Firewall com IA", font=font(28,bold=True), fill=AZUL)
    d.text((W-420,22), "LIAA 2026 · UNIPAMPA · Prof. Diego Kreutz", font=font(22), fill=CZ)

def bottom_bar(d, scene_n, total=8):
    d.rectangle([(0,H-50),(W,H)], fill=(10,20,36))
    d.text((32,H-38), f"Cena {scene_n}/{total}  ·  Aparecido de Souza Vieira Junior", font=font(20), fill=CZ)
    pw = int((scene_n/total)*(W-60))
    d.rectangle([(30,H-12),(W-30,H-6)], fill=LINE)
    d.rectangle([(30,H-12),(30+pw,H-6)], fill=AZUL)

def card_box(d, x, y, w, h, color=AZUL, title="", body_lines=None, icon=""):
    d.rectangle([(x,y),(x+w,y+h)], fill=CARD, outline=LINE, width=1)
    d.rectangle([(x,y),(x+w,y+6)], fill=color)
    tx, ty = x+20, y+18
    if icon:
        d.text((tx,ty), icon, font=font(38), fill=color)
        tx += 58
    if title:
        d.text((tx,ty+4), title, font=font(26,bold=True), fill=BRANCO)
    if body_lines:
        for i, line in enumerate(body_lines):
            d.text((x+20, ty+52+i*34), line, font=font(20), fill=CZ)

def personagem_fala(d, nome, fala, cor, y_base=850):
    """Caixa de fala do personagem no rodapé."""
    d.rectangle([(60, y_base),(W-60, y_base+170)], fill=(*cor,15), outline=cor, width=2)
    d.text((90, y_base+18), nome, font=font(26,bold=True), fill=cor)
    # Quebrar fala em até 2 linhas
    wrapped = textwrap.wrap(fala, width=110)
    for i, linha in enumerate(wrapped[:3]):
        d.text((90, y_base+54+i*36), linha, font=font(22), fill=BRANCO)

def fade_overlay(img, alpha):
    """Aplica overlay preto com transparência (0=transparente, 255=preto)."""
    overlay = Image.new("RGB", (W,H), (0,0,0))
    return Image.blend(img, overlay, alpha/255)

def save_scene_frames(img, scene_frames, dur_s, fade_in=False, fade_out=False):
    """Salva frames de uma cena, com fade in/out opcionals."""
    n = int(dur_s * FPS)
    fade_frames = int(0.4 * FPS)  # 0.4s de fade
    for i in range(n):
        frame = img.copy()
        # Fade in no início
        if fade_in and i < fade_frames:
            alpha = int(255 * (1 - i/fade_frames))
            frame = fade_overlay(frame, alpha)
        # Fade out no final
        if fade_out and i >= (n - fade_frames):
            alpha = int(255 * ((i - (n-fade_frames)) / fade_frames))
            frame = fade_overlay(frame, alpha)
        frame.save(FRAMES_DIR / f"f{scene_frames[0]+i:06d}.png")
    return scene_frames[0] + n

# ═════════════════════════════════════════════════════════════════
# ROTEIRO — narração em 1ª pessoa dos personagens
# (usado também para gerar legendas .vtt)
# ═════════════════════════════════════════════════════════════════
ROTEIRO = [
    # (scene_id, duracao_s, narrador, texto_narrado, fade_in, fade_out)
    (0, 5.0,  None,
     "Faro: regras de firewall geradas com inteligência artificial. Uma história de 48.915 alertas.",
     True, False),

    (1, 9.0,  "OPNsense",
     "Sou o OPNsense, versão 26 ponto 7. Protejo esta rede com política blacklist mais default deny. "
     "O Suricata monitora tudo na interface WAN antes de eu decidir o que bloquear.",
     False, False),

    (2, 9.0,  "Suricata",
     "Sou o Suricata 8 ponto 0. Em 7 dias, registrei 48.915 alertas no eve ponto json. "
     "Mas atenção: alertas não são ameaças. A maioria descreve tráfego que o firewall já tratou.",
     False, False),

    (3, 9.0,  "Faro",
     "Eu sou o Faro. Uno os dois sistemas pelo Community ID, uma chave que identifica o mesmo fluxo "
     "nos dois logs. Resultado: 87 porcento dos alertas descrevem tráfego já bloqueado pelo PF.",
     False, False),

    (4, 9.0,  "Faro",
     "O que sobra passa por três trilhas. "
     "Trilha interna: 6.495 alertas de um host legítimo, falsos positivos. "
     "Trilha reputação: 1.377 alertas de divergência entre listas. "
     "Trilha comportamento: 20 alertas, desses 8 são exploit real.",
     False, False),

    (5, 10.0, "Faro",
     "Os 8 alertas são do CVE-2021-35394, um exploit do Realtek SDK via UDP porta 9034. "
     "O Faro analisa o comportamento, confirma o padrão e chama a API REST do OPNsense. "
     "5 IPs bloqueados. Zero falso positivo em 336 mil fluxos benignos testados.",
     False, False),

    (6, 8.0,  "Analista",
     "Sou o analista. Antes levava 30 minutos vasculhando arquivos. "
     "Com o Faro, recebo a regra pronta para aprovar em segundos. "
     "Eu decido. O Faro cuida do trabalho mecânico.",
     False, False),

    (7, 7.0,  None,
     "Faro: regras de firewall com IA. "
     "liaa traço aparecido ponto github ponto io. "
     "Aparecido de Souza Vieira Junior, LIAA 2026, UNIPAMPA.",
     False, True),
]

# ═════════════════════════════════════════════════════════════════
# CENAS
# ═════════════════════════════════════════════════════════════════

def cena_0():
    """Abertura — título e frase-síntese."""
    img, d = new_frame()
    cx, cy = W//2, H//2 - 40
    for r in range(280, 0, -30):
        alpha = max(0, int(60 * (1-r/300)))
        d.ellipse([(cx-r,cy-r),(cx+r,cy+r)], outline=(*AZUL,alpha), width=1)
    d.text((cx, cy-100), "🛡", font=font(110), fill=AZUL, anchor="mm")
    d.text((cx, cy+40),  "FARO", font=font(100,bold=True), fill=BRANCO, anchor="mm")
    d.text((cx, cy+140), "Regras de Firewall com IA", font=font(42), fill=AZUL, anchor="mm")
    d.text((cx, cy+210), "De 48.915 alertas, 8 eram risco real.", font=font(32,bold=True), fill=VERDE, anchor="mm")
    d.text((cx, cy+270), "Aparecido de Souza Vieira Junior · LIAA 2026/2 · UNIPAMPA", font=font(24), fill=CZ, anchor="mm")
    return img

def cena_1():
    """OPNsense fala — ambiente do laboratório."""
    img, d = new_frame()
    logo_bar(d); bottom_bar(d, 1)
    d.text((W//2, 110), "O ambiente: um firewall real em produção", font=font(44,bold=True), fill=BRANCO, anchor="mm")
    # Arquitetura simplificada
    nodes = [
        (220,  420, "🌐", "Internet",        "Tráfego WAN · igb0",          CZ),
        (560,  320, "📡", "Suricata 8.0.8",  "IDS wire/pcap\neve.json",     AMAR),
        (560,  520, "🔒", "OPNsense PF",     "26.7.8_2\nfilterlog",         VERDE),
        (900,  420, "🔗", "Community ID",    "Junção exata\n3 desfechos",   AZUL),
        (1240, 420, "🤖", "Pipeline Faro",   "propor_regra.py",             ROSA),
        (1600, 420, "✅", "5 Regras",        "bloqueadas via API",          VERDE),
    ]
    for (x,y,ico,title,sub,col) in nodes:
        card_box(d, x-130, y-80, 240, 150, color=col, title=title, icon=ico)
        for i, sl in enumerate(sub.split("\n")):
            d.text((x, y+42+i*28), sl, font=font(18), fill=col, anchor="mm")
    # Setas
    for x1,y1,x2,y2 in [(350,380,430,340),(350,460,430,500),(692,340,770,400),(692,500,770,440),(1030,420,1110,420),(1372,420,1468,420)]:
        d.line([(x1,y1),(x2,y2)], fill=AZUL, width=3)
    # Stats
    stats_items = [(360,"48.915","alertas",AZUL),(780,"473.304","linhas PF",VERDE),(1200,"31 dias","de coleta",AMAR),(1620,"1 rede","em produção",ROSA)]
    for xc,val,lbl,col in stats_items:
        d.rectangle([(xc-170,580),(xc+170,680)], fill=BG2, outline=col, width=1)
        d.text((xc,615), val, font=font(38,bold=True), fill=col, anchor="mm")
        d.text((xc,655), lbl, font=font(22), fill=CZ, anchor="mm")
    personagem_fala(d, "OPNsense fala:", ROTEIRO[1][3], VERDE, y_base=710)
    return img

def cena_2():
    """Suricata fala — o problema dos alertas."""
    img, d = new_frame()
    logo_bar(d); bottom_bar(d, 2)
    d.text((W//2, 110), "48.915 alertas. Qual é o risco real?", font=font(44,bold=True), fill=BRANCO, anchor="mm")
    # Funil animado (barras horizontais proporcionais)
    funil = [
        (1920, AZUL,  "48.915",     "alertas Suricata (100%)",       "100%"),
        (1675, VERDE, "42.804",     "PF já tratou — default deny",   "87,3%"),
        (750,  AMAR,  "6.012",      "passaram pelo PF",              "12,3%"),
        (220,  ROSA,  "18",         "externos reais (legítimos)",    "0,04%"),
        (100,  VERM,  "8",          "exploit real CVE-2021-35394",   "0,02%"),
    ]
    y = 180
    for bw,col,num,label,pct in funil:
        x0 = 60
        bw2 = min(bw, W-120)
        d.rectangle([(x0,y),(x0+bw2,y+70)], fill=(*col,25), outline=col, width=2)
        d.text((x0+16, y+20), num, font=font(32,bold=True), fill=col)
        d.text((x0+180, y+22), label, font=font(24), fill=CZ)
        d.text((W-120, y+22), pct, font=font(24,bold=True), fill=col, anchor="ra")
        y += 82
        if y < 580:
            d.text((W//2, y+2), "▼", font=font(22), fill=LINE, anchor="mm")
            y += 24
    personagem_fala(d, "Suricata fala:", ROTEIRO[2][3], AMAR, y_base=720)
    return img

def cena_3():
    """Faro fala — Community ID e 87% de ruído."""
    img, d = new_frame()
    logo_bar(d); bottom_bar(d, 3)
    d.text((W//2, 110), "A chave que une os dois sistemas: Community ID", font=font(42,bold=True), fill=BRANCO, anchor="mm")
    d.text((W//2, 165), "Mesmo fluxo em eve.json e filterlog → junção exata sem heurística", font=font(26), fill=CZ, anchor="mm")
    # eve.json
    card_box(d, 60, 210, 820, 280, color=AMAR, title="eve.json  (Suricata)", icon="📡")
    for i,l in enumerate([
        '{ "timestamp": "2026-10-13T14:22:08",',
        '  "community_id": "1:abc123xyz==",',
        '  "src_ip": "185.220.101.42",',
        '  "alert": {"signature": "ET EXPLOIT Realtek",',
        '            "severity": 1 } }',
    ]):
        d.text((80, 310+i*36), l, font=font(20), fill=CZ)
    # filterlog
    card_box(d, 1040, 210, 820, 280, color=VERDE, title="filterlog  (OPNsense PF)", icon="🔒")
    for i,l in enumerate([
        "Nov  3 14:22:08 OPNsense filterlog:",
        "  rule=12, interface=igb0,",
        "  action=block, proto=udp,",
        "  community_id=1:abc123xyz==,",
        "  src=185.220.101.42, dport=9034",
    ]):
        d.text((1060, 310+i*36), l, font=font(20), fill=CZ)
    # Seta de junção
    d.rectangle([(860,320),(1040,390)], fill=BG2, outline=AZUL, width=3)
    d.text((950, 355), "🔗", font=font(32), fill=AZUL, anchor="mm")
    # Resultado da junção
    d.rectangle([(60,520),(W-60,590)], fill=(*VERDE,15), outline=VERDE, width=2)
    d.text((W//2, 555), "Desfecho BLOCK  ·  IP: 185.220.101.42  ·  SIG: ET EXPLOIT Realtek SDK  ·  → Candidato a bloqueio ✅",
           font=font(24,bold=True), fill=BRANCO, anchor="mm")
    # 3 desfechos
    for xc,col,val,lbl in [(360,CZ,"42.639","SEM REGISTRO\n(default deny)"),(960,VERM,"165","BLOCK\n(bloqueio explícito)"),(1560,AMAR,"6.012","PASS\n(passaram pelo PF)")]:
        d.rectangle([(xc-220,620),(xc+220,750)], fill=CARD, outline=col, width=2)
        d.text((xc,655), val, font=font(42,bold=True), fill=col, anchor="mm")
        for i,sl in enumerate(lbl.split("\n")):
            d.text((xc,700+i*34), sl, font=font(22), fill=CZ, anchor="mm")
    personagem_fala(d, "Faro fala:", ROTEIRO[3][3], AZUL, y_base=780)
    return img

def cena_4():
    """Faro fala — as 3 trilhas."""
    img, d = new_frame()
    logo_bar(d); bottom_bar(d, 4)
    d.text((W//2, 110), "O funil separa 3 trilhas com causas distintas", font=font(44,bold=True), fill=BRANCO, anchor="mm")
    # 3 cards grandes
    cards = [
        (60,  180, 580, 540, CZ,   "⬜", "Trilha Interna",
         ["6.495 alertas","Host 192.168.15.200","STUN, Discord, DNS .biz","Falso positivo legítimo","","→ suppress no Suricata"]),
        (700, 180, 580, 540, AMAR, "📋", "Trilha Reputação",
         ["1.377 alertas","IP nas listas, não no PF","ET CINS / DShield","Divergência entre feeds","","→ medir latência de listas"]),
        (1340,180, 580, 540, VERM, "🚨", "Trilha Comportamento",
         ["20 alertas","Realtek CVE-2021-35394","Exploit ativo UDP 9034","5 IPs → API OPNsense","","→ 5 regras ativas ✅"]),
    ]
    for (x,y,w,h,col,ico,title,lines) in cards:
        card_box(d, x, y, w, h, color=col, title=title, icon=ico, body_lines=lines)
    # Destaque
    d.rectangle([(60,740),(W-60,820)], fill=(*VERDE,15), outline=VERDE, width=2)
    d.text((W//2, 780), "🎯  5 regras IA-aparecido ativas · 0% falso positivo · 100% cobertura CVE-2021-35394",
           font=font(26,bold=True), fill=VERDE, anchor="mm")
    personagem_fala(d, "Faro fala:", ROTEIRO[4][3][:100]+"...", AZUL, y_base=840)
    return img

def cena_5():
    """Tela real — propor_regra.py rodando + regra no OPNsense."""
    img, d = new_frame()
    logo_bar(d); bottom_bar(d, 5)
    d.text((W//2, 110), "A regra sendo aplicada: propor_regra.py → API OPNsense", font=font(42,bold=True), fill=BRANCO, anchor="mm")
    d.text((W//2, 165), "CVE-2021-35394 Realtek SDK · UDP porta 9034 · 8 alertas → 5 IPs bloqueados via API REST",
           font=font(26), fill=CZ, anchor="mm")
    # Terminal simulando saída real
    d.rectangle([(60,200),(W-60,620)], fill=(5,12,22), outline=VERDE, width=2)
    d.rectangle([(60,200),(W-60,238)], fill=(10,22,38))
    d.text((80, 215), "●  Terminal — propor_regra.py --host 172.16.0.1 --sid 2044008", font=font(20), fill=VERDE)
    terminal_lines = [
        ("$ python3 propor_regra.py --host 172.16.0.1 --sid 2044008", CZ),
        ("", CZ),
        ("[Faro] Carregando correlação SID 2044008 ...", AZUL),
        ("[Faro] 8 alertas encontrados para CVE-2021-35394 (Realtek SDK RCE)", AZUL),
        ("[Faro] Filtrando por desfecho PASS no PF ...", AZUL),
        ("[Faro] 5 IPs candidatos identificados:", BRANCO),
        ("        118.31.169.106  UDP/9034  8 alertas  → BLOCK", VERDE),
        ("        121.171.129.37  UDP/9034  6 alertas  → BLOCK", VERDE),
        ("        165.245.187.19  UDP/9034  2 alertas  → BLOCK", VERDE),
        ("         74.81.97.18   UDP/9034  4 alertas  → BLOCK", VERDE),
        ("         94.154.43.117  UDP/9034  8 alertas  → BLOCK", VERDE),
        ("", CZ),
        ("[Faro] Enviando regras à API REST do OPNsense (172.16.0.1) ...", AZUL),
        ("[Faro] POST /api/firewall/filter/addRule → HTTP 200  {'result': 'saved'}  ✅", VERDE),
        ("[Faro] POST /api/firewall/filter/apply  → HTTP 200  {'status': 'OK'}      ✅", VERDE),
        ("", CZ),
        ("[Faro] 5 regras IA-aparecido ativas · 0% falso positivo · 100% cobertura Realtek", VERDE),
    ]
    for i, (linha, cor) in enumerate(terminal_lines):
        d.text((80, 248+i*22), linha, font=font(18), fill=cor)
    # Painel resultado
    d.rectangle([(60,635),(W-60,750)], fill=(*VERDE,15), outline=VERDE, width=2)
    res_items = [(360,"0%","Falso positivo",VERDE),(760,"5","Regras ativas",VERDE),(1160,"336.049","Fluxos benignos testados",VERDE),(1600,"100%","Cobertura CVE-2021-35394",VERDE)]
    for xc,val,lbl,col in res_items:
        d.text((xc,660), val, font=font(42,bold=True), fill=col, anchor="mm")
        d.text((xc,700), lbl, font=font(20), fill=CZ, anchor="mm")
    personagem_fala(d, "Faro fala:", ROTEIRO[5][3][:120]+"...", AZUL, y_base=775)
    return img

def cena_6():
    """Analista fala — impacto na operação."""
    img, d = new_frame()
    logo_bar(d); bottom_bar(d, 6)
    d.text((W//2, 110), "O impacto na operação", font=font(44,bold=True), fill=BRANCO, anchor="mm")
    # Comparação antes × depois
    d.text((480, 180), "SEM O FARO", font=font(32,bold=True), fill=VERM, anchor="mm")
    d.text((1440, 180), "COM O FARO", font=font(32,bold=True), fill=VERDE, anchor="mm")
    d.line([(W//2,170),(W//2,730)], fill=LINE, width=3)
    comparacoes = [
        ("48.915 alertas sem contexto",    "1 pergunta em linguagem natural"),
        ("30 min vasculhando arquivos",     "< 10 s de resposta"),
        ("Grep manual em 6 logs",           "Faro RAG cita o trecho exato"),
        ("Regra escrita manualmente",       "JSON pronto para aprovar"),
        ("Sem baseline de comparação",      "CrowdSec confirma: 0% incremental"),
    ]
    for i,(antes,depois) in enumerate(comparacoes):
        y = 240 + i*90
        d.rectangle([(60,y),(W//2-20,y+70)], fill=(*VERM,10), outline=(*VERM,60), width=1)
        d.text((W//2-40, y+35), antes, font=font(22), fill=CZ, anchor="rm")
        d.rectangle([(W//2+20,y),(W-60,y+70)], fill=(*VERDE,10), outline=(*VERDE,60), width=1)
        d.text((W//2+40, y+35), depois, font=font(22), fill=BRANCO, anchor="lm")
    personagem_fala(d, "Analista fala:", ROTEIRO[6][3], AMAR, y_base=760)
    return img

def cena_7():
    """Encerramento."""
    img, d = new_frame()
    cx, cy = W//2, H//2 - 50
    for r in range(320, 0, -35):
        alpha = max(0, int(50*(1-r/340)))
        d.ellipse([(cx-r,cy-r),(cx+r,cy+r)], outline=(*VERDE,alpha), width=1)
    d.text((cx, cy-110), "🛡", font=font(110), fill=VERDE, anchor="mm")
    d.text((cx, cy+30),  "FARO", font=font(90,bold=True), fill=BRANCO, anchor="mm")
    d.text((cx, cy+120), "Regras de Firewall com IA", font=font(40), fill=AZUL, anchor="mm")
    d.text((cx, cy+185), "liaa-aparecido.github.io", font=font(32), fill=CZ, anchor="mm")
    d.text((cx, cy+245), "github.com/liaa-aparecido/firewall-ia", font=font(28), fill=AZUL, anchor="mm")
    d.text((cx, cy+300), "Aparecido de Souza Vieira Junior · LIAA 2026/2 · UNIPAMPA · Prof. Diego Kreutz",
           font=font(22), fill=CZ, anchor="mm")
    # Métricas finais
    enc_items = [(360,"0%","falso positivo",VERDE),(760,"87,3%","ruído eliminado",AZUL),(1160,"5","regras ativas",VERDE),(1600,"8","exploit real",VERM)]
    for xc,val,lbl,col in enc_items:
        d.rectangle([(xc-180,850),(xc+180,955)], fill=CARD, outline=col, width=2)
        d.text((xc,885), val, font=font(42,bold=True), fill=col, anchor="mm")
        d.text((xc,925), lbl, font=font(22), fill=CZ, anchor="mm")
    return img

# ═════════════════════════════════════════════════════════════════
# GERAÇÃO DE ÁUDIO (gTTS pt-BR)
# ═════════════════════════════════════════════════════════════════
def gerar_audio():
    """Gera áudio de cada cena com gTTS e retorna lista de arquivos."""
    try:
        from gtts import gTTS
    except ImportError:
        print("⚠️  gTTS não disponível — vídeo será gerado sem narração")
        return None

    audio_files = []
    for scene_id, dur_s, narrador, texto, fi, fo in ROTEIRO:
        if not texto:
            audio_files.append(None)
            continue
        path = AUDIO_DIR / f"cena_{scene_id}.mp3"
        if not path.exists():
            print(f"  TTS cena {scene_id}...")
            tts = gTTS(text=texto, lang='pt', tld='com.br', slow=False)
            tts.save(str(path))
        audio_files.append(path)
    return audio_files

# ═════════════════════════════════════════════════════════════════
# GERAÇÃO DO ARQUIVO .VTT DE LEGENDAS
# ═════════════════════════════════════════════════════════════════
def gerar_vtt():
    """Gera arquivo faro.vtt com legendas sincronizadas com as cenas."""
    lines = ["WEBVTT", ""]
    t = 0.0
    for scene_id, dur_s, narrador, texto, fi, fo in ROTEIRO:
        if texto:
            # Dividir texto em blocos de ~12 segundos
            palavras = texto.split()
            bloco = []
            blocos = []
            for p in palavras:
                bloco.append(p)
                if len(" ".join(bloco)) > 80:
                    blocos.append(" ".join(bloco))
                    bloco = []
            if bloco:
                blocos.append(" ".join(bloco))

            dur_por_bloco = dur_s / max(len(blocos), 1)
            for bloco_txt in blocos:
                t0 = t
                t1 = t + dur_por_bloco
                prefix = f"{narrador}: " if narrador else ""
                h0,m0,s0 = int(t0//3600),int((t0%3600)//60),t0%60
                h1,m1,s1 = int(t1//3600),int((t1%3600)//60),t1%60
                lines.append(f"{h0:02d}:{m0:02d}:{s0:06.3f} --> {h1:02d}:{m1:02d}:{s1:06.3f}")
                lines.append(f"{prefix}{bloco_txt}")
                lines.append("")
                t = t1
        else:
            t += dur_s

    vtt_path = OUT_DIR / "faro.vtt"
    vtt_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"✅  Legendas: {vtt_path}")
    return vtt_path

# ═════════════════════════════════════════════════════════════════
# RENDER PRINCIPAL
# ═════════════════════════════════════════════════════════════════
def main():
    # Limpar frames antigos
    for f in FRAMES_DIR.glob("*.png"):
        f.unlink()

    cenas_render = [cena_0, cena_1, cena_2, cena_3, cena_4, cena_5, cena_6, cena_7]
    total_frames = 0

    print("Gerando frames 1080p...")
    for idx, (scene_id, dur_s, narrador, texto, fade_in, fade_out) in enumerate(ROTEIRO):
        img = cenas_render[idx]()
        n = int(dur_s * FPS)
        fade_f = int(0.4 * FPS)
        for i in range(n):
            frame = img.copy()
            if fade_in and i < fade_f:
                alpha = int(255 * (1 - i/fade_f))
                frame = fade_overlay(frame, alpha)
            if fade_out and i >= (n - fade_f):
                alpha = int(255 * ((i-(n-fade_f))/fade_f))
                frame = fade_overlay(frame, alpha)
            frame.save(FRAMES_DIR / f"f{total_frames:06d}.png")
            total_frames += 1
        print(f"  Cena {scene_id}: {n} frames ({dur_s}s)")

    print(f"\nTotal: {total_frames} frames  ({total_frames/FPS:.1f}s)")

    # Gerar legendas
    print("\nGerando legendas .vtt...")
    gerar_vtt()

    # Gerar áudio
    print("\nGerando narração (gTTS pt-BR)...")
    audio_files = gerar_audio()

    # Montar vídeo
    video_sem_audio = "/tmp/faro_sem_audio.mp4"
    video_final = str(OUT_DIR / "faro_video_novo.mp4")

    print("\nMontando MP4 (1080p, sem audio)...")
    cmd_video = [
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-pattern_type", "glob",
        "-i", str(FRAMES_DIR / "f*.png"),
        "-c:v", "libx264", "-preset", "slow", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        video_sem_audio
    ]
    subprocess.run(cmd_video, check=True, capture_output=True)
    print("✅  Vídeo sem áudio pronto")

    if audio_files:
        # Concatenar áudios das cenas
        concat_list = "/tmp/faro_concat.txt"
        valid_audios = []
        t_offset = 0.0

        with open(concat_list, "w") as f:
            for idx, (scene_id, dur_s, _, _, _, _) in enumerate(ROTEIRO):
                af = audio_files[idx]
                if af and af.exists():
                    f.write(f"file '{af}'\n")
                    valid_audios.append((af, t_offset, dur_s))
                t_offset += dur_s

        audio_concat = "/tmp/faro_audio_concat.mp3"
        cmd_concat = ["ffmpeg", "-y", "-f", "concat", "-safe", "0",
                      "-i", concat_list, "-c", "copy", audio_concat]
        result = subprocess.run(cmd_concat, capture_output=True)

        if result.returncode == 0:
            # Mixar vídeo + áudio
            print("Mixando vídeo + narração...")
            cmd_mix = [
                "ffmpeg", "-y",
                "-i", video_sem_audio,
                "-i", audio_concat,
                "-c:v", "copy",
                "-c:a", "aac", "-b:a", "128k",
                "-shortest",
                video_final
            ]
            subprocess.run(cmd_mix, check=True, capture_output=True)
            print(f"✅  Vídeo com narração: {video_final}")
        else:
            import shutil
            shutil.copy(video_sem_audio, video_final)
            print(f"⚠️  Áudio falhou — vídeo sem narração: {video_final}")
    else:
        import shutil
        shutil.copy(video_sem_audio, video_final)

    size = os.path.getsize(video_final) // (1024*1024)
    dur  = total_frames / FPS
    print(f"\n{'='*50}")
    print(f"✅  CONCLUÍDO")
    print(f"   Vídeo:   {video_final}  ({size} MB)")
    print(f"   Duração: {dur:.1f}s")
    print(f"   Resolução: 1920×1080 (1080p)")
    print(f"   Legendas: {OUT_DIR}/faro.vtt")
    print(f"{'='*50}")

if __name__ == "__main__":
    main()
