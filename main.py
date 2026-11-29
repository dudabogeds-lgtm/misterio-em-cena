# -*- coding: utf-8 -*-
"""
Robô Oficial de Produção e Publicação Automática de Causos Rurais de Terror.
Canal: Mistério em Cena / Causos Sombrios do Sertão.
Formatos Suportados:
- SHORTS (Vertical 720x1280, ~2 minutos, sincronia total frase-imagem, legendas e thumbnail vertical)
- VÍDEOS LONGOS (Horizontal 16:9 1920x1080, compilação de 4 causos = ~8 minutos, vinhetas de capítulos, banner 1280x720 e timestamps)
Geração: Motor gerador contínuo com múltiplos arquétipos e variações infinitas sem repetição.
"""

import os
import sys
import json
import time
import random
import asyncio
import argparse
import subprocess
from PIL import Image, ImageDraw, ImageFont

HISTORICO_FILE = "historico.json"

# ==========================================
# BIBLIOTECA DE CENAS VISUAIS DISPONÍVEIS
# ==========================================
ASSETS = {
    "porteira": "assets/cenas/cena_porteira_neblina.jpg",
    "velho": "assets/cenas/cena_velho_sertao.jpg",
    "cachorro": "assets/cenas/cena_cachorro_assustado.jpg",
    "estrada": "assets/cenas/cena_criatura_estrada.jpg",
    "criatura": "assets/cenas/cena_criatura_porteira_looming.jpg",
    "casarao": "assets/cenas/cena_casarao_abandonado.jpg",
    "pavor": "assets/cenas/cena_olhar_pavor.jpg",
    "fuga": "assets/cenas/cena_homem_fugindo.jpg"
}

# ==========================================
# BANCO DE DADOS DE ELEMENTOS PARA CAUSOS INÉDITOS
# ==========================================
PROTAGONISTAS = [
    ("Seu Tião Carroceiro", "um homem calejado pelo sertão que conhecia cada curva daquelas matas"),
    ("Compadre Bento", "um tropeiro antigo que nunca acreditou em lendas de assombração"),
    ("Nhô Silvério", "o morador mais velho do vilarejo, conhecido por seus causos de arrepiar"),
    ("Dona Djanira", "uma rezadeira respeitada que sempre sentia o peso das coisas ruins no ar"),
    ("O jovem Tonho", "um rapaz teimoso que zombava dos avisos dos mais velhos"),
    ("Seu Geraldo da Olaria", "um trabalhador solitário que voltava tarde da lida pesada"),
    ("Mestre Firmino", "antigo ferrador de cavalos que jurava ter visto coisas sem explicação"),
    ("Zezinho do Brejo", "um pescador que costumava varar a madrugada nas margens do rio")
]

LOCAIS = [
    ("na Curva da Gameleira", "onde diziam que almas penadas cruzavam a estrada nas noites sem lua"),
    ("perto da Porteira de Arame Velho", "na divisa da fazenda abandonada desde os tempos dos barões"),
    ("no Corredor dos Caboclos", "uma trilha estreita cercada por barrancos e árvores centenárias"),
    ("na Estrada do Casarão Velho", "onde ninguém ousava passar depois que o sino da capela batia as seis"),
    ("no Atalho da Mata Fechada", "um caminho esquecido onde o vento soprava com som de lamento"),
    ("na Garganta da Serra Escura", "um vale sombrio onde os animais empacavam e se recusavam a seguir")
]

AVISOS = [
    ("O velho do sertão sempre avisava na venda: nunca cruze a porteira se a neblina subir do chão.", "O VELHO SEMPRE AVISAVA", "NUNCA CRUZE A NOITE", "velho"),
    ("As palavras do sábio ancião ecoavam na memória: a noite não pertence aos vivos neste sertão.", "PALAVRAS DO ANCIÃO", "A NOITE NÃO É NOSSA", "velho"),
    ("O conselho do velho benzedor era claro: se escutar chamarem seu nome no escuro, não olhe para trás.", "O VELHO BENZEDOR AVISOU", "NUNCA OLHE PARA TRÁS", "velho"),
    ("O avô sempre repetia com voz firme: há coisas nesta serra que a luz do sol nunca testemunhou.", "O AVÔ SEMPRE REPETIA", "HÁ COISAS NA ESCURIDÃO", "velho")
]

