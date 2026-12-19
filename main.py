#!/usr/bin/env python3
"""
Robô Automatizado de Humor & Memes (Kwai -> YouTube Shorts)
Monitora perfil do Kwai, baixa vídeos novos, edita preservando 100% da graça,
gera títulos chamativos, tags virais e publica no YouTube como Shorts.
"""

import os
import sys
import json
import re
import html as html_lib
import random
import argparse
import subprocess
import urllib.request
from datetime import datetime
import curadoria_ia
import seguranca_ia
import narracao_ia

HISTORICO_ARQUIVO = "historico.json"
YOUTUBE_PRIVACY_STATUS = os.getenv("YOUTUBE_PRIVACY_STATUS", "public")
KWAI_USER_PADRAO = "nandoluquinhaoficial"
JANELA_NOVOS_HORAS = 12  # vídeo "novo" = postado no Kwai nas últimas 12h
LIMITE_POSTS_DIA = 3  # no máximo 3 Shorts por dia, sem rajada
INTERVALO_MIN_HORAS = 3  # espera pelo menos 3h entre um Short e outro
KWAI_PERFIS_POOL = ["nandoluquinhaoficial"]  # só a 2ª conta; o rapaz rindo (meme da 1ª) vai em cima  # só os perfis do dono: não pegar vídeos de outras contas

# ==========================================
# GESTÃO DE HISTÓRICO
# ==========================================
def carregar_historico():
    if os.path.exists(HISTORICO_ARQUIVO):
        try:
            with open(HISTORICO_ARQUIVO, "r", encoding="utf-8") as f:
                dados = json.load(f)
                if isinstance(dados, dict):
                    return dados
        except Exception as e:
            print(f"Aviso ao ler histórico: {e}")
    return {"postados_kwai": [], "uploads_youtube": []}

def salvar_historico(historico):
    try:
        with open(HISTORICO_ARQUIVO, "w", encoding="utf-8") as f:
            json.dump(historico, f, indent=2, ensure_ascii=False)
        print("Histórico atualizado com sucesso.")
    except Exception as e:
        print(f"Erro ao salvar histórico: {e}")

# ==========================================
# MONITORAMENTO E EXTRAÇÃO DO KWAI
# ==========================================
def extrair_videos_kwai(username=KWAI_USER_PADRAO):
    clean_user = username.lstrip("@").strip()
    url = f"https://m.kwai.com/user/@{clean_user}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "pt-BR,pt;q=0.9",
    }
    
    print(f"Consultando perfil do Kwai: @{clean_user} ({url})...")
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
    except Exception as e:
        print(f"Erro ao acessar página web do Kwai: {e}")
        return []

    idx = html.find("window.__NUXT__=")
    if idx == -1:
        print("Aviso: window.__NUXT__ não encontrado diretamente no HTML.")
        return []

    end_idx = html.find("</script>", idx)
    script_content = html[idx:end_idx]

    temp_file = "/tmp/kwai_eval.js"
    with open(temp_file, "w", encoding="utf-8") as f_tmp:
        f_tmp.write("global.window = {};\n")
        f_tmp.write(script_content)
        f_tmp.write("\nprocess.stdout.write(JSON.stringify(window.__NUXT__));\n")
    try:
        proc = subprocess.run(
            ["node", temp_file],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=20,
            check=True
        )
        data = json.loads(proc.stdout)
    except Exception as e:
        print(f"Erro ao avaliar estrutura do Kwai via Node.js: {e}")
        return []
    finally:
        if os.path.exists(temp_file):
            try:
                os.remove(temp_file)
            except Exception:
                pass

    videos = []
    def buscar_videos_recursivo(obj):
        if isinstance(obj, dict):
            if "photo_id" in obj and "main_mv_urls" in obj and obj.get("main_mv_urls"):
                videos.append(obj)
            for v in obj.values():
                buscar_videos_recursivo(v)
        elif isinstance(obj, list):
            for item in obj:
                buscar_videos_recursivo(item)

    buscar_videos_recursivo(data)
    print(f"Encontrados {len(videos)} vídeos disponíveis no perfil @{clean_user}.")
    return videos

# ==========================================
# DOWNLOAD E PROCESSAMENTO DE VÍDEO
# ==========================================
def baixar_video_kwai(video_obj, output_path="video_kwai_raw.mp4"):
    urls = video_obj.get("main_mv_urls", [])
    if not urls:
        raise ValueError("O vídeo selecionado não possui URLs de streaming válidas.")
        
    for u_obj in urls:
        video_url = u_obj.get("url") if isinstance(u_obj, dict) else u_obj
        if not video_url:
            continue
        try:
            print(f"Baixando vídeo direto da CDN do Kwai...")
            req = urllib.request.Request(video_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=40) as resp:
                with open(output_path, "wb") as f:
                    while chunk := resp.read(1024 * 64):
                        f.write(chunk)
                        
            if os.path.exists(output_path) and os.path.getsize(output_path) > 10000:
                tam_mb = os.path.getsize(output_path) / (1024 * 1024)
                print(f"Download concluído: {output_path} ({tam_mb:.2f} MB)")
                return output_path
        except Exception as e:
            print(f"Tentativa de download falhou ({e}), tentando próxima rota...")
            continue
            
    raise RuntimeError("Não foi possível baixar o vídeo em nenhuma das rotas disponíveis.")


def obter_duracao_video(video_path):
    try:
        cmd = [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            video_path
        ]
        out = subprocess.check_output(cmd).decode().strip()
        return float(out)
    except Exception:
        return 15.0

def gerar_narracao_abertura(subtitulo="", caption="", output_path="/tmp/narracao_abertura.mp3"):
    """Gera narração em áudio neural com voz brasileira expressiva interagindo com a piada."""
    import edge_tts
    import asyncio

    frases_virais = [
        "Olha o que aconteceu nesse vídeo, você não vai acreditar!",
        "Se liga no que rolou aqui, espera só até o final pra ver!",
        "Presta muita atenção nisso, eu quase passei mal de rir!",
        "O brasileiro não tem limites, olha só o que aconteceu!",
        "Eu não tava esperando por esse final, assiste até o fim!",
        "Mano do céu, tente não rir com esse vídeo!",
        "Olha só pra você ver o que aconteceu, socorro!"
    ]

    clean_sub = subtitulo.strip().rstrip(".!")
    if clean_sub and len(clean_sub) > 6:
        texto = f"Se liga só: {clean_sub}! Assiste até o final!"
    else:
        texto = random.choice(frases_virais)

    print(f"Gerando narracao contextual neural: {texto}")
    async def _falar():
        comm = edge_tts.Communicate(texto, "pt-BR-AntonioNeural")
        await comm.save(output_path)

    try:
        asyncio.run(_falar())
        if os.path.exists(output_path) and os.path.getsize(output_path) > 1000:
            return output_path
    except Exception as e:
        print(f"Aviso na geracao de audio TTS: {e}")
    return None

def preparar_faixa_topo_reacao(duracao_total, reacao_path="assets/reacao_rindo.mp4", out_path="/tmp/topo_reacao.mp4"):
    """
    Cria a faixa superior do Shorts COM VÍDEO E ÁUDIO TOTALMENTE SINCRONIZADOS:
    - O rapaz fica totalmente parado no início, atento e focado, com áudio em silêncio.
    - No clímax final (últimos segundos da piada), ele solta o famoso 'Ôôôô...' e cai na risada com VOLUME ALTO e nítido.
    """
    # Trecho da reação: 0.7s (início do 'Ôôôô') até 7.8s (fim da risada da bancada).
    # A risada da bancada começa por volta de 3.8s, então o trecho sempre termina no fim
    # do arquivo para que a risada apareça inteira e centralizada no clímax da piada.
    REACAO_FIM = 7.8
    REACAO_INICIO_MIN = 0.7
    trecho_max = REACAO_FIM - REACAO_INICIO_MIN
    # Risada SÓ no finalzinho: no máximo 3s (ou 25% do vídeo), sem falar por cima da piada
    t_laugh_duration = min(3.0, max(1.5, duracao_total * 0.25))
    t_laugh_duration = min(t_laugh_duration, max(1.0, duracao_total - 1.0))
    t_still_duration = max(0.5, duracao_total - t_laugh_duration)
    t_laugh_start = max(REACAO_INICIO_MIN, REACAO_FIM - t_laugh_duration)

    # Frame parado com o rapaz prestando atenção olhando reto pra frente (segundo 00:00:00.0)
    still_img = "/tmp/reacao_still.png"
    subprocess.run(
        ["ffmpeg", "-y", "-ss", "00:00:00.0", "-i", reacao_path, "-vframes", "1", still_img],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True
    )

    # Gera topo com video requadrado E audio perfeitamente alinhado (silencio no inicio + risada alta no final)
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-t", str(t_still_duration), "-i", still_img,
        "-ss", f"{t_laugh_start:.2f}", "-t", str(t_laugh_duration), "-i", reacao_path,
        "-f", "lavfi", "-t", str(t_still_duration), "-i", "anullsrc=r=44100:cl=stereo",
        "-filter_complex",
        "[0:v]fps=30,crop=iw:ih*0.88:0:0,hflip,scale=720:570:force_original_aspect_ratio=increase,crop=720:570,setsar=1,format=yuv420p[v0];"
        "[1:v]fps=30,crop=iw:ih*0.88:0:0,hflip,scale=720:570:force_original_aspect_ratio=increase,crop=720:570,setsar=1,format=yuv420p[v1];"
        "[v0][v1]concat=n=2:v=1:a=0[v];"
        "[2:a][1:a]concat=n=2:v=0:a=1[a]",
        "-map", "[v]",
        "-map", "[a]",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "22",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        out_path
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    return out_path

