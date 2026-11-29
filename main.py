# -*- coding: utf-8 -*-
import os
import sys
import json
import time
import random
import asyncio
import subprocess
import requests

import edge_tts
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

# Catalogo de causos e historias de terror urbanas e rurais
# Cada historia possui cenas sincronizadas de 7 a 9 segundos
HISTORIAS = [
    {
        "titulo": "O Causo da Porteira: O Que Bateu no Sítio",
        "descricao": "O relato aterrorizante de um senhorzinho no interior que presenciou o que nunca deveria ter visto. #terror #lendasurbanas #causosdeterror #shorts #historiasdeterror",
        "tags": ["terror", "lendas urbanas", "causos", "historias de terror", "assombracao", "shorts"],
        "cenas": [
            {
                "texto": "Seu Antenor vivia há mais de quarenta anos sozinho num casebre de madeira no interior de Minas Gerais.",
                "img": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?w=1080&q=80"
            },
            {
                "texto": "Ele sempre avisava aos mais jovens da vila: depois que a neblina desce sobre a estrada de terra, ninguém deve olhar pro mato.",
                "img": "https://images.unsplash.com/photo-1509114397022-ed747cca3f65?w=1080&q=80"
            },
            {
                "texto": "Mas numa terça-feira chuvosa, exatamente às duas da madrugada, os três cachorros de guarda começaram a ganir desesperados.",
                "img": "https://images.unsplash.com/photo-1508739773434-c26b3d09e071?w=1080&q=80"
            },
            {
                "texto": "Não era latido de briga comum. Era um choro de pavor puro, recuando em direção à varanda da casa.",
                "img": "https://images.unsplash.com/photo-1509198397868-475647b2a1e5?w=1080&q=80"
            },
            {
                "texto": "O velho acendeu a lamparina de querosene, pegou a espingarda de chumbo e caminhou em passos lentos até a sala.",
                "img": "https://images.unsplash.com/photo-1543257580-7269da773bf5?w=1080&q=80"
            },
            {
                "texto": "Pela fresta da janela de madeira bruta, ele viu a porteira da entrada balançando, mesmo trancada com corrente pesada.",
                "img": "https://images.unsplash.com/photo-1513584684374-8bab748fbf90?w=1080&q=80"
            },
            {
                "texto": "Foi quando a névoa se abriu no terreiro. Uma criatura com mais de dois metros e meio de altura estava imóvel.",
                "img": "https://images.unsplash.com/photo-1517411032315-54ef2cb783bb?w=1080&q=80"
            },
            {
                "texto": "A criatura não possuía traços humanos no rosto. Dois olhos amarelados brilhavam no breu fitando a janela do velho.",
                "img": "https://images.unsplash.com/photo-1448375240586-882707db888b?w=1080&q=80"
            },
            {
                "texto": "Passos lentos e pesados começaram a estalar no cascalho úmido, vindo em direção à porta de entrada da casa.",
                "img": "https://images.unsplash.com/photo-1508739773434-c26b3d09e071?w=1080&q=80"
            },
            {
                "texto": "O velho prendeu a respiração e sentiu um frio congelante atravessar as frestas do assoalho de tábua corrida.",
                "img": "https://images.unsplash.com/photo-1543257580-7269da773bf5?w=1080&q=80"
            },
            {
                "texto": "Três batidas secas e lentas ecoaram na madeira da porta: uma, duas, três vezes seguidas.",
                "img": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?w=1080&q=80"
            },
            {
                "texto": "Seu Antenor caiu de joelhos com o terço na mão e rezou sem parar até os primeiros raios de sol surgirem no morro.",
                "img": "https://images.unsplash.com/photo-1517411032315-54ef2cb783bb?w=1080&q=80"
            },
            {
                "texto": "Quando a manhã clareou, os cachorros haviam sumido e pegadas com três dedos profundos cobriam todo o terreiro da fazenda.",
                "img": "https://images.unsplash.com/photo-1509114397022-ed747cca3f65?w=1080&q=80"
            },
            {
                "texto": "Você teria coragem de passar uma noite sozinho nesse sítio? Comente o que você faria e se inscreva para mais causos.",
                "img": "https://images.unsplash.com/photo-1513584684374-8bab748fbf90?w=1080&q=80"
            }
        ]
    },
    {
        "titulo": "A Curva da Noite: O Caroneiro Sem Rosto",
        "descricao": "Um motorista experiente da rodovia antiga dá carona para alguém que não pertencia a este plano. #terror #lendasurbanas #estradadeterror #misterio #shorts",
        "tags": ["terror", "lendas urbanas", "estrada", "caroneiro", "misterio", "shorts"],
        "cenas": [
            {
                "texto": "Quem dirige de madrugada por rodovias estaduais abandonadas sabe que a solidão da estrada prega peças perigosas na mente.",
                "img": "https://images.unsplash.com/photo-1508739773434-c26b3d09e071?w=1080&q=80"
            },
            {
                "texto": "Valdir era caminhoneiro há vinte anos e conhecia cada palmo da serra antiga, famosa pelo número de acidentes fatais.",
                "img": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?w=1080&q=80"
            },
            {
                "texto": "Por volta das três da manhã, em meio a uma neblina tão grossa que mal se via a linha do asfalto, o farol iluminou alguém.",
                "img": "https://images.unsplash.com/photo-1509114397022-ed747cca3f65?w=1080&q=80"
            },
            {
                "texto": "Era uma mulher vestida de sobretudo escuro, parada no acostamento íngreme dando sinal com o braço estendido.",
                "img": "https://images.unsplash.com/photo-1517411032315-54ef2cb783bb?w=1080&q=80"
            },
            {
                "texto": "Com pena de deixá-la no frio congelante da serra, Valdir encostou o caminhão e abriu a porta do passageiro.",
                "img": "https://images.unsplash.com/photo-1543257580-7269da773bf5?w=1080&q=80"
            },
            {
                "texto": "A mulher subiu em silêncio absoluto, mantendo a cabeça baixa sob um capuz úmido que cobria todo o seu rosto.",
                "img": "https://images.unsplash.com/photo-1509198397868-475647b2a1e5?w=1080&q=80"
            },
            {
                "texto": "O motorista tentou puxar assunto, perguntando para onde ela ia, mas só ouvia a respiração pesada e gélida ao seu lado.",
                "img": "https://images.unsplash.com/photo-1448375240586-882707db888b?w=1080&q=80"
            },
            {
                "texto": "De repente, o rádio começou a chiar loucamente e o painel elétrico do caminhão piscou em tons avermelhados.",
                "img": "https://images.unsplash.com/photo-1513584684374-8bab748fbf90?w=1080&q=80"
            },
            {
                "texto": "Ao olhar pelo espelho retrovisor interno, Valdir viu que por baixo do capuz não havia olhos nem boca, apenas uma cavidade oca.",
                "img": "https://images.unsplash.com/photo-1509198397868-475647b2a1e5?w=1080&q=80"
            },
            {
                "texto": "Uma voz sussurrada ecoou direto na mente dele: Não passe da curva da figueira, foi lá que eu perdi minha vida.",
                "img": "https://images.unsplash.com/photo-1509114397022-ed747cca3f65?w=1080&q=80"
            },
            {
                "texto": "Apavorado, Valdir pisou com força no freio. Quando o caminhão parou, o banco do passageiro estava completamente vazio.",
                "img": "https://images.unsplash.com/photo-1508739773434-c26b3d09e071?w=1080&q=80"
            },
            {
                "texto": "Cinquenta metros à frente, exatamente na curva da figueira, uma barreira de pedras gigantes havia desmoronado sobre a pista.",
                "img": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?w=1080&q=80"
            },
            {
                "texto": "Se ele não tivesse parado a tempo, o abismo teria sido o seu fim. A alma da estrada o salvou ou o marcou para sempre?",
                "img": "https://images.unsplash.com/photo-1517411032315-54ef2cb783bb?w=1080&q=80"
            },
            {
                "texto": "Deixe seu like se arrepiou e comente se você já teve uma experiência bizarra na estrada à noite.",
                "img": "https://images.unsplash.com/photo-1448375240586-882707db888b?w=1080&q=80"
            }
        ]
    }
]