SINAIS_CACHORRO = [
    ("Os cachorros do sítio começaram a uivar com um desespero que gelava até a alma.", "OS CACHORROS COMEÇARAM", "A UIVAR NO ESCURO", "cachorro"),
    ("Os cães de guarda se encolheram atrás do mourão, rosnando baixinho e tremendo de medo.", "OS CÃES SE ENCOLHERAM", "TREMENDO DE TERROR", "cachorro"),
    ("O latido furioso dos cães cortou a noite, mas logo virou um ganido fino de puro terror.", "O LATIDO DOS CÃES", "VIROU PURO TERROR", "cachorro"),
    ("A matilha inteira empacou na estrada de terra, com os pelos eriçados para o matagal.", "A MATILHA EMPACOU", "PELOS ERIÇADOS", "cachorro")
]

CLIMAX_CRIATURA = [
    ("Uma criatura colossal de mais de dois metros surgiu das sombras, com chifres retorcidos e olhos como brasas vivas.", "UMA FIGURA COLOSSAL", "OLHOS COMO BRASAS", "criatura"),
    ("Uma silhueta monstruosa de chapéu pontiagudo e corpo disforme se ergueu ao lado da cerca.", "SILHUETA MONSTRUOSA", "DE CHAPÉU NA CERCA", "criatura"),
    ("O ser das trevas deu um passo pesado para frente, revelando dentes afiados e garras que raspavam a madeira.", "O SER DAS TREVAS", "GARRAS NA MADEIRA", "criatura"),
    ("A entidade da porteira respirou fundo, soltando uma fumaça gélida com cheiro de terra molhada e enxofre.", "A ENTIDADE DA PORTEIRA", "FUMAÇA E ENXOFRE", "criatura")
]

