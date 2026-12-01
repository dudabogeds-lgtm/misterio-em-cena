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
import random
import argparse
import subprocess
import urllib.request

HISTORICO_ARQUIVO = "historico.json"
KWAI_USER_PADRAO = "somemes08"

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

def detectar_regiao_meme(video_path):
    """
    Detecta se o vídeo baixado do Kwai possui tela dividida (com pessoa rindo,
    apresentador ou legenda externa) e recorta com precisão cirúrgica apenas
    a cena engraçada (o meme original), eliminando a pessoa rindo do topo ou da base.
    """
    try:
        from PIL import Image
        import numpy as np
        
        f1_path = "/tmp/det_frame_1.jpg"
        f2_path = "/tmp/det_frame_2.jpg"
        subprocess.run(["ffmpeg", "-y", "-ss", "1", "-i", video_path, "-vframes", "1", f1_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["ffmpeg", "-y", "-ss", "3", "-i", video_path, "-vframes", "1", f2_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
        if not (os.path.exists(f1_path) and os.path.exists(f2_path)):
            return None
            
        im1 = np.array(Image.open(f1_path))
        im2 = np.array(Image.open(f2_path))
        h, w, _ = im1.shape
        
        diff = np.abs(im1.astype(float) - im2.astype(float)).mean(axis=2)
        
        # Procura por linhas de divisão horizontais entre 25% e 75% da altura
        min_y = int(h * 0.25)
        max_y = int(h * 0.75)
        row_diff = np.abs(im1[min_y+1:max_y+1, :, :].astype(float) - im1[min_y:max_y, :, :].astype(float)).mean(axis=(1,2))
        best_split_rel = np.argmax(row_diff)
        split_y = min_y + best_split_rel
        split_strength = row_diff[best_split_rel]
        
        top_motion = diff[:split_y, :].mean()
        bot_motion = diff[split_y:, :].mean()
        
        print(f"Análise de split screen: linha em y={split_y} (força={split_strength:.1f}) | Movimento Topo={top_motion:.2f} | Base={bot_motion:.2f}")
        
        # Se houver corte divisor evidente:
        # Nos vídeos do Kwai (@somemes08), a pessoa reagindo/falando fica SEMPRE no TOPO (0..split_y).
        # O meme puro e engraçado fica SEMPRE na parte INFERIOR (split_y..h).
        if split_strength > 10:
            print(f"-> Divisão identificada em y={split_y} (força={split_strength:.1f})! Cortando fora a pessoa rindo do topo e isolando o meme puro da base ({split_y}..{h}).")
            cw = w - (w % 2)
            ch = (h - split_y) - ((h - split_y) % 2)
            return (0, split_y, cw, ch)
    except Exception as e:
        print(f"Aviso na detecção automática de região de meme: {e}")
        
    return None

def editar_video_shorts(input_path, output_path="video_shorts_final.mp4", texto_gancho=""):
    """
    Edita o vídeo para YouTube Shorts no formato profissional Split-Screen sincronizado:
    - Topo (720x580): Vídeo principal do meme com zoom e cores calibradas.
    - Centro (720x120): Faixa profissional de ponta a ponta com legenda chamativa amarela.
    - Base (720x580): Rapaz acompanhando o vídeo com atenção e caindo na risada no momento certo (final/clímax).
    - Áudio: Preserva 100% o áudio e timing original do vídeo.
    - Duração: Corta exatamente no final do meme original (-shortest).
    """
    print(f"Processando edição profissional Split-Screen sincronizada (Gancho: '{texto_gancho}')...")
    
    # 1. Preparar texto para a faixa central
    import textwrap
    frase_limpa = (texto_gancho or "QUANDO VOCE MENOS ESPERA KKKK").upper().strip()
    # Remove emojis e caracteres incompatíveis com a fonte no drawtext (evita retângulos)
    frase_limpa = "".join(c for c in frase_limpa if c.isalnum() or c in " .,!?-_:;")
    frase_limpa = re.sub(r"\s+", " ", frase_limpa).strip()
    linhas = textwrap.wrap(frase_limpa, width=28)
    texto_formatado = chr(10).join(linhas[:3])
    txt_temp_file = "/tmp/middle_text.txt"
    with open(txt_temp_file, "w", encoding="utf-8") as tf:
        tf.write(texto_formatado)
        
    font_arg = ""
    for fp in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 
                "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]:
        if os.path.exists(fp):
            font_arg = f"fontfile={fp}:"
            break

    # 2. Obter duração do meme para sincronizar a risada no clímax final
    try:
        dur_cmd = [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", input_path
        ]
        dur = float(subprocess.check_output(dur_cmd).decode().strip())
    except Exception as e:
        print(f"Aviso ao obter duração: {e}. Usando padrão 20s.")
        dur = 20.0

    laugh_dur = min(6.5, max(3.5, dur * 0.25))
    watch_dur = max(0.5, dur - laugh_dur)
    print(f"Sincronização: Acompanhando por {watch_dur:.1f}s | Risada no final por {laugh_dur:.1f}s")

    reaction_path = os.path.join(os.path.dirname(__file__), "assets", "reacao_rindo.mp4")
    if not os.path.exists(reaction_path):
        reaction_path = "assets/reacao_rindo.mp4"
        
    # Detecta e isola a cena engraçada pura, removendo pessoas rindo adicionadas em outras redes
    crop_info = detectar_regiao_meme(input_path)
    if crop_info:
        cx, cy, cw, ch = crop_info
        print(f"Aplicando recorte cirúrgico: meme puro isolado ({cw}x{ch} em x={cx}, y={cy})")
        crop_prefix = f"crop={cw}:{ch}:{cx}:{cy},"
    else:
        crop_prefix = ""

    if os.path.exists(reaction_path):
        print(f"Usando vídeo de reação do rapaz rindo: {reaction_path}")
        # Layout Full HD 1080x1920 profissional: Topo (1080x870), Faixa central (1080x180), Reação (1080x870)
        filter_complex = (
            # Topo: Rapaz de fone reagindo (atento no início e rindo alto no clímax)
            f"[1:v]trim=start=0.0:end=7.6,setpts=PTS-STARTPTS,loop=loop=-1:size=456:start=0,trim=duration={watch_dur:.2f},setpts=PTS-STARTPTS[top_w];"
            f"[1:v]trim=start=7.8:end=14.3,setpts=PTS-STARTPTS,loop=loop=-1:size=390:start=0,trim=duration={laugh_dur:.2f},setpts=PTS-STARTPTS[top_l];"
            "[top_w][top_l]concat=n=2:v=1:a=0,scale=1080:870:force_original_aspect_ratio=increase,crop=1080:870:(in_w-1080)/2:0[top];"
            # Meio: Faixa profissional com legenda amarela de alto contraste
            "color=c=0x111114:s=1080x180[mid];"
            f"[mid]drawtext={font_arg}textfile='{txt_temp_file}':fontcolor=0xFFEE00:fontsize=44:x=(w-text_w)/2:y=(h-text_h)/2:borderw=3:bordercolor=black:line_spacing=10[mid_txt];"
            # Embaixo: Cena do meme limpa, com ajuste fino de cor e fundo desfocado
            f"[0:v]{crop_prefix}split=2[main][bg];"
            "[bg]scale=1080:870:force_original_aspect_ratio=increase,crop=1080:870,boxblur=25:5[bg_blur];"
            "[main]scale=1080:870:force_original_aspect_ratio=decrease,eq=contrast=1.06:saturation=1.10[fg];"
            "[bg_blur][fg]overlay=(W-w)/2:(H-h)/2[bot];"
            # Montagem final: Reação no Topo, Legenda no Meio, Meme Embaixo
            "[top][mid_txt][bot]vstack=inputs=3[outv]"
        )
        cmd = [
            "ffmpeg", "-y",
            "-i", input_path,
            "-i", reaction_path,
            "-filter_complex", filter_complex,
            "-map", "[outv]",
            "-map", "0:a?",
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "20",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "192k",
            "-ar", "44100",
            "-shortest",
            output_path
        ]
    else:
        print("Aviso: reaction_path não encontrado, usando edição dinâmica padrão com legenda.")
        vf = (
            "scale=768:1366:force_original_aspect_ratio=increase,"
            "crop=720:1280:(in_w-720)/2:(in_h-1280)/2,"
            "eq=contrast=1.06:saturation=1.12:brightness=0.01,"
            f"drawtext={font_arg}textfile='{txt_temp_file}':fontcolor=yellow:fontsize=36:x=(w-text_w)/2:y=140:box=1:boxcolor=black@0.75:boxborderw=14:borderw=2:bordercolor=black"
        )
        cmd = [
            "ffmpeg", "-y",
            "-i", input_path,
            "-vf", vf,
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "21",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "160k",
            "-ar", "44100",
            output_path
        ]

    subprocess.run(cmd, check=True)
    tam_mb = os.path.getsize(output_path) / (1024 * 1024)
    print(f"Vídeo renderizado com sucesso no formato Split-Screen: {output_path} ({tam_mb:.2f} MB)")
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
def gerar_metadados_humor(video_obj, indice=1):
    caption = (video_obj.get("caption") or "").strip()
    caption_clean = re.sub(r'#\w+', '', caption)
    caption_clean = re.sub(r'@\w+', '', caption_clean).strip()
    
    titulos_criativos = [
        "NÃO ACREDITO QUE ELE FEZ ISSO! 😂",
        "QUANDO VOCÊ MENOS ESPERA KKKKK 🤣",
        "O FINAL É O MELHOR DE TODOS! 😭😂",
        "EU TÔ PASSANDO MAL DE RIR KKKK 😂",
        "ESSA PASSOU DE TODOS OS LIMITES 🤣",
        "QUEM NUNCA PASSOU POR ISSO? 😂",
        "SOCORRO, NÃO CONSIGO PARAR DE RIR! 💀😂",
        "FOI DE ZERO A CEM MUITO RÁPIDO KKKK 😂",
        "O BRASILEIRO PRECISA SER ESTUDADO KKKK 🇧🇷😂",
        "EU NÃO TAVA ESPERANDO POR ESSE FINAL 😭🤣",
        "TENTE NÃO RIR COM ESSE VÍDEO KKKK 😂",
        "A CARA DELE NO FINAL FOI O AUGE 🤣"
    ]
    
    if caption_clean and len(caption_clean) >= 6 and caption_clean != "...":
        titulo_base = caption_clean[:65].strip()
    else:
        titulo_base = random.choice(titulos_criativos)
        
    titulo = f"{titulo_base} #shorts"
    descricao = (
        f"{titulo_base}\n\n"
        f"Os vídeos mais engraçados e os melhores memes da internet todos os dias!\n"
        f"Deixe seu like e inscreva-se para mais risadas diárias.\n\n"
        f"#shorts #humor #comedia #memes #engraçado #risos #comédia #viral #videosengracados"
    )
    tags = [
        "shorts", "humor", "comedia", "memes", "engraçado", "viral",
        "risadas", "tente nao rir", "meme brasil", "videos engraçados",
        "comédia", "kwai", "tik tok"
    ]
    
    # Frase gancho para a faixa central entre os dois vídeos
    if caption_clean and len(caption_clean) >= 6 and caption_clean != "...":
        frase_gancho = caption_clean[:55].strip()
    else:
        frase_gancho = titulo_base
        
    return titulo, descricao, tags, frase_gancho

# ==========================================
# UPLOAD NO YOUTUBE (DATA API V3)
# ==========================================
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
    
    clean_title = titulo.replace("<", "").replace(">", "").strip()
    if len(clean_title) > 95:
        clean_title = clean_title[:90].rsplit(" ", 1)[0]
        if "#shorts" not in clean_title.lower():
            clean_title += " #shorts"
    if len(clean_title) > 100:
        clean_title = clean_title[:95]

    body = {
        "snippet": {
            "title": clean_title,
            "description": descricao,
            "tags": tags,
            "categoryId": "23" # 23 = Comedy no YouTube
        },
        "status": {
            "privacyStatus": os.getenv("YOUTUBE_PRIVACY_STATUS", "unlisted"),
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
            
    return video_id, url_final

# ==========================================
# EXECUÇÃO PRINCIPAL
# ==========================================
def main():
    parser = argparse.ArgumentParser(description="Publicador Automático de Humor do Kwai para YouTube Shorts")
    parser.add_argument("--user", default=KWAI_USER_PADRAO, help="Nome de usuário do Kwai a monitorar")
    parser.add_argument("--force", action="store_true", help="Força postagem mesmo se já postado")
    args = parser.parse_args()

    historico = carregar_historico()
    if "postados_kwai" not in historico:
        historico["postados_kwai"] = []
    if "uploads_youtube" not in historico:
        historico["uploads_youtube"] = []

    videos = extrair_videos_kwai(args.user)
    if not videos:
        print("Nenhum vídeo encontrado no momento.")
        sys.exit(0)

    # Ignora vídeos fixados antigos (profile_user_top = True) e ordena sempre pelos mais recentes primeiro
    videos_desfixados = [v for v in videos if not v.get("profile_user_top")]
    if videos_desfixados:
        videos_desfixados.sort(key=lambda x: int(x.get("timestamp") or 0), reverse=True)
        candidatos = videos_desfixados
    else:
        candidatos = sorted(videos, key=lambda x: int(x.get("timestamp") or 0), reverse=True)

    # Seleciona o vídeo mais recente que ainda não foi postado
    video_escolhido = None
    for vid in candidatos:
        pid = str(vid.get("photo_id"))
        if args.force or (pid not in historico["postados_kwai"]):
            video_escolhido = vid
            break

    if not video_escolhido:
        print("Todos os vídeos recentes do perfil já foram postados! Aguardando novas postagens no Kwai.")
        sys.exit(0)

    pid = str(video_escolhido.get("photo_id"))
    print(f"Vídeo selecionado para postagem: ID {pid}")

    # 1. Download
    raw_path = baixar_video_kwai(video_escolhido, "/tmp/kwai_raw.mp4")

    # 2. Metadados e Legenda Engraçada de acordo com o vídeo
    titulo, descricao, tags, frase_gancho = gerar_metadados_humor(video_escolhido, len(historico["postados_kwai"]) + 1)
    print(f"Título: {titulo}")
    print(f"Legenda Central (Gancho): {frase_gancho}")
    print(f"Tags: {tags}")

    # 3. Edição Profissional Split-Screen (Vídeo em cima, Legenda no meio, Rapaz rindo embaixo)
    final_path = editar_video_shorts(raw_path, "/tmp/kwai_shorts.mp4", texto_gancho=frase_gancho)

    # 4. Thumbnail
    thumb_path = extrair_thumbnail(final_path, "/tmp/thumb_humor.jpg")
    print(f"Título: {titulo}")
    print(f"Tags: {tags}")

    # 5. Upload no YouTube
    video_id, url_final = upload_youtube(final_path, thumb_path, titulo, descricao, tags)

    # 6. Atualização de Histórico
    historico["postados_kwai"].append(pid)
    historico["uploads_youtube"].append({
        "photo_id": pid,
        "youtube_id": video_id,
        "url": url_final,
        "titulo": titulo
    })
    salvar_historico(historico)
    print(f"Rotina concluída com êxito! Vídeo no ar: {url_final}")

if __name__ == "__main__":
    main()
