#!/usr/bin/env python3
"""
Compilação Diária de Vídeos Longos (7 a 8 minutos)
- Coleta múltiplos vídeos recentes/inéditos do Kwai (@somemes08)
- Enquadra cada clipe na horizontal 16:9 (1920x1080) com fundo espelhado desfocado e centro nítido
- Aplica a faixa estilizada com mensagem engraçada e emojis de risada
- Une todos os clipes atingindo a duração de 7 a 8 minutos
- Gera metadados de alta retenção e thumbnail de compilação
- Realiza upload diário no YouTube (Não listado para revisão manual)
"""

import os
import curadoria_ia
import sys
import json
import time
import random
import subprocess
import urllib.request
from main import (
    carregar_historico,
    salvar_historico,
    extrair_videos_kwai,
    baixar_video_kwai,
    detectar_linha_divisoria,
    criar_faixa_central,
    gerar_metadados_humor,
    upload_youtube,
    YOUTUBE_PRIVACY_STATUS
)

DURACAO_MINIMA_SEGUNDOS = 420  # 7 minutos
DURACAO_MAXIMA_SEGUNDOS = 510  # 8.5 minutos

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
        return 25.0

def formatar_clipe_horizontal(input_path, output_path, texto_principal="", subtitulo=""):
    """
    Formata um clipe individual para o padrão 16:9 (1920x1080):
    - Fundo desfocado preenchendo as laterais 16:9
    - Vídeo nítido centralizado com proporção original
    - Faixa central com mensagem e emojis posicionada no meio
    - Normaliza áudio e vídeo para 30fps / AAC stereo para concatenação suave
    """
    banner_h = 90
    banner_y = 540 - (banner_h // 2)
    banner_path = f"/tmp/banner_{os.path.basename(output_path)}.png"
    
    # Faixa central dimensionada para o clipe central (~608x90)
    criar_faixa_central(texto_principal, subtitulo, out_path=banner_path, width=608, height=banner_h)
    
    # Monta o filtro:
    # 1. Clipes de fundo desfocados preenchendo 1920x1080
    # 2. Clipes em primeiro plano centralizados (altura 1080)
    # 3. Faixa central sobreposta
    filter_complex = (
        "[0:v]split=2[in_bg][in_fg];"
        "[in_bg]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,boxblur=25:5,eq=brightness=-0.15:contrast=1.05[bg];"
        "[in_fg]scale=-1:1080[fg_scaled];"
        f"[fg_scaled][1:v]overlay=0:{banner_y}[fg_bannered];"
        "[bg][fg_bannered]overlay=(W-w)/2:0:shortest=1[v]"
    )
    
    cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-i", banner_path,
        "-filter_complex", filter_complex,
        "-map", "[v]",
        "-map", "0:a?",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "22",
        "-r", "30",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "44100",
        "-ac", "2",
        output_path
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if os.path.exists(banner_path):
        os.remove(banner_path)
    return output_path

def gerar_metadados_compilacao(num_episodio=1):
    titulos = [
        f"TENTE NÃO RIR! Melhores Memes e Vídeos Engraçados da Internet #{num_episodio} 😂 (Impossível)",
        f"MEMES QUE VÃO SALVAR SEU DIA! Compilação de Humor #{num_episodio} 🤣",
        f"OS VÍDEOS MAIS ENGRAÇADOS DA SEMANA! Tente Não Rir #{num_episodio} 😭😂",
        f"O BRASILEIRO PRECISA SER ESTUDADO! Melhores Memes #{num_episodio} 🇧🇷🤣",
        f"IMPOSSÍVEL NÃO RIR COM ESSES VÍDEOS! Compilação Especial #{num_episodio} 💀😂",
        f"QUANDO VOCÊ ACHA QUE JÁ VIU DE TUDO! Melhores Momentos #{num_episodio} 🤣",
        f"SE VOCÊ RIR VOCÊ PERDE! Desafio do Riso #{num_episodio} 😂🔥"
    ]
    titulo = titulos[(num_episodio - 1) % len(titulos)]
    
    hashtags_bloco = (
        "#humor #comedia #memes #videosengracados #tentenaorir #compilacao #risos "
        "#engraçado #comédiabrasil #memesbrasil #memebr #rindomuito #gargalhadas "
        "#piadas #brasil #viral #melhoresmemes #humorbr #desafiodoriso"
    )
    
    descricao = (
        f"{titulo}\n\n"
        f"Prepare-se para dar muitas gargalhadas com a melhor seleção de memes e vídeos engraçados da internet!\n"
        f"Assista até o fim para ver os momentos mais hilários e comente qual foi o seu favorito.\n\n"
        f"👍 Se você deu risada, deixe o seu LIKE!\n"
        f"🔔 INSCREVA-SE no canal e ative o sininho para não perder nenhuma compilação diária!\n"
        f"💬 Qual minuto foi o mais engraçado pra você?\n\n"
        f"📌 Aviso de Direitos e Créditos:\n"
        f"Compilação feita para fins de humor e entretenimento.\n"
        f"Todos os créditos pertencem aos criadores originais dos vídeos.\n"
        f"Para solicitações de créditos ou remoção amigável, entre em contato via mensagem no canal.\n\n"
        f"{hashtags_bloco}"
    )
    
    tags = [
        "tente nao rir", "tente não rir", "videos engraçados", "vídeos engraçados",
        "memes", "memes brasil", "humor", "comedia", "comédia",
        "melhores memes", "compilacao de memes", "compilação de memes",
        "engraçado", "engracado", "meme brasil", "videos de humor",
        "risadas", "tente não rir impossivel", "se rir perde",
        "humor brasileiro", "momentos mais engraçados", "vídeos virais",
        "rindo alto", "piadas engraçadas", "compilacao humor"
    ]
    
    return titulo, descricao, tags

def main():
    print("=" * 60)
    print("INICIANDO PRODUÇÃO DO VÍDEO LONGO (COMPILAÇÃO 7-8 MINUTOS)")
    print(f"Status de Privacidade: {YOUTUBE_PRIVACY_STATUS}")
    print("=" * 60)
    
    historico = carregar_historico()
    if "uploads_longos" not in historico:
        historico["uploads_longos"] = []
        
    videos = extrair_videos_kwai("somemes08")
    if not videos:
        print("Nenhum vídeo retornado do perfil Kwai.")
        sys.exit(1)
        
    clipes_formatados = []
    duracao_acumulada = 0.0
    idx_clipe = 0
    
    # Baixa e formata clipes até bater a duração desejada (7 a 8 minutos)
    for vid in videos:
        if duracao_acumulada >= DURACAO_MINIMA_SEGUNDOS:
            break
            
        pid = str(vid.get("photo_id", f"clip_{idx_clipe}"))
        print(f"Processando clipe {idx_clipe+1}: ID {pid}...")
        
        # 1. Filtro Preventivo de Crianças nos Metadados
        tem_c_meta, motivo_meta = curadoria_ia.verificar_metadados_tem_crianca(vid)
        if tem_c_meta:
            print(f"DESCARTE: Clipe {pid} descartado da compilação ({motivo_meta}).")
            continue

        raw_clip = f"/tmp/raw_long_{idx_clipe}.mp4"
        try:
            baixar_video_kwai(vid, raw_clip)
        except Exception as e:
            print(f"Erro ao baixar clipe {pid}: {e}. Pulando...")
            continue

        # 2. Filtro Visual e OCR de Crianças no Vídeo
        tem_c_vis, motivo_vis = curadoria_ia.detectar_crianca_no_video(raw_clip)
        if tem_c_vis:
            print(f"DESCARTE: Clipe {pid} descartado da compilação ({motivo_vis}).")
            if os.path.exists(raw_clip):
                try:
                    os.remove(raw_clip)
                except Exception:
                    pass
            continue
            
        dur = obter_duracao_video(raw_clip)
        if dur < 3.0:
            continue
            
        # Gera frase para a faixa central do clipe
        _, _, _, t_prin, t_sub = gerar_metadados_humor(vid, idx_clipe)
        
        formatted_clip = f"/tmp/formatted_long_{idx_clipe}.mp4"
        try:
            formatar_clipe_horizontal(raw_clip, formatted_clip, texto_principal=t_prin, subtitulo=t_sub)
            dur_form = obter_duracao_video(formatted_clip)
            duracao_acumulada += dur_form
            clipes_formatados.append(formatted_clip)
            print(f"Clipe formatado (+{dur_form:.1f}s | Total acumulado: {duracao_acumulada/60:.2f} min)")
            idx_clipe += 1
        except Exception as e:
            print(f"Erro ao formatar clipe horizontal {pid}: {e}. Pulando...")
            
    if not clipes_formatados or duracao_acumulada < 60.0:
        print(f"Duração insuficiente gerada ({duracao_acumulada:.1f}s). Abortando.")
        sys.exit(1)
        
    print(f"\nTotal de {len(clipes_formatados)} clipes prontos ({duracao_acumulada/60:.2f} minutos).")
    print("Concatenando todos os clipes para a versão final...")
    
    concat_list_file = "/tmp/long_concat_list.txt"
    with open(concat_list_file, "w") as f:
        for p in clipes_formatados:
            f.write(f"file {p}\n")
            
    video_final_path = "/tmp/compilacao_longa_final.mp4"
    cmd_concat = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", concat_list_file,
        "-c", "copy",
        video_final_path
    ]
    subprocess.run(cmd_concat, check=True)
    
    # Gera Thumbnail horizontal 16:9
    thumb_path = "/tmp/thumb_longa.jpg"
    cmd_thumb = [
        "ffmpeg", "-y",
        "-ss", "00:00:15",
        "-i", video_final_path,
        "-vframes", "1",
        "-q:v", "2",
        thumb_path
    ]
    subprocess.run(cmd_thumb, check=True)
    
    # Metadados
    num_ep = len(historico["uploads_longos"]) + 1
    titulo, descricao, tags = gerar_metadados_compilacao(num_ep)
    print(f"Título da compilação: {titulo}")
    
    # Upload no YouTube
    print(f"Fazendo upload da compilação de {duracao_acumulada/60:.2f} minutos no YouTube...")
    video_id, url_final = upload_youtube(video_final_path, thumb_path, titulo, descricao, tags)
    
    historico["uploads_longos"].append({
        "youtube_id": video_id,
        "url": url_final,
        "titulo": titulo,
        "duracao_minutos": round(duracao_acumulada / 60, 2),
        "total_clipes": len(clipes_formatados)
    })
    salvar_historico(historico)
    print(f"Vídeo longo postado com sucesso: {url_final}")

if __name__ == "__main__":
    main()