# ==========================================
# ARQUÉTIPOS DE CAUSOS COMPLETOS (2 MINUTOS CADA)
# ==========================================
def gerar_causo_inedito(indice=1):
    protagonista, desc_prot = random.choice(PROTAGONISTAS)
    local, desc_local = random.choice(LOCAIS)
    aviso_texto, a_l1, a_l2, a_tag = random.choice(AVISOS)
    sinal_cao, c_l1, c_l2, c_tag = random.choice(SINAIS_CACHORRO)
    climax_texto, cl_l1, cl_l2, cl_tag = random.choice(CLIMAX_CRIATURA)
    
    variante = random.choice(["porteira", "casarao", "estrada", "mata"])
    
    cenas = [
        # Cena 1: Abertura e Clima
        {
            "texto": f"A noite descia pesada e gélida sobre a estrada de terra abandonada no sertão.",
            "visual_tag": "porteira",
            "img": ASSETS["porteira"],
            "l1": "A NOITE DESCIA PESADA",
            "c1": "yellow",
            "l2": "NA ESTRADA DO SERTÃO",
            "c2": "white",
            "zoom": "in"
        },
        # Cena 2: Personagem
        {
            "texto": f"Era quase meia-noite quando {protagonista}, {desc_prot}, resolveu voltar sozinho para casa.",
            "visual_tag": "velho",
            "img": ASSETS["velho"],
            "l1": "VOLTANDO SOZINHO",
            "c1": "white",
            "l2": "NA HORA ERRADA",
            "c2": "yellow",
            "zoom": "out"
        },
        # Cena 3: Aviso do Antigo
        {
            "texto": aviso_texto,
            "visual_tag": a_tag,
            "img": ASSETS[a_tag],
            "l1": a_l1,
            "c1": "yellow",
            "l2": a_l2,
            "c2": "white",
            "zoom": "in"
        },
        # Cena 4: Chegada ao Local Estranho
        {
            "texto": f"Ao se aproximar {local}, o ar pareceu congelar de repente e um silêncio mortal tomou conta da trilha.",
            "visual_tag": "estrada",
            "img": ASSETS["estrada"],
            "l1": "O AR CONGELOU",
            "c1": "white",
            "l2": "SILÊNCIO MORTAL",
            "c2": "yellow",
            "zoom": "out"
        },
        # Cena 5: Os Animais Reagem
        {
            "texto": sinal_cao,
            "visual_tag": c_tag,
            "img": ASSETS[c_tag],
            "l1": c_l1,
            "c1": "yellow",
            "l2": c_l2,
            "c2": "white",
            "zoom": "in"
        },
        # Cena 6: O Estalo na Mata
        {
            "texto": "Um estalo seco de galho quebrado ecoou bem no fundo da mata fechada, onde ninguém entrava.",
            "visual_tag": "porteira",
            "img": ASSETS["porteira"],
            "l1": "UM ESTALO SECO",
            "c1": "white",
            "l2": "NO MEIO DA MATA",
            "c2": "yellow",
            "zoom": "out"
        },
        # Cena 7: O Casarão / Ruínas
        {
            "texto": "Mais à frente, a silhueta em ruínas do casarão colonial despontou por entre a densa névoa da serra.",
            "visual_tag": "casarao",
            "img": ASSETS["casarao"],
            "l1": "O VELHO CASARÃO",
            "c1": "yellow",
            "l2": "SURGIU NA NEBLINA",
            "c2": "white",
            "zoom": "in"
        },
        # Cena 8: Janelas Vigiando
        {
            "texto": "As tábuas podres e as janelas quebradas pareciam olhos escuros vigiando cada passo do viajante.",
            "visual_tag": "casarao",
            "img": ASSETS["casarao"],
            "l1": "JANELAS VIGILANTES",
            "c1": "white",
            "l2": "VIGIANDO CADA PASSO",
            "c2": "yellow",
            "zoom": "out"
        },
        # Cena 9: O Rangido da Porteira
        {
            "texto": "Foi quando a corrente de ferro rangeu forte, e a porteira do pasto abriu devagar, sem vento algum.",
            "visual_tag": "porteira",
            "img": ASSETS["porteira"],
            "l1": "A PORTEIRA RANGEU",
            "c1": "yellow",
            "l2": "ABRINDO NO ESCURO",
            "c2": "white",
            "zoom": "in"
        },
        # Cena 10: Aparição da Criatura
        {
            "texto": climax_texto,
            "visual_tag": cl_tag,
            "img": ASSETS[cl_tag],
            "l1": cl_l1,
            "c1": "yellow",
            "l2": cl_l2,
            "c2": "white",
            "zoom": "out"
        },
        # Cena 11: Detalhe Aterrorizante
        {
            "texto": "A coisa não respirava, não piscava, e o cheiro nauseante de terra molhada tomou conta do ar.",
            "visual_tag": "criatura",
            "img": ASSETS["criatura"],
            "l1": "NÃO ERA DESTE MUNDO",
            "c1": "white",
            "l2": "CHEIRO DE SEPULTURA",
            "c2": "yellow",
            "zoom": "in"
        },
        # Cena 12: O Pavor do Homem
        {
            "texto": "O sangue do homem congelou nas veias, o suor frio escorreu pela testa e a voz sumiu da garganta.",
            "visual_tag": "pavor",
            "img": ASSETS["pavor"],
            "l1": "O SANGUE CONGELOU",
            "c1": "yellow",
            "l2": "VOZ SUMIU DO PEITO",
            "c2": "white",
            "zoom": "out"
        },
        # Cena 13: A Fuga Desesperada
        {
            "texto": "Sem olhar para trás, ele largou tudo e correu no escuro como se a própria morte o perseguisse.",
            "visual_tag": "fuga",
            "img": ASSETS["fuga"],
            "l1": "CORREU DESESPERADO",
            "c1": "white",
            "l2": "SEM OLHAR PARA TRÁS",
            "c2": "yellow",
            "zoom": "in"
        },
        # Cena 14: Os Passos Pesados
        {
            "texto": "A criatura deu passos lentos e estrondosos na terra batida, fazendo o chão tremer atrás dele.",
            "visual_tag": "estrada",
            "img": ASSETS["estrada"],
            "l1": "PASSOS NA ESTRADA",
            "c1": "yellow",
            "l2": "O CHÃO ESTREMECEU",
            "c2": "white",
            "zoom": "out"
        },
        # Cena 15: Conclusão e Alerta
        {
            "texto": "Dizem os mais velhos que aquela porteira nunca mais fechou... e quem cruza aquela estrada à noite, nunca mais é visto.",
            "visual_tag": "criatura",
            "img": ASSETS["criatura"],
            "l1": "QUEM PASSA À NOITE",
            "c1": "yellow",
            "l2": "NUNCA MAIS VOLTA",
            "c2": "white",
            "zoom": "in"
        }
    ]
    
    unique_id = f"causo_{int(time.time())}_{random.randint(100, 999)}_{indice}"
    titulos_virais = [
        f"A Coisa da Porteira Velha {local} #shorts #terror",
        f"O Casarão Assombrado {local} #shorts #terror #misterio",
        f"A Criatura do Sertão na Madrugada #shorts #terror",
        f"O Mistério da Porteira Fechada {local} #shorts #terror"
    ]
    
    titulo = random.choice(titulos_virais)
    thumb_titulo = random.choice(["NÃO ANDE SOZINHO", "A COISA NA PORTEIRA", "O VULTO DA ESTRADA", "FUJA ENQUANTO PODE"])
    thumb_sub = random.choice(["CAUSO REAL DE TERROR", "O QUE ELE VIU NO ESCURO", "AS VELAS NA NEBLINA", "NUNCA OLHE PARA TRÁS"])
    
    return {
        "id": unique_id,
        "titulo": titulo,
        "thumb_titulo": thumb_titulo,
        "thumb_sub": thumb_sub,
        "cenas": cenas
    }