def detectar_linha_divisoria(video_path):
    """
    Detecta automaticamente a linha onde termina o meme de cima do Kwai
    e comeca o video engracado de baixo, para requadrar com precisao.
    """
    try:
        from PIL import Image
        import numpy as np

        cmd_probe = [
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=width,height", "-of", "csv=p=0", video_path
        ]
        out_probe = subprocess.check_output(cmd_probe).decode().strip()
        w_in, h_in = map(int, out_probe.split(","))

        f_path = "/tmp/div_detect_frame.jpg"
        subprocess.run(
            ["ffmpeg", "-y", "-ss", "00:00:03", "-i", video_path, "-vframes", "1", f_path],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        if not os.path.exists(f_path):
            return int(h_in * 0.5)

        arr = np.array(Image.open(f_path))
        h, w, _ = arr.shape
        min_y = int(h * 0.22)
        max_y = int(h * 0.78)

        diffs = np.abs(arr[min_y+1:max_y+1, :, :].astype(float) - arr[min_y:max_y, :, :].astype(float)).mean(axis=(1, 2))
        best_idx = int(np.argmax(diffs))
        best_val = float(diffs[best_idx])
        split_y = min_y + best_idx

        if best_val > 14.0:
            print(f"Linha divisoria nitida detectada em y={split_y} (forca={best_val:.2f}) de altura {h}")
            return split_y
        else:
            print(f"Nenhuma divisao de meme detectada (forca={best_val:.2f} <= 14.0). Usando cena inteira.")
            return None
    except Exception as e:
        print(f"Aviso na deteccao de divisao: {e}. Mantendo video inteiro.")
        return None


def criar_faixa_branca_viral(texto, out_path="/tmp/banner_overlay.png", width=720, height=210):
    """Faixa no estilo do Short que mais viralizou no canal (Homem de Ferro com dengue, 336 mil):
    fundo BRANCO, comentário em primeira pessoa em PRETO e negrito, frase normal (não caixa alta),
    até 2 linhas, e 3 emojis de risada embaixo. Ex.: 'Eu no lugar dele já tinha caído fora desse evento.'"""
    from PIL import Image, ImageDraw, ImageFont
    import textwrap
    texto = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]", "", html_lib.unescape(texto or "")).strip()
    texto = " ".join(texto.split()) or "Olha isso"
    if texto.isupper():
        texto = texto.capitalize()
    texto = texto[0].upper() + texto[1:]
    if texto[-1] not in ".!?":
        texto += "."
    img = Image.new("RGBA", (width, height), (255, 255, 255, 255))
    draw = ImageDraw.Draw(img)
    font_path = None
    for fp in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
               "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
               "/usr/share/fonts/truetype/DejaVuSans-Bold.ttf"]:
        if os.path.exists(fp):
            font_path = fp
            break
    emoji = None
    for ep in ["assets/emoji_gargalhando.png", "assets/emoji_rindo.png"]:
        if os.path.exists(ep):
            try:
                emoji = Image.open(ep).convert("RGBA").resize((50, 50), Image.Resampling.LANCZOS)
                break
            except Exception:
                pass
    area_w = width - 40
    alt_emoji = 58 if emoji else 0
    for tam in [44, 40, 37, 34, 31, 28, 25]:
        font = ImageFont.truetype(font_path, tam) if font_path else ImageFont.load_default()
        ok = False
        for larg in range(40, 10, -1):
            linhas = textwrap.wrap(texto, width=larg)
            if len(linhas) <= 2 and all(draw.textbbox((0, 0), l, font=font)[2] <= area_w for l in linhas):
                ok = True
                break
        alt_linha = draw.textbbox((0, 0), "ÁGJ", font=font)[3]
        if ok and len(linhas) * (alt_linha + 6) + alt_emoji <= height - 16:
            break
    alt_linha = draw.textbbox((0, 0), "ÁGJ", font=font)[3]
    total_h = len(linhas[:2]) * (alt_linha + 6) + alt_emoji
    y = (height - total_h) // 2
    for l in linhas[:2]:
        w = draw.textbbox((0, 0), l, font=font)[2]
        draw.text(((width - w) // 2, y), l, font=font, fill=(0, 0, 0, 255))
        y += alt_linha + 6
    if emoji:
        x0 = (width - 3 * 54) // 2
        for i in range(3):
            img.paste(emoji, (x0 + i * 54, y + 2), emoji)
    img.save(out_path)
    return out_path


def criar_faixa_central(texto_principal, subtitulo="", out_path="/tmp/banner_overlay.png", width=720, height=110):
    """
    Faixa no MESMO PADRÃO dos Shorts que viralizaram no canal:
    fundo VERMELHO sólido, frase curta em BRANCO e negrito (até 2 linhas),
    emojis de risada nas laterais. Sem subtítulo, só a frase da cena.
    """
    from PIL import Image, ImageDraw, ImageFont
    import textwrap
    texto = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]", "", html_lib.unescape(texto_principal or "")).strip().upper()
    if not texto:
        texto = "OLHA ISSO"

    img = Image.new("RGBA", (width, height), (200, 16, 24, 255))
    draw = ImageDraw.Draw(img)

    font_path = None
    for fp in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
               "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
               "/usr/share/fonts/truetype/DejaVuSans-Bold.ttf"]:
        if os.path.exists(fp):
            font_path = fp
            break

    emojis = []
    for ep in ["assets/emoji_gargalhando.png", "assets/emoji_rindo.png"]:
        if os.path.exists(ep):
            try:
                emojis.append(Image.open(ep).convert("RGBA").resize((48, 48), Image.Resampling.LANCZOS))
            except Exception:
                pass
    margem = 80 if emojis else 20
    area_w = width - 2 * margem

    # Ajusta o tamanho da fonte para caber em até 2 linhas
    for tam in [38, 34, 30, 27, 24, 21]:
        font = ImageFont.truetype(font_path, tam) if font_path else ImageFont.load_default()
        for larg in range(30, 8, -1):
            linhas = textwrap.wrap(texto, width=larg)
            if len(linhas) <= 2 and all(draw.textbbox((0, 0), l, font=font)[2] <= area_w for l in linhas):
                break
        else:
            continue
        alt_linha = draw.textbbox((0, 0), "ÁGJ", font=font)[3]
        if len(linhas) * alt_linha + (len(linhas) - 1) * 6 <= height - 12:
            break

    alt_linha = draw.textbbox((0, 0), "ÁGJ", font=font)[3]
    total_h = len(linhas) * alt_linha + (len(linhas) - 1) * 6
    y = (height - total_h) // 2
    for l in linhas[:2]:
        w = draw.textbbox((0, 0), l, font=font)[2]
        draw.text(((width - w) // 2, y), l, font=font, fill=(255, 255, 255, 255),
                  stroke_width=2, stroke_fill=(90, 0, 0, 255))
        y += alt_linha + 6

    if emojis:
        img.paste(emojis[0], (18, (height - 48) // 2), emojis[0])
        img.paste(emojis[-1], (width - 66, (height - 48) // 2), emojis[-1])

    img.save(out_path)
    return out_path

def detectar_crop_sem_bordas(video_path):
    """
    Detecta automaticamente se o meme baixado veio com moldura branca (ou preta) em volta,
    comum em reposts com titulos no topo e laterais em branco.
    Retorna a string de crop para eliminar as bordas e preencher a tela com a cena real da piada.
    """
    try:
        from PIL import Image
        import numpy as np

        cmd_probe = [
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=width,height,duration", "-of", "csv=p=0", video_path
        ]
        out = subprocess.check_output(cmd_probe).decode().strip().split(",")
        w_in, h_in = int(out[0]), int(out[1])
        dur = float(out[2]) if len(out) > 2 and out[2] else 10.0

        sample_times = [dur * frac for frac in [0.15, 0.35, 0.55, 0.75, 0.90]]
        frames = []
        for i, t in enumerate(sample_times):
            fpath = f"/tmp/crop_detect_{i}.jpg"
            subprocess.run(["ffmpeg", "-y", "-ss", str(t), "-i", video_path, "-vframes", "1", fpath],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if os.path.exists(fpath):
                try:
                    im = Image.open(fpath)
                    frames.append(np.array(im))
                except Exception:
                    pass

        if len(frames) < 2:
            return None

        stack = np.stack(frames, axis=0)
        H, W = stack.shape[1], stack.shape[2]

        # Bordas brancas estaticas (R, G, B > 215)
        is_white = (stack > 215).all(axis=-1)
        # Bordas pretas estaticas (R, G, B < 25)
        is_black = (stack < 25).all(axis=-1)

        row_is_white = (is_white.mean(axis=2) > 0.80).all(axis=0)
        row_is_black = (is_black.mean(axis=2) > 0.80).all(axis=0)
        col_is_white = (is_white.mean(axis=1) > 0.80).all(axis=0)
        col_is_black = (is_black.mean(axis=1) > 0.80).all(axis=0)

        row_border = row_is_white | row_is_black
        col_border = col_is_white | col_is_black

        content_rows = np.where(~row_border)[0]
        content_cols = np.where(~col_border)[0]

        if len(content_rows) == 0 or len(content_cols) == 0:
            return None

        y_min, y_max = int(content_rows[0]), int(content_rows[-1])
        x_min, x_max = int(content_cols[0]), int(content_cols[-1])

        # Se houver moldura relevante (pelo menos 3% removido de algum dos lados)
        if (x_min > W * 0.03 or (W - 1 - x_max) > W * 0.03 or 
            y_min > H * 0.03 or (H - 1 - y_max) > H * 0.03):
            crop_w = x_max - x_min + 1
            crop_h = y_max - y_min + 1
            crop_w = (crop_w // 2) * 2
            crop_h = (crop_h // 2) * 2
            x_min = (x_min // 2) * 2
            y_min = (y_min // 2) * 2
            print(f">> Moldura detectada no video (x={x_min}..{x_max}, y={y_min}..{y_max}). Cortando moldura para ampliar a cena.")
            return f"crop={crop_w}:{crop_h}:{x_min}:{y_min}"
        return None
    except Exception as e:
        print(f"Aviso na deteccao de molduras: {e}")
        return None


def recortar_somente_piada(video_path, reacao_path="assets/reacao_rindo.mp4", out_path="/tmp/kwai_piada_recortada.mp4", out_reacao="/tmp/kwai_reacao_original.mp4"):
    """
    Os videos do Kwai vem divididos: o rapaz reagindo de um lado e o video engracado do outro.
    Acha a linha divisoria (conferindo varios quadros), descobre qual lado e o rapaz
    comparando com o video de reacao do robo e recorta SO o video engracado.
    Tambem recorta o lado do rapaz rindo, para usar no topo sincronizado com a piada.
    Retorna (video_engracado, reacao_original_ou_None).
    """
    try:
        from PIL import Image
        import numpy as np

        out = subprocess.check_output([
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=width,height,duration", "-of", "csv=p=0", video_path
        ]).decode().strip().split(",")
        W, H = int(out[0]), int(out[1])
        dur = float(out[2]) if len(out) > 2 and out[2] not in ("", "N/A") else obter_duracao_video(video_path)

        def ler_quadros(path, tempos, prefixo):
            quadros = []
            for i, t in enumerate(tempos):
                fpath = f"/tmp/{prefixo}_{i}.jpg"
                subprocess.run(["ffmpeg", "-y", "-ss", f"{t:.2f}", "-i", path, "-vframes", "1", fpath],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                if os.path.exists(fpath):
                    try:
                        quadros.append(Image.open(fpath).convert("RGB"))
                    except Exception:
                        pass
            return quadros

        quadros = ler_quadros(video_path, [dur * f for f in (0.12, 0.3, 0.5, 0.7, 0.88)], "piada_div")
        if len(quadros) < 3:
            return video_path, None

        # 0. Layout com faixa de texto vermelha no meio (ex.: @nandoluquinhaoficial):
        #    corta tudo de cima (rapaz reagindo + faixa) e deixa SO o video engracado de baixo.
        faixa_fim = None
        fins = []
        for im in quadros:
            a = np.asarray(im.resize((W, H))).astype(int)
            verm = ((a[:, :, 0] > 160) & (a[:, :, 1] < 70) & (a[:, :, 2] < 70)).mean(axis=1)
            linhas = np.where(verm > 0.5)[0]
            linhas = linhas[(linhas > H * 0.1) & (linhas < H * 0.65)]
            if len(linhas) >= H * 0.03:
                fins.append(int(linhas.max()))
        if len(fins) >= 3 and (max(fins) - min(fins)) <= H * 0.03:
            faixa_fim = max(fins)
            print(f"Faixa vermelha de texto detectada (termina em y={faixa_fim}). Mantendo so o video de baixo.")

        # 1. Linha divisoria: precisa aparecer no mesmo lugar em pelo menos 3 quadros
        candidatos = []
        for im in quadros:
            arr = np.asarray(im.resize((W, H))).astype(float)
            y0, y1 = int(H * 0.22), int(H * 0.78)
            diffs = np.abs(arr[y0 + 1:y1 + 1] - arr[y0:y1]).mean(axis=(1, 2))
            idx = int(np.argmax(diffs))
            if diffs[idx] > 14.0:
                candidatos.append(y0 + idx)
        split_y = None
        for c in candidatos:
            perto = [d for d in candidatos if abs(d - c) <= 4]
            if len(perto) >= 3:
                split_y = int(np.median(perto))
                break
        if faixa_fim is not None:
            split_y = faixa_fim + 2
        if split_y is None:
            print("Nenhuma divisao fixa detectada no video do Kwai. Usando a cena inteira.")
            return video_path, None

        # 2. Qual lado e o rapaz reagindo? Compara cada lado com o video de reacao do robo.
        def assinatura(im):
            return np.asarray(im.resize((32, 18))).astype(float)

        lado_piada = "baixo"
        if faixa_fim is None and os.path.exists(reacao_path):
            dur_r = obter_duracao_video(reacao_path) or 8.0
            refs = [assinatura(r) for r in ler_quadros(reacao_path, [dur_r * k / 12 for k in range(12)], "reac_ref")]
            if refs:
                def dist(im):
                    a = assinatura(im)
                    return min(np.abs(a - r).mean() for r in refs)
                d_cima = np.mean([dist(im.resize((W, H)).crop((0, 0, W, split_y))) for im in quadros])
                d_baixo = np.mean([dist(im.resize((W, H)).crop((0, split_y, W, H))) for im in quadros])
                lado_piada = "cima" if d_baixo < d_cima else "baixo"
                print(f"Comparacao com a reacao: cima={d_cima:.1f} baixo={d_baixo:.1f} -> video engracado em {lado_piada}")

        margem = 4  # descarta a propria linha divisoria
        if lado_piada == "baixo":
            y_ini, alt = split_y + margem, H - split_y - margem
        else:
            y_ini, alt = 0, split_y - margem
        y_ini = (y_ini // 2) * 2
        alt = (alt // 2) * 2
        if alt < H * 0.2:
            print("Parte engracada pequena demais apos a divisao. Usando a cena inteira.")
            return video_path, None

        print(f">> Divisao em y={split_y}: recortando SO o video engracado ({lado_piada}, {W}x{alt} a partir de y={y_ini}).")
        subprocess.run([
            "ffmpeg", "-y", "-i", video_path,
            "-vf", f"crop={W}:{alt}:0:{y_ini}",
            "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
            "-c:a", "copy", out_path
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        # Lado do rapaz rindo, ja sincronizado com a piada no video original
        if lado_piada == "baixo":
            ry, ralt = 0, split_y - margem
        else:
            ry, ralt = split_y + margem, H - split_y - margem
        ry, ralt = (ry // 2) * 2, (ralt // 2) * 2
        reacao_ok = None
        try:
            subprocess.run([
                "ffmpeg", "-y", "-i", video_path, "-an",
                "-vf", f"crop={W}:{ralt}:0:{ry}",
                "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p", out_reacao
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            reacao_ok = out_reacao
        except Exception as e_r:
            print(f"Aviso ao recortar a reacao original: {e_r}")
        return out_path, reacao_ok
    except Exception as e:
        print(f"Aviso ao recortar o video engracado: {e}. Usando a cena inteira.")
        return video_path, None

def preparar_topo_reacao_original(reacao_original, duracao_total, out_path="/tmp/topo_reacao.mp4"):
    """Topo com a risada do proprio video do Kwai, espelhada e centralizada, no momento exato da piada."""
    subprocess.run([
        "ffmpeg", "-y", "-i", reacao_original,
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
        "-filter_complex", "[0:v]fps=30,hflip,scale=720:570:force_original_aspect_ratio=increase,crop=720:570,setsar=1,format=yuv420p[v]",
        "-map", "[v]", "-map", "1:a", "-t", str(duracao_total),
        "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-c:a", "aac", out_path
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("Topo montado com a risada do video original do Kwai, sincronizada com a piada.")
    return out_path


def _filtro_layout_sem_reacao(entrada_v, dur, sufixo=""):
    """Layout novo (sem o rapaz rindo, que o YouTube considera reação sem fala):
    fundo BRANCO, piada grande no centro e faixa com o comentário em cima."""
    s = sufixo
    return (
        f"{entrada_v}split[v_fg{s}][v_bg{s}];"
        f"[v_bg{s}]scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,drawbox=x=0:y=0:w=iw:h=ih:color=white:t=fill[bg{s}];"
        f"[v_fg{s}]scale=720:980:force_original_aspect_ratio=decrease[fg{s}];"
        f"[bg{s}][fg{s}]overlay=(W-w)/2:250+(980-h)/2[b1{s}];"
        f"[b1{s}][1:v]overlay=0:130[v]"
    )


PERFIS_COM_REACAO = {"nandoluquinhaoficial"}  # contas que ganham o rapaz rindo em cima (igual a 1ª conta)
REACAO_INICIO = 0.7   # no reacao_rindo.mp4 o rapaz começa o "Ôôô" aqui
REACAO_FIM = 7.8      # e a bancada termina de rir aqui
ALTURA_TOPO = 380   # igual ao Short que mais viralizou: rapaz rindo em cima ocupando ~30% da tela
ALTURA_FAIXA_REACAO = 210  # faixa BRANCA com o comentário em preto (estilo Homem de Ferro com dengue)


REACAO_INICIO_SYNC = 3.35  # pula o "Ôôô": entra direto no rapaz rindo (pedido do dono do canal)
REACAO_CORTE_BANCADA = 3.8  # aqui o vídeo do rapaz corta pra bancada caindo na risada
RISADA_MIN_VISIVEL = 2.5    # a bancada rindo precisa aparecer pelo menos isso
EXTENSAO_MAX = 3.0          # se o meme acabar antes, congela o último quadro por até 3s
_FIM_REACAO = None          # fim da risada da bancada no vídeo final (protege do corte do loop)


def achar_momento_risada(meme_path):
    """Segundo em que o rapaz começa o 'Ôôô', calculado pra BANCADA cair na risada
    logo depois do clímax/desfecho da piada (pico de som/risada original).
    Se não achar o clímax, a risada da bancada cai no finalzinho do vídeo."""
    dur = obter_duracao_video(meme_path) or 8.0
    try:
        import narracao_ia
        dica = None
        try:  # segundo do desfecho que o Gemini apontou na checagem (assistindo e escutando o vídeo)
            d = (seguranca_ia.ULTIMA_ANALISE or {}).get("momento_desfecho")
            dica = max(0.5, min(float(d), dur - 0.3)) if d is not None else None
        except Exception:
            dica = None
        print(f"Desfecho da piada segundo o Gemini: {dica if dica is not None else 'não informado'}")
        zona = narracao_ia.detectar_momento_engracado(meme_path, dica=dica, inicio_min=max(1.0, min(dur * 0.4, (dica or dur) - 1.0)))
    except Exception as e:
        print(f"Aviso ao achar o clímax: {e}")
        zona = None
    ate_bancada = REACAO_CORTE_BANCADA - REACAO_INICIO_SYNC
    if zona:
        t_bancada = zona[0] + 0.4  # bancada ri junto com a risada original da piada
        if dica is not None:  # nunca ri ANTES da piada, nem atrasa demais depois dela
            t_bancada = min(max(t_bancada, dica + 0.4), dica + 1.6)
    elif dica is not None:
        t_bancada = dica + 0.8
    else:
        t_bancada = dur - 1.2      # sem clímax claro: risada no finalzinho
    t = max(0.5, t_bancada - ate_bancada)
    print(f"Rapaz entra em {t:.2f}s e a bancada ri em {t + ate_bancada:.2f}s "
          f"(clímax {'detectado em %.2fs' % zona[0] if zona else 'não detectado'}, vídeo de {dur:.1f}s).")
    return t


def estender_final_para_risada(video_path, t_risada, out_path="/tmp/kwai_piada_estendida.mp4"):
    """Se o meme acaba antes da bancada terminar de rir, congela o último quadro
    (com o som do meme acabando) pra risada aparecer inteira. Devolve (video, duracao)."""
    dur = obter_duracao_video(video_path) or 0.0
    fim = t_risada + (REACAO_CORTE_BANCADA - REACAO_INICIO_SYNC) + RISADA_MIN_VISIVEL
    extra = min(EXTENSAO_MAX, max(0.0, fim - dur))
    if extra < 0.2:
        return video_path, dur
    try:
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error", "-i", video_path,
            "-vf", f"tpad=stop_mode=clone:stop_duration={extra:.2f}",
            "-af", "apad", "-t", f"{dur + extra:.2f}",
            "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", out_path
        ], check=True, timeout=300)
        print(f"Final congelado +{extra:.1f}s pra risada da bancada aparecer inteira.")
        return out_path, dur + extra
    except Exception as e:
        print(f"Aviso ao estender o final ({e}). Seguindo sem estender.")
        return video_path, dur


def preparar_topo_reacao_sincronizada(duracao_total, t_risada, reacao_path="assets/reacao_rindo.mp4", out_path="/tmp/topo_reacao_sync.mp4"):
    """Topo com o rapaz da 1ª conta: parado e atento até o clímax da piada e,
    no momento certo, solta o 'Ôôô' e cai na risada junto com a bancada."""
    t_parado = max(0.3, t_risada)
    t_reacao = max(0.5, duracao_total - t_parado)
    trecho = min(t_reacao, REACAO_FIM - REACAO_INICIO_SYNC)
    still = "/tmp/reacao_still_sync.png"
    subprocess.run(["ffmpeg", "-y", "-ss", "0", "-i", reacao_path, "-vframes", "1", still],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    vf = f"fps=30,crop=iw:ih*0.88:0:0,hflip,scale=720:{ALTURA_TOPO}:force_original_aspect_ratio=increase,crop=720:{ALTURA_TOPO},setsar=1,format=yuv420p"
    subprocess.run([
        "ffmpeg", "-y",
        "-loop", "1", "-t", f"{t_parado:.2f}", "-i", still,
        "-ss", f"{REACAO_INICIO_SYNC:.2f}", "-t", f"{trecho:.2f}", "-i", reacao_path,
        "-f", "lavfi", "-t", f"{t_parado:.2f}", "-i", "anullsrc=r=44100:cl=stereo",
        "-filter_complex",
        f"[0:v]{vf}[v0];[1:v]{vf}[v1];[v0][v1]concat=n=2:v=1:a=0,tpad=stop_mode=clone:stop_duration=30[v];"
        "[1:a]aresample=44100,aformat=channel_layouts=stereo[a1];[2:a][a1]concat=n=2:v=0:a=1,apad[a]",
        "-map", "[v]", "-map", "[a]", "-t", f"{duracao_total:.2f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", out_path
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    subprocess.run(["ffmpeg", "-y", "-i", still, "-vf", vf.replace("fps=30,", ""), "-frames:v", "1", "/tmp/reacao_still_sync_topo.png"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    return out_path


def _filtro_layout_com_reacao(entrada_v, sufixo=""):
    """Fundo BRANCO, rapaz rindo em cima, faixa no meio e o vídeo engraçado embaixo."""
    s = sufixo
    y_faixa = ALTURA_TOPO
    y_meme = ALTURA_TOPO + ALTURA_FAIXA_REACAO
    alt_meme = 1280 - y_meme
    return (
        f"{entrada_v}split[v_fg{s}][v_bg{s}];"
        f"[v_bg{s}]scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,drawbox=x=0:y=0:w=iw:h=ih:color=white:t=fill[bg{s}];"
        f"[v_fg{s}]scale=720:{alt_meme}:force_original_aspect_ratio=increase,crop=720:{alt_meme}:(iw-720)/2:(ih-{alt_meme})*0.4[fg{s}];"  # meme ocupa a largura toda, igual aos que viralizaram
        f"[bg{s}][fg{s}]overlay=(W-w)/2:{y_meme}+({alt_meme}-h)/2[b1{s}];"
        f"[b1{s}][2:v]overlay=0:0[b2{s}];"
        f"[b2{s}][1:v]overlay=0:{y_faixa}[v]"
    )


# Risada do rapaz entra por baixo: sempre que o vídeo original tem fala/risada,
# ela abaixa sozinha (sidechain), pra nunca atrapalhar a graça do vídeo original.
_T_SILENCIA_ORIGINAL = None  # a partir daqui o som original some e só a bancada ri


def _audio_com_reacao(t_mudo=None):
    """Antes do desfecho: som original (fala da piada) e o 'Ôôô' do rapaz por baixo.
    No desfecho: a risada ORIGINAL do vídeo some e fica só a risada da bancada, ALTA."""
    mudo = f",volume=0:enable='gte(t,{t_mudo:.2f})'" if t_mudo is not None else ""
    # Risada ALTA e LIMPA: antes era volume x4,5 batendo no limitador, o que fazia o final chiar.
    # Agora: tira ronco e chiado (highpass/lowpass/afftdn) e sobe com compressor, sem estourar.
    limpa = ("highpass=f=90,lowpass=f=11000,afftdn=nf=-40,"
             "acompressor=threshold=0.04:ratio=8:attack=3:release=120:makeup=5,volume=1.6")
    return (
        f"[0:a]aresample=44100,aformat=channel_layouts=stereo{mudo},asplit=2[orig][sc];"
        f"[2:a]aresample=44100,aformat=channel_layouts=stereo,{limpa}[rir];"
        "[rir][sc]sidechaincompress=threshold=0.03:ratio=10:attack=5:release=250[rir_d];"
        "[orig][rir_d]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89:attack=5:release=80[a]"
    )


_AUDIO_COM_REACAO = _audio_com_reacao(None)


# ---- Apagar o @ (marca d'água) dos vídeos da 2ª conta ----
import numpy as np
from PIL import Image

def achar_marca_dagua(video_path, y0=0.70, y1=0.92):
    """Acha o texto fixo branco (ex.: @NANDOLUQUINHA) que fica parado no vídeo.
    Retorna (x, y, w, h) ou None."""
    try:
        dur = float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",video_path],capture_output=True,text=True).stdout.strip() or 0)
        if dur <= 0: return None
        frames = []
        for k in range(6):
            t = dur * (k + 0.5) / 6
            p = f"/tmp/_marca_{k}.png"
            subprocess.run(["ffmpeg","-loglevel","error","-y","-ss",f"{t:.2f}","-i",video_path,"-frames:v","1",p])
            if os.path.exists(p): frames.append(np.asarray(Image.open(p).convert("RGB")).astype(int))
        if len(frames) < 3: return None
        H, W = frames[0].shape[:2]
        branco = np.all([np.all(f > 200, axis=2) for f in frames], axis=0)  # branco e parado o tempo todo
        a, b = int(H * y0), int(H * y1)
        linhas = branco[a:b, :].sum(1)
        cheias = [y for y in range(len(linhas)) if linhas[y] > 15]
        if not cheias: return None
        grupos, g = [], [cheias[0]]
        for y in cheias[1:]:
            if y - g[-1] <= 4: g.append(y)
            else: grupos.append(g); g = [y]
        grupos.append(g)
        grupos = [g for g in grupos if 8 <= (g[-1] - g[0] + 1) <= 45]
        if not grupos: return None
        g = grupos[-1]  # o texto do @ é o de baixo
        ys, ye = a + g[0], a + g[-1]
        xs_ = np.nonzero(branco[ys:ye + 1, :].any(0))[0]
        # ignora pontos soltos: pega a faixa contínua mais larga
        x0, x1 = int(xs_.min()), int(xs_.max())
        if x1 - x0 < 60 or x1 - x0 > W * 0.85: return None
        pad = 8
        x, y = max(1, x0 - pad), max(1, ys - pad)
        w, h = min(W - x - 2, x1 - x0 + 2 * pad), min(H - y - 2, ye - ys + 2 * pad)
        return (x, y, w, h)
    except Exception as e:
        print(f"Marca d'água: não consegui analisar ({e})")
        return None

def _caixa_inshot(video_path):
    """O 'InShot' fica sempre no canto de baixo à direita, no mesmo lugar."""
    try:
        o = subprocess.run(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height",
                            "-of","csv=p=0",video_path],capture_output=True,text=True).stdout.strip().split(",")
        W, H = int(o[0]), int(o[1])
    except Exception:
        return None
    if H < W:  # só vídeo em pé
        return None
    x, y = int(W * 0.69), int(H * 0.932)
    w, h = min(W - x - 2, int(W * 0.285)), min(H - y - 2, int(H * 0.055))
    return (x, y, w, h)


def remover_marca_dagua(video_path, out_path="/tmp/kwai_sem_marca.mp4"):
    filtros = []
    box = achar_marca_dagua(video_path)
    if box:
        x, y, w, h = box
        filtros.append(f"delogo=x={x}:y={y}:w={w}:h={h}")
        print(f"Marca d'água @ encontrada em x={x} y={y} w={w} h={h}.")
    else:
        print("Marca d'água: nenhum @ fixo encontrado.")
    ins = _caixa_inshot(video_path)
    if ins:
        x, y, w, h = ins
        filtros.append(f"delogo=x={x}:y={y}:w={w}:h={h}")
        print(f"Marca InShot: apagando o canto x={x} y={y} w={w} h={h}.")
    if not filtros:
        return video_path
    r = subprocess.run(["ffmpeg","-loglevel","error","-y","-i",video_path,"-vf",",".join(filtros),
                        "-c:v","libx264","-preset","veryfast","-crf","18","-c:a","copy",out_path])
    if r.returncode != 0 or not os.path.exists(out_path):
        print("Marca d'água: falhou ao apagar, sigo com o vídeo original.")
        return video_path
    return out_path


def editar_video_shorts(input_path, output_path="/tmp/kwai_shorts.mp4", texto_principal="", subtitulo="", reacao_path="assets/reacao_rindo.mp4", intro_audio_path=None, com_reacao=False):
    """
    Edição para YouTube Shorts (versão original, sem a faixa de reação):
    1. Fundo: o próprio vídeo desfocado, ocupando a tela toda
    2. Topo: faixa com o comentário engraçado do canal (texto do Gemini)
    3. Centro: SÓ o vídeo engraçado, grande (meme do Kwai e reação original cortados fora)
    4. Começo: teaser do clímax com "ESPERA O FINAL" pra segurar quem tá passando
    A narração e a música entram depois, no narracao_ia.py.
    """
    print(f"Iniciando edicao sem reação (Texto: {texto_principal} | Sub: {subtitulo})...")
    input_path, _reacao_original = recortar_somente_piada(input_path, reacao_path)
    duracao_total = obter_duracao_video(input_path)
    print(f"Duracao do video da piada: {duracao_total:.2f}s")

    crop_filter = detectar_crop_sem_bordas(input_path)
    entrada_v = f"[0:v]{crop_filter}[v_clean];[v_clean]" if crop_filter else "[0:v]"

    banner_path = "/tmp/banner_overlay.png"
    if com_reacao and os.path.exists(reacao_path):
        criar_faixa_branca_viral(texto_principal, out_path=banner_path, width=720, height=ALTURA_FAIXA_REACAO)
    else:
        criar_faixa_central(texto_principal, subtitulo, out_path=banner_path, width=720, height=100)

    comum_saida = ["-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
                   "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2"]

    topo_sync = None
    if com_reacao and os.path.exists(reacao_path):
        try:
            global _FIM_REACAO
            t_risada = achar_momento_risada(input_path)
            input_path, duracao_total = estender_final_para_risada(input_path, t_risada)
            global _T_SILENCIA_ORIGINAL
            _T_SILENCIA_ORIGINAL = t_risada + (REACAO_CORTE_BANCADA - REACAO_INICIO_SYNC) - 0.1
            _FIM_REACAO = min(duracao_total, t_risada + (REACAO_CORTE_BANCADA - REACAO_INICIO_SYNC) + RISADA_MIN_VISIVEL)
            topo_sync = preparar_topo_reacao_sincronizada(duracao_total, t_risada, reacao_path)
        except Exception as e_top:
            print(f"Aviso: não consegui montar o rapaz rindo ({e_top}). Seguindo sem ele.")
            topo_sync = None

    if topo_sync:
        print("Layout com o rapaz rindo em cima (igual à 1ª conta), sincronizado com o clímax.")
        filtro_main = _filtro_layout_com_reacao(entrada_v) + ";" + _audio_com_reacao(_T_SILENCIA_ORIGINAL)
        subprocess.run(["ffmpeg", "-y", "-i", input_path, "-i", banner_path, "-i", topo_sync,
                        "-filter_complex", filtro_main, "-map", "[v]", "-map", "[a]", "-t", f"{duracao_total:.2f}"] + comum_saida +
                       ["-map_metadata", "-1", "-map_chapters", "-1", "/tmp/seg_main_final.mp4"], check=True)
    else:
        filtro_main = _filtro_layout_sem_reacao(entrada_v, duracao_total) + \
            ";[0:a]aresample=44100,aformat=channel_layouts=stereo,volume=1.0[a]"
        subprocess.run(["ffmpeg", "-y", "-i", input_path, "-i", banner_path,
                        "-filter_complex", filtro_main, "-map", "[v]", "-map", "[a]"] + comum_saida +
                       ["-map_metadata", "-1", "-map_chapters", "-1", "/tmp/seg_main_final.mp4"], check=True)

    # Sem o gancho "ESPERA O FINAL" no começo: os vídeos que viralizaram já abrem direto
    # na piada, e o gancho fazia metade das pessoas passar o vídeo no primeiro segundo.
    USAR_GANCHO_INICIAL = False
    if USAR_GANCHO_INICIAL and duracao_total >= 5.0:
        try:
            dur_hook = 1.8
            t_hook_start = max(1.0, duracao_total * 0.72)
            if t_hook_start + dur_hook > duracao_total:
                t_hook_start = max(0.5, duracao_total - dur_hook - 0.2)
            banner_hook_path = "/tmp/banner_hook.png"
            criar_faixa_central("ESPERA O FINAL... 😱", "Veja como isso começou 👇", out_path=banner_hook_path, width=720, height=100)
            if topo_sync:
                # No gancho do começo o rapaz fica parado, atento (a risada é guardada pro clímax)
                filtro_hook = _filtro_layout_com_reacao(entrada_v, "h") + \
                    ";[0:a]aresample=44100,aformat=channel_layouts=stereo[a]"
                subprocess.run(["ffmpeg", "-y", "-ss", str(t_hook_start), "-t", str(dur_hook), "-i", input_path,
                                "-i", banner_hook_path, "-loop", "1", "-t", str(dur_hook), "-i", "/tmp/reacao_still_sync_topo.png",
                                "-filter_complex", filtro_hook,
                                "-map", "[v]", "-map", "[a]", "-t", str(dur_hook)] + comum_saida +
                               ["/tmp/seg_hook_final.mp4"], check=True)
            else:
                filtro_hook = _filtro_layout_sem_reacao(entrada_v, dur_hook, "h") + \
                    ";[0:a]aresample=44100,aformat=channel_layouts=stereo[a]"
                subprocess.run(["ffmpeg", "-y", "-ss", str(t_hook_start), "-t", str(dur_hook), "-i", input_path,
                                "-i", banner_hook_path, "-filter_complex", filtro_hook,
                                "-map", "[v]", "-map", "[a]", "-t", str(dur_hook)] + comum_saida +
                               ["/tmp/seg_hook_final.mp4"], check=True)
            subprocess.run(["ffmpeg", "-y", "-i", "/tmp/seg_hook_final.mp4", "-i", "/tmp/seg_main_final.mp4",
                            "-filter_complex", "[0:v]setpts=PTS-STARTPTS[v0];[0:a]asetpts=PTS-STARTPTS[a0];[1:v]setpts=PTS-STARTPTS[v1];[1:a]asetpts=PTS-STARTPTS[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]",
                            "-map", "[v]", "-map", "[a]"] + comum_saida +
                           ["-map_metadata", "-1", "-map_chapters", "-1", output_path], check=True)
            print("Gancho inicial do clímax e vídeo principal concatenados com sucesso!")
            return output_path
        except Exception as e_hook:
            print(f"Aviso ao renderizar gancho inicial ({e_hook}), mantendo vídeo principal sem cortes.")

    import shutil
    shutil.move("/tmp/seg_main_final.mp4", output_path)
    return output_path

def extrair_thumbnail(video_path, output_path="thumb_humor.jpg"):
    """Extrai um frame representativo para thumbnail atraente."""
    print("Extraindo thumbnail representativa do vídeo...")
    try:
        cmd = [
            "ffmpeg", "-y",
            "-ss", "00:00:02",
            "-i", video_path,
            "-vframes", "1",
            "-q:v", "2",
            output_path
        ]
        subprocess.run(cmd, check=True)
    except Exception:
        # Fallback para o primeiro frame se o vídeo for muito curto
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-vframes", "1",
            "-q:v", "2",
            output_path
        ]
        subprocess.run(cmd, check=True)
    return output_path

# ==========================================
# METADADOS: TÍTULOS E HASHTAGS VIRAIS
# ==========================================
def extrair_texto_frames(video_path):
    """
    Usa Tesseract OCR para ler o texto escrito no próprio meme/vídeo do Kwai.
    """
    ocr_lines = []
    try:
        for ts in [1.5, 3.0, 4.5]:
            f_img = f"/tmp/ocr_title_{ts}.jpg"
            subprocess.run([
                "ffmpeg", "-y", "-ss", str(ts), "-i", video_path,
                "-vframes", "1", "-vf", "crop=in_w:in_h*0.5:0:in_h*0.15",
                f_img
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if os.path.exists(f_img):
                res_ocr = subprocess.run(["tesseract", f_img, "stdout", "-l", "por+eng"], capture_output=True, text=True, timeout=5)
                for line in res_ocr.stdout.splitlines():
                    clean_l = re.sub(r'[^a-zA-Z0-9áéíóúâêîôûãõçÁÉÍÓÚÂÊÎÔÛÃÕÇ\s]', '', line).strip()
                    clean_l = re.sub(r'\s+', ' ', clean_l)
                    if len(clean_l) >= 8 and len(clean_l.split()) >= 2:
                        ocr_lines.append(clean_l)
            if ocr_lines:
                break
    except Exception as e:
        print(f"Aviso no OCR de cena: {e}")
    return ocr_lines


# ==========================================
# METADADOS: TÍTULOS E LEGENDAS CONTEXTUAIS
# ==========================================
def similaridade_titulos(t1, t2):
    if not t1 or not t2:
        return 0.0
    w1 = set(re.findall(r'[a-zA-Z0-9áéíóúâêîôûãõçÁÉÍÓÚÂÊÎÔÛÃÕÇ]{3,}', t1.lower()))
    w2 = set(re.findall(r'[a-zA-Z0-9áéíóúâêîôûãõçÁÉÍÓÚÂÊÎÔÛÃÕÇ]{3,}', t2.lower()))
    if not w1 or not w2:
        return 0.0
    return len(w1 & w2) / max(len(w1), len(w2))


def normalizar_titulo_comparacao(t):
    if not t:
        return ""
    t = re.sub(r"[#@]\w+", "", str(t))
    t = re.sub(r"[^a-zA-Z0-9áéíóúâêîôûãõçÁÉÍÓÚÂÊÎÔÛÃÕÇ\s]", "", t)
    return " ".join(t.lower().split())


def titulo_eh_repetido(candidato, lista_anteriores_norm):
    cand_norm = normalizar_titulo_comparacao(candidato)
    if not cand_norm or len(cand_norm) < 4:
        return True
    for prev in lista_anteriores_norm:
        if not prev:
            continue
        if cand_norm == prev:
            return True
        if len(cand_norm) >= 10 and (cand_norm in prev or prev in cand_norm):
            return True
        if similaridade_titulos(cand_norm, prev) >= 0.35:
            return True
    return False


def video_tem_marca_tv(video_path):
    """Lê a tela em 4 pontos do vídeo procurando logo/texto de emissora, streaming ou novela."""
    marcas = ["globo", "sbt", "record", "band", "netflix", "prime video", "disney", "hbo", "max",
              "globoplay", "novela", "capitulo", "capítulo", "episodio", "episódio", "multishow",
              "gnt", "warner", "paramount", "star+", "ao vivo", "bbb", "tlc", "discovery", "gnt", "sony", "axn", "fox", "mtv", "e!", "history", "a&e", "lifetime", "investigação"]
    try:
        dur = obter_duracao_video(video_path)
        for i, p in enumerate([0.1, 0.35, 0.6, 0.85]):
            f_img = f"/tmp/tv_check_{i}.jpg"
            subprocess.run(["ffmpeg", "-y", "-ss", f"{dur * p:.2f}", "-i", video_path, "-vframes", "1", "-q:v", "2", f_img],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if not os.path.exists(f_img):
                continue
            txt = subprocess.run(["tesseract", f_img, "stdout", "-l", "por+eng"], capture_output=True, text=True, timeout=8).stdout.lower()
            os.remove(f_img)
            palavras = set(re.findall(r"[a-zçãõáéíóú+]+", txt))
            for m in marcas:
                if (" " in m and m in txt) or m in palavras:
                    print(f"Marca de TV/streaming na tela: '{m}'")
                    return True
    except Exception as e:
        print(f"Aviso no filtro de TV: {e}")
    return False

# ==========================================
# TÍTULO E FAIXA BASEADOS NO VÍDEO (Gemini, plano gratuito)
# ==========================================
_EXTRA_IA = {"descricao": "", "tags": []}


def gerar_titulo_com_gemini(video_path, titulos_anteriores=None):
    """Assiste o vídeo com o Gemini e devolve (titulo, faixa) curtos sobre o que acontece.
    Se não tiver chave ou der qualquer erro, devolve (None, None) e o robô usa o jeito antigo."""
    chave = os.getenv("GEMINI_API_KEY", "").strip()
    _EXTRA_IA["descricao"], _EXTRA_IA["tags"] = "", []

    # Economia de cota: a checagem de segurança já pediu título, faixa, descrição e tags
    # no mesmo pedido. Se veio um título inédito, usa ele sem pedir nada de novo ao Gemini.
    pre = seguranca_ia.ULTIMA_ANALISE
    titulo_pre = " ".join(str(pre.get("titulo", "")).replace("#", "").split()).strip(" .")
    anteriores_norm_pre = [normalizar_titulo_comparacao(t) for t in (titulos_anteriores or []) if t]
    if len(titulo_pre) >= 6 and not titulo_eh_repetido(titulo_pre, anteriores_norm_pre):
        faixa_pre = " ".join(str(pre.get("faixa", "")).replace("#", "").split()).strip(" .")
        _EXTRA_IA["descricao"] = " ".join(str(pre.get("descricao", "")).replace("#", "").split()).strip()
        tg = pre.get("tags") or []
        if isinstance(tg, list):
            _EXTRA_IA["tags"] = [" ".join(str(t).replace("#", "").split()).lower()[:30] for t in tg if str(t).strip()][:6]
        print(f"Título veio junto da checagem (sem gastar outro pedido): {titulo_pre} | faixa: {faixa_pre}")
        print(f"Descrição da cena: {_EXTRA_IA['descricao']} | Tags da cena: {_EXTRA_IA['tags']}")
        return titulo_pre, (faixa_pre or titulo_pre)
    if titulo_pre:
        print("Título da checagem parecido com um já usado: peço um novo ao Gemini.")

    if not chave or not video_path or not os.path.exists(video_path):
        return None, None
    try:
        import base64
        import requests

        partes = []
        tamanho = os.path.getsize(video_path)
        if tamanho <= 18 * 1024 * 1024:
            with open(video_path, "rb") as f:
                partes.append({"inline_data": {"mime_type": "video/mp4", "data": base64.b64encode(f.read()).decode()}})
        else:
            # Vídeo grande: manda 6 quadros espalhados pelo vídeo
            dur = obter_duracao_video(video_path) or 20
            for i in range(6):
                t = dur * (i + 0.5) / 6
                quadro = f"/tmp/gemini_quadro_{i}.jpg"
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", video_path,
                                "-frames:v", "1", "-vf", "scale=480:-2", quadro],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
                if os.path.exists(quadro):
                    with open(quadro, "rb") as f:
                        partes.append({"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(f.read()).decode()}})
        if not partes:
            return None, None

        evitar = "; ".join([t for t in (titulos_anteriores or [])[-40:] if t])
        instrucao = (
            "Você é editor de um canal brasileiro de memes no YouTube Shorts. Assista este vídeo engraçado "
            "e escreva em português do Brasil, do jeito que o brasileiro fala na internet:\n"
            "1) 'titulo': de 12 a 35 caracteres, no estilo dos Shorts que mais viralizaram neste canal: a PIADA do vídeo "
            "dita de forma direta e curta, como manchete engraçada. Exemplos reais que bombaram: 'Vacilou, tomou 😂', "
            "'BRASILEIRO NÃO TEM LIMITE 😂', 'Homem de Ferro com dengue 😂', 'Nunca comemore antes do tempo 🤣'. "
            "Pode ser caixa alta se for frase curta de impacto. NUNCA comece com 'Mano', 'Esse', 'Ele' ou 'Quando'. "
            "Termine com UM emoji, variando (😂 🤣 💀 😭 😅). Específico deste vídeo, nada genérico como 'tente não rir'. "
            "Sem pergunta, sem hashtag.\n"
            "2) 'faixa': comentário engraçado em PRIMEIRA PESSOA, como quem assistiu e comenta a cena, de 30 a 60 caracteres, "
            "frase normal (NÃO caixa alta). Igual ao Short que mais viralizou no canal: 'Eu no lugar dele já tinha caído fora desse evento.' "
            "Outros jeitos: 'Eu teria saído correndo na mesma hora.', 'Se fosse comigo eu não voltava mais.' Específico desta cena. Sem emoji.\n"
            "3) 'descricao': 2 frases curtas e engraçadas contando o que acontece NESTE vídeo (o que as pessoas fazem e falam), "
            "pra descrição do YouTube. Específico desta cena, nada genérico, sem hashtag.\n"
            "4) 'tags': lista de 5 palavras-chave curtas sobre o assunto DESTE vídeo (ex.: 'dentadura', 'entrevista na rua').\n"
            "Não invente nomes de pessoas. Não repita nem pareça com estes títulos já usados: " + (evitar or "nenhum") + ".\n"
            "Responda só com JSON: {\"titulo\": \"...\", \"faixa\": \"...\", \"descricao\": \"...\", \"tags\": [\"...\"]}"
        )
        partes.append({"text": instrucao})
        corpo = {
            "contents": [{"parts": partes}],
            "generationConfig": {"temperature": 0.9, "responseMimeType": "application/json"},
        }
        for modelo in curadoria_ia.modelos_disponiveis():
            try:
                r = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent",
                    headers={"x-goog-api-key": chave, "Content-Type": "application/json"},
                    json=corpo, timeout=120,
                )
                curadoria_ia.marcar_se_esgotado(modelo, r.status_code)
                if r.status_code != 200:
                    print(f"Gemini ({modelo}) respondeu {r.status_code}: {r.text[:200]}")
                    continue
                texto = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                texto = texto.strip().strip("`").replace("json\n", "", 1)
                dados = json.loads(texto)
                if isinstance(dados, list) and dados:
                    dados = dados[0]
                titulo = " ".join(str(dados.get("titulo", "")).replace("#", "").split()).strip(" .")
                faixa = " ".join(str(dados.get("faixa", "")).replace("#", "").split()).strip(" .")
                if len(titulo) >= 6:
                    _EXTRA_IA["descricao"] = " ".join(str(dados.get("descricao", "")).replace("#", "").split()).strip()
                    tg = dados.get("tags") or []
                    if isinstance(tg, list):
                        _EXTRA_IA["tags"] = [" ".join(str(t).replace("#", "").split()).lower()[:30] for t in tg if str(t).strip()][:6]
                    print(f"Gemini ({modelo}) assistiu o vídeo -> título: {titulo} | faixa: {faixa}")
                    print(f"Descrição da cena: {_EXTRA_IA['descricao']} | Tags da cena: {_EXTRA_IA['tags']}")
                    return titulo, (faixa or titulo)
            except Exception as e:
                print(f"Gemini ({modelo}) falhou: {e}")
        return None, None
    except Exception as e:
        print(f"Título por IA indisponível, usando o jeito antigo: {e}")
        return None, None

def gerar_metadados_humor(video_obj, indice=1, raw_path=None, titulos_anteriores=None):
    if titulos_anteriores is None:
        titulos_anteriores = []

    anteriores_norm = [normalizar_titulo_comparacao(t) for t in titulos_anteriores if t]

    # 1. Extração do assunto real específico do vídeo
    cover_cap = html_lib.unescape(video_obj.get("coverCaption") or "").strip()
    caption = html_lib.unescape(video_obj.get("caption") or "").strip()
    caption_clean = re.sub(r"[#@]\w+", "", caption).strip()
    caption_clean = " ".join(caption_clean.split())

    assuntos_candidatos = []
    if cover_cap and len(cover_cap) >= 5:
        assuntos_candidatos.append(cover_cap)

    # OCR desativado: a leitura automática da tela gerava frases erradas na faixa e no título
    if False and raw_path and os.path.exists(raw_path):
        ocr_encontrados = extrair_texto_frames(raw_path)
        for ot in ocr_encontrados:
            assuntos_candidatos.append(ot)

    if caption_clean and len(caption_clean) >= 6 and caption_clean != "...":
        assuntos_candidatos.append(caption_clean)

    frases_lixo = [
        "segue para mais", "segue pra mais", "segue o perfil", "segui para mais",
        "ja segue", "já segue", "curte e compartilha", "deixa o like", "se inscreva",
        "assista ate o final", "assista até o final", "espera o final", "link na bio",
        "comente", "compartilhe", "vídeo novo", "video novo", "veja ate o fim",
        "veja até o final", "bom dia", "boa tarde", "boa noite"
    ]

    assunto_real = ""
    for cand in assuntos_candidatos:
        cand_limpo = " ".join(cand.split()).strip(".!?,-_ ")
        cand_lower = cand_limpo.lower()
        
        letras = len(re.findall(r'[a-zA-ZáéíóúâêîôûãõçÁÉÍÓÚÂÊÎÔÛÃÕÇ]', cand_limpo))
        digitos = len(re.findall(r'[0-9]', cand_limpo))
        palavras = [p for p in cand_limpo.split() if len(p) >= 2]
        
        if len(cand_limpo) < 8 or len(palavras) < 2 or (digitos / max(1, len(cand_limpo)) > 0.25):
            continue
        if any(fl in cand_lower for fl in frases_lixo) or any(wm in cand_lower for wm in ["goreusando", "repost", "download", "watermark", "kwai", "tiktok"]):
            continue
            
        assunto_real = cand_limpo
        break

    # Banco expandido de ângulos concisos e chamativos (garante nunca repetir)
    banco_angulos = [
        {"faixa": "ACHOU QUE IA DAR CERTO", "sub": "Espere até ver o desfecho 😂", "titulo": "Não esperava por isso"},
        {"faixa": "QUANDO O AMIGO TENTA AJUDAR", "sub": "E só piora tudo no final 🤣", "titulo": "Com amigo desse nem precisa"},
        {"faixa": "A AUDÁCIA DESSA PESSOA", "sub": "Não teve um pingo de vergonha 💀", "titulo": "Olha a cara de pau"},
        {"faixa": "O BRASILEIRO NÃO TEM LIMITES", "sub": "Olha a ideia que o cara teve 😂", "titulo": "O brasileiro é diferenciado"},
        {"faixa": "QUANDO ACONTECE DO NADA", "sub": "Foi de zero a cem em segundos 🤣", "titulo": "Quase passei mal de rir"},
        {"faixa": "A REAÇÃO DELE FOI A MELHOR", "sub": "Não conseguiu disfarçar nada 😭", "titulo": "A cara dele entregou tudo"},
        {"faixa": "TENTOU FAZER O DIFÍCIL", "sub": "E o resultado foi esse aí 💀", "titulo": "Quem mandou inventar moda"},
        {"faixa": "QUANDO VOCÊ ACHA QUE TÁ CERTO", "sub": "E descobre da pior forma 😂", "titulo": "A certeza durou 2 segundos"},
        {"faixa": "QUEM NUNCA PASSOU POR ISSO", "sub": "Vergonha no débito e no crédito 🤣", "titulo": "Se não gravasse ninguém cria"},
        {"faixa": "O PLANO ERA PERFEITO", "sub": "Só esqueceram de combinar os detalhes 💀", "titulo": "Tudo ia bem até aí"},
        {"faixa": "PRESTE ATENÇÃO NO FINAL", "sub": "O final desse vídeo é o auge 😂", "titulo": "Duvido você não rir"},
        {"faixa": "NÃO É POSSÍVEL UMA COISA DESSAS", "sub": "Olha o nível da resenha 🤣", "titulo": "Bota juízo nessa turma"},
        {"faixa": "QUANDO O KARMA É IMEDIATO", "sub": "A conta chegou na mesma hora 💀", "titulo": "O troco veio na hora"},
        {"faixa": "O MOMENTO EXATO DA TRAGÉDIA", "sub": "Dava pra ver que ia dar ruim 😂", "titulo": "Já começou errado demais"},
        {"faixa": "ELE PENSOU QUE NINGUÉM VIU", "sub": "Mas a câmera pegou tudinho 🤣", "titulo": "Tentou disfarçar e piorou"},
        {"faixa": "COMO TANKA UMA COISA DESSAS", "sub": "Sem condições pra esse vídeo 😂", "titulo": "Perdi tudo nesse vídeo"},
        {"faixa": "QUANDO A SITUAÇÃO SAI DO CONTROLE", "sub": "Não sobrou nada pra contar história 💀", "titulo": "Saiu do controle rápido"},
        {"faixa": "O SER HUMANO NÃO TEM LIMITES", "sub": "Olha a habilidade da pessoa 🤣", "titulo": "Inacreditável essa cena"},
        {"faixa": "ERA PRA DAR TUDO CERTO", "sub": "Mas o destino tinha outros planos 😂", "titulo": "Era pra dar certo"},
        {"faixa": "NÃO AGUENTO ESSAS COISAS", "sub": "O desfecho foi inesperado demais 😭", "titulo": "Não aguento com isso"},
        {"faixa": "QUEM TEVE ESSA IDEIA GENIAL", "sub": "Olha a mente do cidadão 💀", "titulo": "Mente brilhante demais"},
        {"faixa": "A VERGONHA FOI TRANSMITIDA AO VIVO", "sub": "Dava tudo pra não ver isso 😂", "titulo": "Vergonha alheia total"},
        {"faixa": "O FAMOSO TIRO PELA CULATRA", "sub": "Voltou na velocidade da luz 🤣", "titulo": "Tiro saiu pela culatra"},
        {"faixa": "SOCORRO NÃO CONSIGO PARAR DE RIR", "sub": "Minha barriga tá doendo de rir 😭", "titulo": "Socorro com esse final"},
        {"faixa": "QUANDO A PESSOA NÃO TEM NOÇÃO", "sub": "Fez como se fosse normal 💀", "titulo": "Fez na maior calma"},
        {"faixa": "NÃO TINHA COMO DAR BOM", "sub": "A tragédia tava anunciada 😂", "titulo": "Não tinha como dar bom"},
        {"faixa": "O AUGE DO ENTRETENIMENTO", "sub": "Melhor resenha de hoje 🤣", "titulo": "O auge do dia foi esse"},
        {"faixa": "ELE NÃO ESPERAVA ESSA RESPOSTA", "sub": "Tomou de graça e nem viu 💀", "titulo": "Tomou de graça"},
        {"faixa": "QUANDO VOCÊ TENTA SER DISCRETO", "sub": "E chama atenção de todo mundo 😂", "titulo": "Tentou ser discreto"},
        {"faixa": "A AUDÁCIA NÃO TEM FIM", "sub": "Olha o que a criatura aprontou 🤣", "titulo": "A criatura não tem freio"}
    ]

    titulo_escolhido = ""
    texto_principal = ""
    subtitulo = ""

    # 0. Primeiro tenta o título e a faixa feitos a partir do próprio vídeo (Gemini)
    titulo_ia, faixa_ia = gerar_titulo_com_gemini(raw_path, titulos_anteriores)
    if titulo_ia and not titulo_eh_repetido(titulo_ia, anteriores_norm):
        titulo_escolhido = titulo_ia
        texto_principal = (faixa_ia or titulo_ia).upper()
        subtitulo = ""
    elif titulo_ia:
        print("Título da IA parecido com um já usado.")

    # Sem título feito a partir do próprio vídeo, não posta (nada de título genérico)
    if not titulo_escolhido:
        return None

    # 2. Definição da faixa central e do título diferenciado
    if assunto_real:
        assunto_fmt = assunto_real.rstrip(".!?,-_ ")
        assunto_fmt = re.sub(r"(e|de|do|da|com|em|por|para|pra|que|o|a|os|as|no|na)$", "", assunto_fmt, flags=re.IGNORECASE).strip()
        if len(assunto_fmt) > 30 or len(assunto_fmt) < 8:
            assunto_fmt = ""
    if not titulo_escolhido and assunto_real and assunto_fmt:

        texto_principal = assunto_fmt.upper()
        subtitulos_opcoes = [
            "Espere até ver o final 😂",
            "Olha o que aconteceu no final 🤣",
            "Preste muita atenção no final 💀",
            "Você não vai acreditar no desfecho 😂",
            "Veja até o último segundo 😱"
        ]
        subtitulo = random.choice(subtitulos_opcoes)
        
        # Encurta assunto para o título ser pequeno e nunca ser cortado no celular
        assunto_titulo = assunto_fmt[0].upper() + assunto_fmt[1:].lower() if assunto_fmt.isupper() else assunto_fmt
        titulos_candidatos = [
            f"{assunto_titulo} 😂",
            f"{assunto_titulo} 🤣",
            f"{assunto_titulo} 💀"
        ]
        
        for cand in titulos_candidatos:
            if not titulo_eh_repetido(cand, anteriores_norm):
                titulo_escolhido = cand
                break

    # Se não houver assunto específico ou se os candidatos repetirem, usa o banco de ângulos
    if not titulo_escolhido:
        random.shuffle(banco_angulos)
        for angulo in banco_angulos:
            emoji = random.choice(["😂", "🤣", "💀", "😭"])
            cand = f"{angulo['titulo']} {emoji}"
            if not titulo_eh_repetido(cand, anteriores_norm):
                titulo_escolhido = cand
                if not texto_principal:
                    texto_principal = angulo["faixa"]
                    subtitulo = angulo["sub"]
                break

    # Se ainda assim colidir com uploads antigos, gera combinação inédita garantida
    if not titulo_escolhido or titulo_eh_repetido(titulo_escolhido, anteriores_norm):
        modificadores = ["novo", "veja", "socorro", "olha isso", "inesperado", "rir alto"]
        for mod in modificadores:
            ang = random.choice(banco_angulos)
            emoji = random.choice(["😂", "🤣", "💀"])
            cand = f"{ang['titulo']} ({mod}) {emoji}"
            if not titulo_eh_repetido(cand, anteriores_norm):
                titulo_escolhido = cand
                if not texto_principal:
                    texto_principal = ang["faixa"]
                    subtitulo = ang["sub"]
                break

    # Fallback final à prova de qualquer colisão
    if not titulo_escolhido:
        titulo_escolhido = f"Rindo demais #{indice} 😂"
        if not texto_principal:
            texto_principal = "PERDI TUDO NESSE VÍDEO"
            subtitulo = "Espere até ver o desfecho 😂"

    # Garantia de título pequeno e visível (máx 34 caracteres na base antes de #shorts)
    if len(titulo_escolhido) > 55:
        titulo_escolhido = titulo_escolhido[:55].rsplit(" ", 1)[0]

    # Título no estilo comentário de amigo (com emoji), não tudo em maiúsculas
    if titulo_ia and titulo_escolhido == titulo_ia:
        pass
    else:
        titulo_escolhido = titulo_escolhido[:1].upper() + titulo_escolhido[1:].lower() if titulo_escolhido.isupper() else titulo_escolhido
    titulo = titulo_escolhido  # igual aos que viralizaram: sem hashtag no título

    hashtags_bloco = "#shorts #humor #memes"

    resumo_cena = _EXTRA_IA.get("descricao") or f"{texto_principal.capitalize()}!"
    # Descrição curtinha, igual aos vídeos que viralizaram (sem promessas que o vídeo não tem)
    descricao = (
        f"{titulo_escolhido}\n\n"
        f"😂 {resumo_cena}\n\n"
        f"{hashtags_bloco}"
    )

    tags_cena = [t for t in _EXTRA_IA.get("tags", []) if t]
    tags = tags_cena + [
        "shorts", "short", "youtube shorts", "humor", "comedia", "comédia",
        "memes", "memes brasil", "videos engraçados", "vídeos engraçados",
        "tente não rir", "risadas", "engraçado", "viral", "vídeo viral",
        "piadas", "meme", "memes engraçados", "comédia brasil"
    ]

    return titulo, descricao, tags, texto_principal, subtitulo

def upload_youtube(video_path, thumb_path, titulo, descricao, tags):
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
    
    clean_title = html_lib.unescape(titulo).replace("<", "").replace(">", "").strip()
    if len(clean_title) > 95:
        clean_title = clean_title[:90].rsplit(" ", 1)[0]
        if "#shorts" not in clean_title.lower():
            clean_title += " #shorts"
    if len(clean_title) > 100:
        clean_title = clean_title[:95]

    body = {
        "snippet": {
            "title": clean_title,
            "description": html_lib.unescape(descricao),
            "tags": tags,
            "categoryId": "23", # 23 = Comedy no YouTube
            "defaultLanguage": "pt-BR",       # título e descrição em português do Brasil
            "defaultAudioLanguage": "pt-BR"   # áudio em português: YouTube entrega pro público brasileiro
        },
        "status": {
            "privacyStatus": os.getenv("YOUTUBE_PRIVACY_STATUS", "public"),
            "selfDeclaredMadeForKids": False
        }
    }
    
    print(f"Iniciando publicação no YouTube Shorts: {clean_title}")
    media = MediaFileUpload(video_path, chunksize=-1, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = request.execute()
    
    video_id = response.get("id")
    url_final = f"https://youtube.com/shorts/{video_id}"
    print(f"Sucesso absoluto! Vídeo postado no YouTube: {url_final}")
    
    if os.path.exists(thumb_path):
        try:
            print("Aplicando thumbnail personalizada...")
            media_thumb = MediaFileUpload(thumb_path, mimetype="image/jpeg")
            youtube.thumbnails().set(videoId=video_id, media_body=media_thumb).execute()
            print("Thumbnail personalizada aplicada com sucesso!")
        except Exception as e:
            print(f"Aviso ao enviar thumbnail: {e}")

    # Comentário do próprio canal pra puxar conversa (o YouTube não deixa fixar pela API; fixa no app)
    try:
        perguntas = [
            "Qual foi a melhor parte pra você? 😂 Comenta aí!",
            "Você teria reagido igual? 🤣 Conta aqui embaixo!",
            "Marca aquele amigo que faria isso 💀",
            "De 0 a 10, quanto você riu? 😂",
            "Já aconteceu algo assim com você? Conta aí 👇",
            "Assistiu mais de uma vez também? 🤣",
            "Qual nome você daria pra esse vídeo? 😂 Comenta!",
            "Quem aí riu no final? 💀👇",
        ]
        texto_coment = random.choice(perguntas)
        youtube.commentThreads().insert(part="snippet", body={
            "snippet": {"videoId": video_id, "topLevelComment": {"snippet": {"textOriginal": texto_coment}}}
        }).execute()
        print(f"Comentário do canal publicado: {texto_coment}")
    except Exception as e:
        print(f"Aviso: não deu pra comentar no vídeo (a conta do YouTube pode precisar de permissão de comentar): {e}")

    return video_id, url_final

# ==========================================
# EXECUÇÃO PRINCIPAL
# ==========================================
def main():
    parser = argparse.ArgumentParser(description="Publicador Automático de Humor do Kwai para YouTube Shorts")
    parser.add_argument("--user", default=KWAI_USER_PADRAO, help="Nome de usuário do Kwai a monitorar")
    parser.add_argument("--force", action="store_true", help="Força postagem mesmo se já postado")
    parser.add_argument("--teste", action="store_true", help="Gera o vídeo pronto mas NÃO publica no YouTube")
    parser.add_argument("--novos", action="store_true", help="Só posta vídeo que acabou de sair no Kwai (últimas horas)")
    args = parser.parse_args()

    historico = carregar_historico()
    if "postados_kwai" not in historico:
        historico["postados_kwai"] = []
    if "uploads_youtube" not in historico:
        historico["uploads_youtube"] = []

    if args.user and args.user != KWAI_USER_PADRAO:
        perfis = [args.user]
    else:
        perfis = KWAI_PERFIS_POOL

    def calcular_velocidade_viral(v):
        import time
        likes = int(v.get("like_count") or 0)
        comments = int(v.get("comment_count") or 0)
        views = int(v.get("view_count") or 0)
        ts = int(v.get("timestamp") or 0) / 1000.0
        now = time.time()
        age_hours = max(0.5, (now - ts) / 3600.0) if ts > 0 else 48.0
        
        # Pontuação de engajamento total
        engajamento = (likes * 2) + (comments * 5) + int(views / 40)
        
        # Se for recente (menos de 72h), dá bônus violento de velocidade viral
        if age_hours <= 72.0:
            velocidade = engajamento / age_hours
            bonus_recente = 1000.0 if age_hours <= 24.0 else 500.0
            return velocidade + bonus_recente
        else:
            # Vídeo antigo: penaliza a velocidade para priorizar o que acabou de sair
            return engajamento / max(72.0, age_hours)

    candidatos = []
    for perfil in perfis:
        vids = extrair_videos_kwai(perfil)
        if not vids:
            continue
        vids_desfixados = [v for v in vids if not v.get("profile_user_top")]
        lista = vids_desfixados if vids_desfixados else vids
        novos_do_perfil = []
        for v in lista:
            pid = str(v.get("photo_id"))
            if args.force or (pid not in historico["postados_kwai"]):
                v["_perfil_origem"] = perfil
                novos_do_perfil.append(v)
        if novos_do_perfil:
            print(f"Encontrados {len(novos_do_perfil)} vídeos inéditos no perfil @{perfil}!")
            candidatos.extend(novos_do_perfil)

    def tem_legenda_util(v):
        # O Kwai às vezes não entrega a legenda no download (vem só "..." ou vazia).
        # Vídeos com legenda de verdade viram títulos e faixas certinhos, então têm prioridade.
        txt = html_lib.unescape((v.get("coverCaption") or "") + " " + (v.get("caption") or ""))
        txt = re.sub(r"[#@]\w+", " ", txt)
        txt = re.sub(r"[^\w\sáéíóúâêîôûãõçÁÉÍÓÚÂÊÎÔÛÃÕÇ?!,.]", " ", txt)
        palavras = [p for p in txt.split() if len(p) >= 2 and any(ch.isalpha() for ch in p)]
        return len(palavras) >= 2 and len(" ".join(palavras)) >= 8

    candidatos.sort(key=lambda v: (1 if tem_legenda_util(v) else 0, calcular_velocidade_viral(v)), reverse=True)
    com_legenda = sum(1 for v in candidatos if tem_legenda_util(v))
    print(f"Candidatos com legenda legível do Kwai: {com_legenda} de {len(candidatos)} (esses vão primeiro).")
    if candidatos:
        top_cand = candidatos[0]
        score_v = calcular_velocidade_viral(top_cand)
        print(f">> Top 1 explosão recente selecionado: Perfil @{top_cand.get('_perfil_origem')}, Likes: {top_cand.get('like_count')}, Views: {top_cand.get('view_count')}, Velocidade: {score_v:.1f} pts")

    if args.novos:
        import time as _t
        limite = _t.time() - JANELA_NOVOS_HORAS * 3600
        candidatos = [v for v in candidatos if int(v.get("timestamp") or 0) / 1000.0 >= limite]
        # No modo "vídeo novo" o mais recente vai primeiro
        candidatos.sort(key=lambda v: int(v.get("timestamp") or 0), reverse=True)
        print(f"Modo vídeo novo: {len(candidatos)} vídeo(s) postado(s) no Kwai nas últimas {JANELA_NOVOS_HORAS}h ainda não publicados.")

    if not args.teste:
        hoje = datetime.now().strftime("%Y-%m-%d")
        feitos_hoje = sum(1 for u in historico.get("uploads_youtube", []) if str(u.get("data", "")).startswith(hoje))
        ultimos = [u.get("data") for u in historico.get("uploads_youtube", []) if u.get("data")]
        if ultimos:
            try:
                horas = (datetime.now() - datetime.fromisoformat(max(ultimos))).total_seconds() / 3600
                if horas < INTERVALO_MIN_HORAS:
                    print(f"Último Short foi há {horas:.1f}h (mínimo {INTERVALO_MIN_HORAS}h entre posts). Espera a próxima checagem.")
                    sys.exit(0)
            except Exception:
                pass
        if feitos_hoje >= LIMITE_POSTS_DIA:
            print(f"Já foram {feitos_hoje} Shorts hoje (limite {LIMITE_POSTS_DIA}, cota do YouTube). Fica pro próximo dia.")
            sys.exit(0)

    if not candidatos:
        print("Nenhum vídeo novo/inédito encontrado nos perfis monitorados no momento.")
        sys.exit(0)

    # Seleciona o vídeo mais recente que passe em todos os filtros de segurança e qualidade
    video_escolhido = None
    raw_path = None
    textos_autorais = None

    for vid in candidatos:
        pid = str(vid.get("photo_id"))
        if not args.force and (pid in historico["postados_kwai"]):
            continue

        print(f"\n--- Avaliando candidato Kwai ID {pid} ---")

        # 0. Filtro Rígido: Apenas HUMOR / MEMES (Rejeita Novelas, Romance, Doramas e Dramas)
        cap_cand = (vid.get("caption") or "") + " " + (vid.get("coverCaption") or "")
        cap_cand_lower = cap_cand.lower()
        termos_bloqueados = [
            "novela", "romance", "dorama", "casal", "beijo", "traicao", "traição",
            "drama", "emocionante", "triste", "mininovela", "capitulo", "episodio",
            "capítulo", "episódio", "namorado", "namorada", "filmes", "series", "séries", "cenasdefilme",
            "musica", "música", "clipe", "clip", "cantor", "cantora", "sertanejo", "funk", "pagode",
            "forro", "forró", "letra", "status", "tipografia", "louvor", "gospel", "trap", "rap",
            "cover", "show", "violao", "violão", "acustico", "acústico", "hit", "audio oficial",
            "áudio oficial", "saudade", "eutocomsaudade", "motivação", "motivacional", "treino",
            "academia", "lutesempre", "vivaavida", "animenaruto", "poesia",
            # TV, programas, filmes e streaming (os que mais geram reivindicação de direitos)
            "globo", "globoplay", "sbt", "record", "band ", "bbb", "big brother", "afazenda", "a fazenda",
            "programa", "ratinho", "faustao", "faustão", "domingao", "domingão", "huck", "silvio santos",
            "jornal", "reality", "filme", "movie", "netflix", "prime video", "disney", "hbo", "serie ",
            "série", "trecho", "cena de", "cenas de", "telenovela", "malhacao", "malhação", "chaves",
            "anime", "desenho", "copa", "futebol", "gol ", "golaço", "jogo do", "brasileirao", "brasileirão",
            "remix", "spotify", "lyrics", "mv "
        ]
        if any(tn in cap_cand_lower for tn in termos_bloqueados):
            print(f"DESCARTE AUTOMÁTICO: Vídeo {pid} descartado por conter tema bloqueado (música/drama/status/novela): {cap_cand[:50]}.")
            if pid not in historico["postados_kwai"]:
                historico["postados_kwai"].append(pid)
            continue

        # 1. Filtro Preventivo de Crianças nos Metadados
        tem_crianca_meta, motivo_meta = curadoria_ia.verificar_metadados_tem_crianca(vid)
        if tem_crianca_meta:
            print(f"DESCARTE AUTOMÁTICO: Vídeo {pid} descartado pois envolve criança nos metadados: {motivo_meta}")
            if pid not in historico["postados_kwai"]:
                historico["postados_kwai"].append(pid)
            historico.setdefault("descartados_crianca", []).append({
                "photo_id": pid,
                "motivo": motivo_meta,
                "timestamp": datetime.now().isoformat()
            })
            salvar_historico(historico)
            continue

        # 2. Download para verificação visual e processamento
        try:
            cand_raw = baixar_video_kwai(vid, "/tmp/kwai_raw.mp4")
        except Exception as e:
            print(f"Erro ao baixar candidato {pid}: {e}. Tentando próximo vídeo...")
            continue

        # 2.1. Trava Rígida de Duração para Shorts (máximo 58 segundos)
        # Evita vídeos longos que viram vídeo normal e sofrem bloqueio de direitos autorais no mundo todo
        duracao_cand = obter_duracao_video(cand_raw)
        print(f"Duração do candidato {pid}: {duracao_cand:.1f}s")
        if duracao_cand > 58.0 or duracao_cand < 6.0:
            print(f"DESCARTE AUTOMÁTICO: Duração inválida para Shorts ({duracao_cand:.1f}s). Limite: 6s a 58s.")
            if pid not in historico["postados_kwai"]:
                historico["postados_kwai"].append(pid)
            salvar_historico(historico)
            if os.path.exists(cand_raw):
                os.remove(cand_raw)
            continue

        # 2.2. Filtro de TV/filme/streaming pela tela (logo ou texto de emissora)
        if video_tem_marca_tv(cand_raw):
            print(f"DESCARTE AUTOMÁTICO: Vídeo {pid} parece ser de TV/filme/streaming (risco de direitos autorais).")
            if pid not in historico["postados_kwai"]:
                historico["postados_kwai"].append(pid)
            salvar_historico(historico)
            if os.path.exists(cand_raw):
                os.remove(cand_raw)
            continue

        # Vídeos liberados manualmente pelo dono pulam só o filtro de criança (os outros filtros continuam)
        liberado_manual = pid in historico.get("liberados_manual", [])
        if liberado_manual:
            print(f"Vídeo {pid} liberado manualmente pelo dono: pulando filtro de criança.")

        # 3. Filtro Visual e OCR de Crianças no Conteúdo do Vídeo
        print("Executando varredura visual e OCR contra presença de crianças no vídeo...")
        tem_crianca_vis, motivo_vis = (False, "") if liberado_manual else curadoria_ia.detectar_crianca_no_video(cand_raw)
        if tem_crianca_vis:
            print(f"DESCARTE AUTOMÁTICO: Vídeo {pid} descartado pois foi detectada criança na cena: {motivo_vis}")
            if pid not in historico["postados_kwai"]:
                historico["postados_kwai"].append(pid)
            historico.setdefault("descartados_crianca", []).append({
                "photo_id": pid,
                "motivo": motivo_vis,
                "timestamp": datetime.now().isoformat()
            })
            salvar_historico(historico)
            if os.path.exists(cand_raw):
                try:
                    os.remove(cand_raw)
                except Exception:
                    pass
            continue

        # 3.1. UM pedido só ao Gemini, assistindo e escutando o vídeo inteiro: criança, música com
        # direitos, TV/novela/filme/esporte, conteúdo proibido, logos, e já traz título, faixa,
        # descrição e tags. Antes eram 3 pedidos separados; assim a cota grátis rende bem mais.
        titulos_ant_seg = [u.get("titulo") for u in historico.get("uploads_youtube", []) if u.get("titulo")]
        decisao_seg, limpo_seg, motivo_seg = seguranca_ia.checar_e_limpar(
            cand_raw, titulos_anteriores=titulos_ant_seg, ignorar_crianca=liberado_manual)
        if decisao_seg == "erro":
            print(f"PULANDO vídeo {pid}: checagem do Gemini indisponível ({motivo_seg}). Não posto sem checar.")
            if os.path.exists(cand_raw):
                try:
                    os.remove(cand_raw)
                except Exception:
                    pass
            break  # Gemini fora do ar ou sem cota: não posta nada nesta rodada
        if decisao_seg == "crianca":
            print(f"DESCARTE AUTOMÁTICO: Vídeo {pid} descartado pelo Gemini (possível menor): {motivo_seg}")
            if pid not in historico["postados_kwai"]:
                historico["postados_kwai"].append(pid)
            historico.setdefault("descartados_crianca", []).append({
                "photo_id": pid,
                "motivo": motivo_seg,
                "timestamp": datetime.now().isoformat()
            })
            salvar_historico(historico)
            if os.path.exists(cand_raw):
                try:
                    os.remove(cand_raw)
                except Exception:
                    pass
            continue
        if decisao_seg == "descartar" and pid in historico.get("liberados_direitos_manual", []):
            print(f"Vídeo {pid} liberado manualmente pelo dono: ignorando descarte anti-strike ({motivo_seg}).")
            decisao_seg = "ok"
        if decisao_seg == "descartar":
            print(f"DESCARTE AUTOMÁTICO (anti-strike): Vídeo {pid}: {motivo_seg}")
            if pid not in historico["postados_kwai"]:
                historico["postados_kwai"].append(pid)
            historico.setdefault("descartados_direitos", []).append({
                "photo_id": pid, "motivo": motivo_seg, "timestamp": datetime.now().isoformat()})
            historico["descartados_direitos"] = historico["descartados_direitos"][-200:]
            salvar_historico(historico)
            if os.path.exists(cand_raw):
                try:
                    os.remove(cand_raw)
                except Exception:
                    pass
            continue
        if limpo_seg and limpo_seg != cand_raw:
            print(f"Vídeo {pid} limpo pela checagem anti-strike: {motivo_seg}")
            cand_raw = limpo_seg

        # 4. Auditoria de Direitos e Originalidade
        print("Iniciando auditoria preventiva de direitos e originalidade...")
        textos_cand = curadoria_ia.gerar_textos_autorais(vid)
        auditoria = curadoria_ia.auditar_direitos_e_originalidade(vid, tem_intro_autoral=True, tem_edicao_propria=True)
        print(f"Status da Auditoria: {auditoria['status']} ({auditoria['pontos_originalidade']} pts)")
        print(f"Parecer: {auditoria['parecer']}")

        if auditoria["status"] == "BLOQUEADO":
            print(f"ALERTA: Publicação cancelada pelo sistema de auditoria: {auditoria['parecer']}")
            if pid not in historico["postados_kwai"]:
                historico["postados_kwai"].append(pid)
            historico.setdefault("bloqueados", []).append({
                "photo_id": pid,
                "motivos": auditoria["motivos"],
                "parecer": auditoria["parecer"],
                "timestamp": auditoria["timestamp"]
            })
            salvar_historico(historico)
            if os.path.exists(cand_raw):
                try:
                    os.remove(cand_raw)
                except Exception:
                    pass
            continue

        # Candidato 100% aprovado!
        video_escolhido = vid
        raw_path = cand_raw
        textos_autorais = textos_cand
        break

    if not video_escolhido:
        print("Nenhum vídeo aprovado nos filtros de segurança desta rodada. Aguardando novas postagens no Kwai.")
        sys.exit(0)

    pid = str(video_escolhido.get("photo_id"))
    print(f"\n>> Vídeo APROVADO para publicação: ID {pid}")

    # 3. Metadados e Legenda Engraçada de acordo com o vídeo
    titulos_ant = [u.get("titulo") for u in historico.get("uploads_youtube", []) if u.get("titulo")]
    for pub in historico.get("publicados", []):
        if isinstance(pub, dict) and pub.get("titulo"):
            titulos_ant.append(pub.get("titulo"))
    metadados = gerar_metadados_humor(video_escolhido, len(historico["postados_kwai"]) + 1, raw_path=raw_path, titulos_anteriores=titulos_ant)
    if metadados is None:
        print(f"SEM TÍTULO DO VÍDEO: o Gemini não criou um título inédito sobre este vídeo, então NÃO vou postar. "
              f"O vídeo {pid} não foi marcado como usado e será tentado de novo na próxima rodada.")
        sys.exit(0)
    titulo, descricao, tags, texto_principal, subtitulo = metadados
    print(f"Título: {titulo}")
    print(f"Texto Faixa Principal: {texto_principal}")
    print(f"Subtítulo / Contexto: {subtitulo}")
    print(f"Tags: {tags}")

    # 4. Edição Profissional: piada requadrada com faixa e gancho
    _com_reacao = str(video_escolhido.get("_perfil_origem") or "").lstrip("@").lower() in PERFIS_COM_REACAO
    video_base = remover_marca_dagua(raw_path) if _com_reacao else raw_path  # tira o @NANDOLUQUINHA
    final_path = editar_video_shorts(
        video_base,
        "/tmp/kwai_shorts.mp4",
        texto_principal=texto_principal,
        subtitulo=subtitulo,
        com_reacao=_com_reacao,
    )

    # 5. Narração original: o Gemini assiste o vídeo editado e comenta do começo ao fim,
    #    sempre com a mesma voz e com falas que o canal nunca usou antes
    final_path, falas_usadas = narracao_ia.narrar_video(final_path, historico)
    if not falas_usadas:
        # Plano B: se a IA não funcionar (ex.: cota grátis do dia acabou), posta mesmo assim,
        # sem narração, mas com a risada original reforçada e a música sumindo na hora dela.
        print("SEM NARRAÇÃO: a IA não funcionou agora (provavelmente a cota grátis do dia acabou). "
              "Vou postar o vídeo sem narração mesmo, com a risada original reforçada.")
        final_path = narracao_ia.preparar_sem_narracao(final_path)
    # Loop: acaba logo depois do desfecho e emenda no gancho do começo (mais replays)
    # nunca corta antes da bancada terminar de rir (o rapaz da 1ª conta)
    final_path = narracao_ia.cortar_para_loop(final_path, dur_minima=max(8.0, (_FIM_REACAO or 0) + 0.3) if _com_reacao else 8.0)
    final_path, musica_usada = narracao_ia.aplicar_musica(final_path, historico=historico)
    if musica_usada:
        historico.setdefault("musicas_usadas", []).append(musica_usada)
        historico["musicas_usadas"] = historico["musicas_usadas"][-20:]
    # Volume final no padrão do YouTube: risada original e falas bem audíveis
    final_path = narracao_ia.normalizar_volume(final_path)

    # 4. Thumbnail
    thumb_path = extrair_thumbnail(final_path, "/tmp/thumb_humor.jpg")
    print(f"Título: {titulo}")
    print(f"Tags: {tags}")

    # Modo teste: só salva o vídeo pronto pra conferir, sem publicar
    if args.teste:
        import shutil
        os.makedirs("saida_teste", exist_ok=True)
        shutil.copy(final_path, "saida_teste/video_teste.mp4")
        with open("saida_teste/info.txt", "w", encoding="utf-8") as f:
            f.write(f"Título: {titulo}\nFalas: {falas_usadas}\nMúsica: {musica_usada}\nKwai: {pid}\n")
        print(f"MODO TESTE: vídeo salvo em saida_teste/video_teste.mp4 (não publicado). Título: {titulo}")
        return

    # 5. Upload no YouTube
    video_id, url_final = upload_youtube(final_path, thumb_path, titulo, descricao, tags)

    # 6. Atualização de Histórico
    historico["postados_kwai"].append(pid)
    historico["uploads_youtube"].append({
        "photo_id": pid,
        "youtube_id": video_id,
        "url": url_final,
        "titulo": titulo,
        "falas": falas_usadas,
        "data": datetime.now().isoformat()
    })
    if falas_usadas:
        historico.setdefault("falas_narracao", []).extend(falas_usadas)
    salvar_historico(historico)
    print(f"Rotina concluída com êxito! Vídeo no ar: {url_final}")

if __name__ == "__main__":
    main()