def obter_duracao(caminho_audio: str) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", caminho_audio
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        return float(res.stdout.strip())
    except Exception:
        return 8.0

async def montar_cenas_video(historia: dict, output_path: str):
    print(f"[1/4] Produzindo narracao e video sincronizado cena a cena...")
    cenas = historia["cenas"]
    voice = "pt-BR-AntonioNeural"
    clips = []

    for idx, cena in enumerate(cenas):
        audio_clip = f"cena_{idx}_audio.mp3"
        img_clip = f"cena_{idx}_img.jpg"
        video_clip = f"cena_{idx}_video.mp4"

        # 1. Narra a fala da cena
        comm = edge_tts.Communicate(cena["texto"], voice, rate="-4%")
        await comm.save(audio_clip)

        # 2. Baixa imagem de alta resolucao da cena
        if not os.path.exists(img_clip):
            try:
                r = requests.get(cena["img"], timeout=15)
                with open(img_clip, "wb") as f:
                    f.write(r.content)
            except Exception:
                # Fallback imagem sombria
                subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=0x08080f:s=1080x1920:d=1", "-vframes", "1", img_clip], check=True)

        duracao = obter_duracao(audio_clip)
        print(f"  Cena {idx+1}/{len(cenas)}: duracao {duracao:.2f}s")

        # 3. Quebra texto em duas linhas para a legenda nao vazar da tela
        palavras = cena["texto"].split()
        meio = len(palavras) // 2
        l1 = " ".join(palavras[:meio]).replace("'", "").replace(":", "")
        l2 = " ".join(palavras[meio:]).replace("'", "").replace(":", "")

        frames_total = int(duracao * 30)
        # Zoom cinematografico suave
        vf = (
            "scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,"
            f"zoompan=z='min(zoom+0.0014,1.25)':d={frames_total}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30,"
            "drawbox=x=0:y=0:w=1080:h=1920:color=black@0.22:t=fill,"
            "drawbox=x=0:y=1380:w=1080:h=320:color=black@0.65:t=fill,"
            f"drawtext=text='{l1}':fontcolor=white:fontsize=46:x=(w-text_w)/2:y=1440,"
            f"drawtext=text='{l2}':fontcolor=yellow:fontsize=46:x=(w-text_w)/2:y=1510"
        )

        cmd_clip = [
            "ffmpeg", "-y",
            "-loop", "1", "-i", img_clip,
            "-i", audio_clip,
            "-vf", vf,
            "-t", f"{duracao:.2f}",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            video_clip
        ]
        subprocess.run(cmd_clip, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        clips.append(video_clip)

    # 4. Cria arquivo de concatenacao
    with open("lista_cenas.txt", "w") as f:
        for c in clips:
            f.write(f"file '{c}'\n")

    # 5. Gera trilha de suspense ambiente sutil de fundo
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi",
        "-i", "sine=frequency=55:duration=180",
        "-af", "volume=0.15",
        "trilha_drone.mp3"
    ], check=True)

    # 6. Concatena com letreiro superior de impacto
    titulo_topo = historia["titulo"][:24].replace("'", "").replace(":", " - ").replace(",", " ").replace("\"", "")
    vf_final = (
        "drawtext=text='CAUSOS E MISTERIOS':fontcolor=red:fontsize=42:x=(w-text_w)/2:y=180:box=1:boxcolor=black@0.85:boxborderw=12,"
        f"drawtext=text='{titulo_topo}':fontcolor=yellow:fontsize=48:x=(w-text_w)/2:y=250:box=1:boxcolor=black@0.9:boxborderw=14"
    )

    cmd_concat = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", "lista_cenas.txt",
        "-i", "trilha_drone.mp3",
        "-filter_complex",
        f"[0:v]{vf_final}[v];[0:a][1:a]amix=inputs=2:duration=first:weights=1.0 0.15[a]",
        "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        output_path
    ]
    subprocess.run(cmd_concat, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    print(f"[2/4] Video final renderizado com sucesso: {output_path}")

def upload_youtube(video_path: str, tema: dict):
    print("[3/4] Autenticando com YouTube API...")
    client_id = os.environ.get("YOUTUBE_CLIENT_ID")
    client_secret = os.environ.get("YOUTUBE_CLIENT_SECRET")
    refresh_token = os.environ.get("YOUTUBE_REFRESH_TOKEN")

    if not client_id or not client_secret or not refresh_token:
        print("AVISO: Chaves do YouTube nao configuradas nos Secrets.")
        return

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret
    )

    youtube = build("youtube", "v3", credentials=creds)

    print("[4/4] Enviando video de multiplas cenas para o YouTube Shorts...")
    body = {
        "snippet": {
            "title": tema["titulo"],
            "description": tema["descricao"],
            "tags": tema["tags"],
            "categoryId": "27"
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False
        }
    }

    media = MediaFileUpload(video_path, mimetype="video/mp4", resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = request.execute()

    video_id = response.get("id")
    print(f"Sucesso! Video postado no YouTube: https://youtube.com/shorts/{video_id}")

def main():
    tema = random.choice(HISTORIAS)
    print(f"Iniciando producao do video: {tema['titulo']}")

    video_file = "video_final.mp4"
    asyncio.run(montar_cenas_video(tema, video_file))
    upload_youtube(video_file, tema)

if __name__ == '__main__':
    main()