# ==========================================
# GERENCIAMENTO DE HISTÓRICO
# ==========================================
def carregar_historico():
    if os.path.exists(HISTORICO_FILE):
        try:
            with open(HISTORICO_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return {"publicados": [str(x) for x in data], "longos": []}
                elif isinstance(data, dict):
                    data.setdefault("publicados", [])
                    data.setdefault("longos", [])
                    return data
        except Exception as e:
            print(f"Aviso ao ler historico: {e}")
    return {"publicados": [], "longos": []}

def salvar_historico(historico):
    try:
        with open(HISTORICO_FILE, "w", encoding="utf-8") as f:
            json.dump(historico, f, indent=2, ensure_ascii=False)
        print("Histórico salvo com sucesso no repositório!")
    except Exception as e:
        print(f"Erro ao salvar historico: {e}")

# ==========================================
# FONTES E TIPOGRAFIA
# ==========================================
def obter_fonte(tamanho):
    candidatos = [
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/liberation-sans/LiberationSans-Bold.ttf"
    ]
    for c in candidatos:
        if os.path.exists(c):
            try:
                return ImageFont.truetype(c, tamanho), c
            except Exception:
                pass
    return ImageFont.load_default(), None

# ==========================================
# THUMBNAIL VERTICAL (SHORTS: 720x1280)
# ==========================================
def gerar_thumbnail_short(historia, output_path="thumb_short.jpg"):
    print("Gerando Thumbnail Vertical Viral de Alto Impacto para Shorts...")
    img_base = ASSETS.get("criatura", "assets/cenas/cena_criatura_porteira_looming.jpg")
    im = Image.open(img_base).convert("RGB")
    im = im.resize((720, 1280), Image.Resampling.LANCZOS)
    
    draw = ImageDraw.Draw(im, "RGBA")
    font_title, _ = obter_fonte(56)
    font_sub, _ = obter_fonte(42)
    font_badge, _ = obter_fonte(28)
    
    # Caixa escura com gradiente semitransparente
    draw.rectangle([(20, 80), (700, 260)], fill=(0, 0, 0, 210))
    
    # Badge superior
    draw.rectangle([(240, 95), (480, 135)], fill=(255, 30, 30, 240))
    draw.text((360, 115), "CAUSO REAL", font=font_badge, fill=(255, 255, 255), anchor="mm")
    
    t1 = historia.get("thumb_titulo", "CUIDADO NA ESTRADA")
    t2 = historia.get("thumb_sub", "NÃO ANDE SOZINHO")
    
    draw.text((360, 175), t1, font=font_title, fill=(255, 220, 0), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0))
    draw.text((360, 230), t2, font=font_sub, fill=(255, 255, 255), anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))
    
    im.convert("RGB").save(output_path, "JPEG", quality=92)
    print(f"Thumbnail vertical salva: {output_path}")
    return output_path

# ==========================================
# THUMBNAIL HORIZONTAL / BANNER (VÍDEO LONGO: 1280x720)
# ==========================================
def gerar_thumbnail_longo(historias, output_path="thumb_longo.jpg"):
    print("Gerando Banner Horizontal 16:9 Viral para Vídeo Longo...")
    img_base = ASSETS.get("casarao", "assets/cenas/cena_casarao_abandonado.jpg")
    im = Image.open(img_base).convert("RGB")
    im = im.resize((1280, 720), Image.Resampling.LANCZOS)
    
    draw = ImageDraw.Draw(im, "RGBA")
    font_badge, _ = obter_fonte(30)
    font_title, _ = obter_fonte(54)
    font_sub, _ = obter_fonte(38)
    
    # Faixa lateral esquerda escura para texto legível
    draw.rectangle([(0, 0), (780, 720)], fill=(0, 0, 0, 190))
    
    # Selo Especial 8 Minutos
    draw.rectangle([(50, 110), (480, 165)], fill=(255, 200, 0, 240))
    draw.text((70, 120), "🔴 ESPECIAL 8 MINUTOS", font=font_badge, fill=(0, 0, 0))
    
    draw.text((50, 205), "4 CAUSOS REAIS", font=font_title, fill=(255, 40, 40), stroke_width=4, stroke_fill=(0, 0, 0))
    draw.text((50, 270), "DO SERTÃO PROFUNDO", font=font_title, fill=(255, 230, 0), stroke_width=4, stroke_fill=(0, 0, 0))
    draw.text((50, 360), "QUE NINGUÉM CONSEGUE", font=font_sub, fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
    draw.text((50, 410), "EXPLICAR ATÉ HOJE", font=font_sub, fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
    
    im.convert("RGB").save(output_path, "JPEG", quality=95)
    print(f"Banner horizontal 16:9 salvo: {output_path}")
    return output_path

# ==========================================
# ÁUDIO: SÍNTESE COM EDGE-TTS E CRONOMETRAGEM
# ==========================================
async def sintetizar_cenas_audio(cenas, temp_dir):
    import edge_tts
    os.makedirs(temp_dir, exist_ok=True)
    voice = "pt-BR-AntonioNeural"
    
    for i, c in enumerate(cenas):
        mp3_path = os.path.join(temp_dir, f"audio_{i}.mp3")
        comm = edge_tts.Communicate(c["texto"], voice, pitch="-4Hz", rate="-2%")
        await comm.save(mp3_path)
        
        cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", mp3_path]
        res = subprocess.run(cmd, capture_output=True, text=True)
        dur = float(res.stdout.strip()) + 0.30
        c["duracao"] = dur
        c["audio_path"] = mp3_path
        print(f"  Cena {i+1}/{len(cenas)} [{c.get('visual_tag')}]: {dur:.2f}s -> {c['texto'][:35]}...")

# ==========================================
# RENDERIZADOR DE SHORTS (VERTICAL 720x1280)
# ==========================================
def renderizar_video_short(historia, output_path="video_short.mp4"):
    temp_dir = "/tmp/render_short"
    os.makedirs(temp_dir, exist_ok=True)
    
    cenas = historia["cenas"]
    print(f"--- Sintetizando áudios do Short ({len(cenas)} cenas sincronizadas) ---")
    asyncio.run(sintetizar_cenas_audio(cenas, temp_dir))
    
    _, font_file = obter_fonte(44)
    if not font_file:
        font_file = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
        
    clip_files = []
    for i, c in enumerate(cenas):
        out_clip = os.path.join(temp_dir, f"clip_{i}.mp4")
        clip_files.append(out_clip)
        frames = int(c["duracao"] * 30)
        
        if c.get("zoom") == "in":
            zoom_expr = f"zoompan=z='min(zoom+0.0012,1.2)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=720x1280:fps=30"
        else:
            zoom_expr = f"zoompan=z='if(lte(zoom,1.0),1.2,max(1.0,zoom-0.0012))':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=720x1280:fps=30"
            
        l1 = c["l1"].replace(":", " - ").replace("'", "")
        l2 = c["l2"].replace(":", " - ").replace("'", "")
        c1 = c.get("c1", "yellow")
        c2 = c.get("c2", "white")
        
        filter_complex = (
            f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
            f"{zoom_expr},"
            f"drawtext=fontfile={font_file}:text='{l1}':fontcolor={c1}:fontsize=46:x=(w-text_w)/2:y=h-240:bordercolor=black:borderw=4,"
            f"drawtext=fontfile={font_file}:text='{l2}':fontcolor={c2}:fontsize=42:x=(w-text_w)/2:y=h-180:bordercolor=black:borderw=4[v]"
        )
        
        cmd = [
            "ffmpeg", "-y",
            "-loop", "1", "-t", str(c["duracao"]), "-i", c["img"],
            "-i", c["audio_path"],
            "-filter_complex", filter_complex,
            "-map", "[v]", "-map", "1:a",
            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k",
            "-shortest",
            out_clip
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            print(f"Erro ao renderizar clipe {i}:", res.stderr[-400:])
            sys.exit(1)
            
    concat_txt = os.path.join(temp_dir, "concat.txt")
    with open(concat_txt, "w") as f:
        for cl in clip_files:
            f.write(f"file '{cl}'\n")
            
    raw_concat = os.path.join(temp_dir, "raw_video.mp4")
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_txt, "-c", "copy", raw_concat], check=True)
    
    total_dur = sum(c["duracao"] for c in cenas)
    drone_path = os.path.join(temp_dir, "drone.aac")
    subprocess.run([
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", f"anoisesrc=d={total_dur}:c=pink:r=44100:a=0.025",
        "-f", "lavfi", "-i", f"sine=f=55:d={total_dur}",
        "-filter_complex", "[1:a]volume=0.06[s];[0:a][s]amix=inputs=2:duration=first,lowpass=f=400[aout]",
        "-map", "[aout]",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k",
        drone_path
    ], check=True)
    
    mix_cmd = [
        "ffmpeg", "-y",
        "-i", raw_concat,
        "-i", drone_path,
        "-filter_complex", "[0:a]volume=1.2[voice];[1:a]volume=0.35[bg];[voice][bg]amix=inputs=2:duration=first[aout]",
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k",
        output_path
    ]
    subprocess.run(mix_cmd, check=True)
    print(f"Short renderizado com sucesso: {output_path} (Duração: {total_dur:.1f}s)")
    return output_path, total_dur

# ==========================================
# RENDERIZADOR DE VÍDEO LONGO (HORIZONTAL 16:9 1920x1080)
# ==========================================
def renderizar_video_longo(quatro_historias, output_path="video_longo_8min.mp4"):
    temp_dir = "/tmp/render_longo"
    os.makedirs(temp_dir, exist_ok=True)
    
    _, font_file = obter_fonte(44)
    if not font_file:
        font_file = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
        
    all_clips = []
    capitulos_timestamps = []
    tempo_acumulado = 0.0
    
    # Vinheta Inicial Geral (6 segundos)
    intro_card = os.path.join(temp_dir, "card_intro.mp4")
    cmd_intro = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", "color=c=black:s=1920x1080:d=5.0:r=30",
        "-f", "lavfi", "-i", "sine=f=50:d=5.0",
        "-filter_complex", (
            f"[0:v]drawtext=fontfile={font_file}:text='ESPECIAL NOTURNO':fontcolor=red:fontsize=64:x=(w-text_w)/2:y=h/2-60:bordercolor=black:borderw=4,"
            f"drawtext=fontfile={font_file}:text='4 CAUSOS REAIS DE TERROR NO SERTÃO':fontcolor=yellow:fontsize=48:x=(w-text_w)/2:y=h/2+25:bordercolor=black:borderw=3[v];"
            "[1:a]volume=0.25,lowpass=f=250[a]"
        ),
        "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k",
        intro_card
    ]
    subprocess.run(cmd_intro, check=True)
    all_clips.append(intro_card)
    capitulos_timestamps.append((0.0, "Introdução: Os Mistérios do Sertão"))
    tempo_acumulado += 5.0
    
    for idx, historia in enumerate(quatro_historias):
        num_causo = idx + 1
        titulo_causo = historia["titulo"].split(":")[0].replace("O Mistério", "Causo").replace("#shorts", "").strip()
        print(f"\n--- Renderizando Causo {num_causo}/4: {titulo_causo} ---")
        
        # 1. Cartão Intertítulo do Capítulo (4 segundos)
        card_file = os.path.join(temp_dir, f"card_causo_{num_causo}.mp4")
        t_sub = historia.get("thumb_titulo", f"CAUSO {num_causo}")
        cmd_card = [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", "color=c=black:s=1920x1080:d=4.0:r=30",
            "-f", "lavfi", "-i", "sine=f=45:d=4.0",
            "-filter_complex", (
                f"[0:v]drawtext=fontfile={font_file}:text='CAUSO {num_causo}':fontcolor=red:fontsize=62:x=(w-text_w)/2:y=h/2-60:bordercolor=black:borderw=4,"
                f"drawtext=fontfile={font_file}:text='{t_sub}':fontcolor=white:fontsize=46:x=(w-text_w)/2:y=h/2+25:bordercolor=black:borderw=3[v];"
                "[1:a]volume=0.25,lowpass=f=220[a]"
            ),
            "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k",
            card_file
        ]
        subprocess.run(cmd_card, check=True)
        all_clips.append(card_file)
        
        # Registra timestamp do capítulo para descrição do YouTube
        capitulos_timestamps.append((tempo_acumulado, f"Causo {num_causo}: {t_sub}"))
        tempo_acumulado += 4.0
        
        # 2. Áudios das cenas
        cenas = historia["cenas"]
        dir_audio = os.path.join(temp_dir, f"audio_causo_{num_causo}")
        asyncio.run(sintetizar_cenas_audio(cenas, dir_audio))
        
        # 3. Renderiza cada cena em 16:9 widescreen com legendas na base
        for ci, c in enumerate(cenas):
            out_clip = os.path.join(temp_dir, f"c{num_causo}_scene_{ci}.mp4")
            all_clips.append(out_clip)
            frames = int(c["duracao"] * 30)
            
            if c.get("zoom") == "in":
                zoom_expr = f"zoompan=z='min(zoom+0.0008,1.15)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1920x1080:fps=30"
            else:
                zoom_expr = f"zoompan=z='if(lte(zoom,1.0),1.15,max(1.0,zoom-0.0008))':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1920x1080:fps=30"
                
            l1 = c["l1"].replace(":", " - ").replace("'", "")
            l2 = c["l2"].replace(":", " - ").replace("'", "")
            c1 = c.get("c1", "yellow")
            c2 = c.get("c2", "white")
            
            filter_complex = (
                f"[0:v]scale=2160:1215:force_original_aspect_ratio=increase,crop=2160:1215,"
                f"{zoom_expr},"
                f"drawtext=fontfile={font_file}:text='{l1}':fontcolor={c1}:fontsize=48:x=(w-text_w)/2:y=h-150:bordercolor=black:borderw=4,"
                f"drawtext=fontfile={font_file}:text='{l2}':fontcolor={c2}:fontsize=42:x=(w-text_w)/2:y=h-90:bordercolor=black:borderw=4[v]"
            )
            
            cmd_scene = [
                "ffmpeg", "-y",
                "-loop", "1", "-t", str(c["duracao"]), "-i", c["img"],
                "-i", c["audio_path"],
                "-filter_complex", filter_complex,
                "-map", "[v]", "-map", "1:a",
                "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k",
                "-shortest",
                out_clip
            ]
            res = subprocess.run(cmd_scene, capture_output=True, text=True)
            if res.returncode != 0:
                print(f"Erro em cena {ci} do causo {num_causo}:", res.stderr[-300:])
                sys.exit(1)
            tempo_acumulado += c["duracao"]
            
    # Concatenação final
    concat_txt = os.path.join(temp_dir, "concat_long.txt")
    with open(concat_txt, "w") as f:
        for cl in all_clips:
            f.write(f"file '{cl}'\n")
            
    raw_long = os.path.join(temp_dir, "raw_long_video.mp4")
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_txt, "-c", "copy", raw_long], check=True)
    
    # Trilha contínua de suspense sombrio
    drone_path = os.path.join(temp_dir, "drone_long.aac")
    subprocess.run([
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", f"anoisesrc=d={tempo_acumulado}:c=pink:r=44100:a=0.025",
        "-f", "lavfi", "-i", f"sine=f=52:d={tempo_acumulado}",
        "-filter_complex", "[1:a]volume=0.06[s];[0:a][s]amix=inputs=2:duration=first,lowpass=f=400[aout]",
        "-map", "[aout]",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k",
        drone_path
    ], check=True)
    
    mix_cmd = [
        "ffmpeg", "-y",
        "-i", raw_long,
        "-i", drone_path,
        "-filter_complex", "[0:a]volume=1.2[voice];[1:a]volume=0.30[bg];[voice][bg]amix=inputs=2:duration=first[aout]",
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k",
        output_path
    ]
    subprocess.run(mix_cmd, check=True)
    print(f"\nVídeo Longo de 8 Minutos Finalizado com Sucesso: {output_path}")
    print(f"Duração Total: {tempo_acumulado/60:.2f} minutos ({tempo_acumulado:.1f}s)")
    return output_path, tempo_acumulado, capitulos_timestamps

# ==========================================
# UPLOAD NO YOUTUBE (DATA API V3)
# ==========================================
def upload_youtube(video_path, thumb_path, titulo, descricao, tags, is_short=True):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    
    client_id = os.environ.get("YOUTUBE_CLIENT_ID")
    client_secret = os.environ.get("YOUTUBE_CLIENT_SECRET")
    refresh_token = os.environ.get("YOUTUBE_REFRESH_TOKEN")
    
    if not (client_id and client_secret and refresh_token):
        print("ERRO: Credenciais do YouTube ausentes (CLIENT_ID, CLIENT_SECRET, REFRESH_TOKEN)!")
        sys.exit(1)
        
    creds = Credentials(
        None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret
    )
    
    youtube = build("youtube", "v3", credentials=creds)
    
    # Sanitiza título para respeitar limite estrito de 100 caracteres do YouTube
    clean_title = titulo.replace("<", "").replace(">", "").strip()
    if len(clean_title) > 95:
        clean_title = clean_title[:90].rsplit(" ", 1)[0]
        if is_short and "#shorts" not in clean_title.lower():
            clean_title += " #shorts"
    if len(clean_title) > 100:
        clean_title = clean_title[:95]

    body = {
        "snippet": {
            "title": clean_title,
            "description": descricao,
            "tags": tags,
            "categoryId": "24"
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False
        }
    }
    
    print(f"Iniciando upload para o YouTube: {titulo}")
    media = MediaFileUpload(video_path, chunksize=-1, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = request.execute()
    
    video_id = response.get("id")
    url_final = f"https://youtube.com/shorts/{video_id}" if is_short else f"https://youtube.com/watch?v={video_id}"
    print(f"Sucesso absoluto! Vídeo postado no YouTube: {url_final}")
    
    # Envio da Thumbnail
    if os.path.exists(thumb_path):
        try:
            print("Aplicando thumbnail personalizada...")
            media_thumb = MediaFileUpload(thumb_path, mimetype="image/jpeg")
            youtube.thumbnails().set(videoId=video_id, media_body=media_thumb).execute()
            print("Thumbnail personalizada aplicada com sucesso!")
        except Exception as e:
            print(f"Aviso ao enviar thumbnail: {e}")
            
    return video_id, url_final

# ==========================================
# FLUXO PRINCIPAL
# ==========================================
def main():
    parser = argparse.ArgumentParser(description="Publicador Diário de Terror Rural")
    parser.add_argument("--type", default="short", choices=["short", "long"], help="Tipo de vídeo a gerar: short ou long")
    args = parser.parse_args()
    
    historico = carregar_historico()
    
    if args.type == "short":
        print("==================================================")
        print("INICIANDO PRODUÇÃO DE SHORT DIÁRIO (2 MINUTOS)")
        print("==================================================")
        historia = gerar_causo_inedito()
        print(f"Causo Inédito Gerado: {historia['titulo']}")
        
        video_out = "short_rural_final.mp4"
        thumb_out = "thumb_short_final.jpg"
        
        gerar_thumbnail_short(historia, thumb_out)
        _, dur = renderizar_video_short(historia, video_out)
        
        titulo = historia["titulo"]
        sinopse = historia["cenas"][0]["texto"]
        descricao = (
            f"{titulo}\n\n"
            f"Causo Rural de Mistério e Terror no Sertão:\n"
            f"\"{sinopse}\"\n\n"
            f"Assista com fones de ouvido para sentir a atmosfera completa.\n"
            f"Deixe nos comentários: você já passou por algo parecido na estrada?\n\n"
            f"#shorts #terror #causos #lendasurbanas #misterio #assombrado #historiasdeterror #terrorrural"
        )
        tags = ["shorts", "terror", "causos", "lendas urbanas", "mistério", "histórias de terror", "assombração", "terror rural"]
        
        vid_id, url_final = upload_youtube(video_out, thumb_out, titulo, descricao, tags, is_short=True)
        historico.setdefault("publicados", []).append(historia["id"])
        salvar_historico(historico)
        print(f"\nFinalizado com Sucesso: {url_final}")
        
    elif args.type == "long":
        print("==================================================")
        print("INICIANDO PRODUÇÃO DE VÍDEO LONGO (8 MINUTOS)")
        print("==================================================")
        quatro_historias = [gerar_causo_inedito(i+1) for i in range(4)]
        print(f"4 Causos Inéditos Gerados para a Compilação:")
        for idx, h in enumerate(quatro_historias):
            print(f"  {idx+1}. {h['titulo']}")
            
        video_out = "video_longo_8min_final.mp4"
        thumb_out = "banner_longo_final.jpg"
        
        gerar_thumbnail_longo(quatro_historias, thumb_out)
        _, dur_total, caps = renderizar_video_longo(quatro_historias, video_out)
        
        # Formatação dos capítulos para a descrição do YouTube
        caps_str = ""
        for seg, nome in caps:
            m = int(seg // 60)
            s = int(seg % 60)
            caps_str += f"{m:02d}:{s:02d} - {nome}\n"
            
        titulo_longo = f"4 CAUSOS REAIS DE TERROR NO SERTÃO QUE NUNCA FORAM EXPLICADOS | Especial Noturno Completo"
        descricao_longo = (
            f"{titulo_longo}\n\n"
            f"Quatro causos aterrorizantes contados por quem viveu e sobreviveu aos mistérios mais sombrios do sertão brasileiro. "
            f"Lendas de porteiras que se abrem sozinhas, casarões esquecidos e criaturas que espreitam na escuridão da mata.\n\n"
            f"⏳ CAPÍTULOS DO VÍDEO:\n"
            f"{caps_str}\n"
            f"🔔 Inscreva-se no canal para não perder os causos diários!\n"
            f"💬 Qual dos 4 causos você achou mais perturbador? Deixe nos comentários abaixo.\n\n"
            f"#terror #causos #historiasdeterror #sobrenatural #misterio #filmedeterror #lendasurbanas #assombracao #terrorrural #especialterror"
        )
        tags_longo = [
            "terror", "causos", "histórias de terror", "sobrenatural", "mistério", "filme de terror",
            "lendas urbanas", "assombração", "terror rural", "causos do sertão", "abrakdabra",
            "relatos de terror", "histórias reais de terror", "causos de fazenda", "fantasmas"
        ]
        
        vid_id, url_final = upload_youtube(video_out, thumb_out, titulo_longo, descricao_longo, tags_longo, is_short=False)
        for h in quatro_historias:
            historico.setdefault("longos", []).append(h["id"])
        salvar_historico(historico)
        print(f"\nVídeo Longo Publicado com Sucesso: {url_final}")

if __name__ == "__main__":
    main()
