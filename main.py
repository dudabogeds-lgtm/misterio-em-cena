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

TEMAS_MISTERIO = [
    {
        "titulo": "O Mistério do Voo Que Desapareceu sem Deixar Rastros",
        "descricao": "Uma história real e perturbadora sobre desaparecimentos inexplicáveis na história da aviação. #misterio #curiosidades #shorts",
        "tags": ["misterio", "curiosidades", "fatos desconhecidos", "shorts", "aviacao"],
        "roteiro": "Em 1945, cinco aviões militares decolaram em uma missão de treinamento sob céu limpo. Horas depois, desapareceram completamente sem nenhum pedido de socorro. Os destroços e os tripulantes nunca foram encontrados. Até hoje, nenhum radar ou especialista conseguiu explicar o que realmente aconteceu naquele dia. O que você acha que aconteceu com eles? Deixe nos comentários."
    },
    {
        "titulo": "O Farol Abandonado Onde 3 Homens Sumiram",
        "descricao": "O enigma das Ilhas Flannan que intriga historiadores há mais de um século. #misterio #bizarro #shorts",
        "tags": ["misterio", "curiosidades", "lendas", "shorts"],
        "roteiro": "Em dezembro de 1900, em uma ilha isolada na Escócia, um navio chegou para abastecer um farol. Ao entrarem, encontraram as portas trancadas, a mesa posta para o jantar e o relógio parado. Mas os três guardas haviam simplesmente evaporado. O diário de bordo registrava uma tempestade assustadora, mas o tempo naquele dia estava calmo. O mistério permanece sem solução até hoje."
    },
    {
        "titulo": "O Sinal Vindo do Espaço Que Nunca Se Repetiu",
        "descricao": "O famoso sinal Wow captado em 1977 que até hoje ninguém sabe de onde veio. #espaco #misterio #ciencia",
        "tags": ["espaco", "universo", "alienigenas", "misterio", "shorts"],
        "roteiro": "Em 1977, um radiotelescópio captou um sinal eletromagnético tão potente e focado vindo do espaço profundo que o astrônomo circulou os dados e escreveu apenas a palavra Wow. O sinal durou exatamente 72 segundos. Décadas se passaram, varreduras foram feitas na mesma região, mas o som nunca mais se repetiu. Estaríamos recebendo um chamado ou foi apenas uma anomalia cósmica?"
    }
]

async def gerar_audio(texto: str, output_path: str):
    print(f"[1/4] Gerando narracao neural gratuita via Edge-TTS...")
    # Voz em portugues do Brasil natural e envolvente
    voice = "pt-BR-AntonioNeural"
    communicate = edge_tts.Communicate(texto, voice, rate="-6%", pitch="-3Hz", volume="+5%")
    await communicate.save(output_path)
    print(f"Audio salvo com sucesso: {output_path}")

def montar_video(audio_path: str, output_path: str, titulo: str):
    print(f"[2/4] Montando video com FFmpeg...")
    # Criar um video vertical 1080x1920 (padrao Shorts) com visual sombrio/misterioso
    # Usando gradiente e texto animado com audio sincronizado
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", "color=c=0x0a0a0f:s=1080x1920:r=30",
        "-i", audio_path,
        "-vf", (
            f"drawbox=x=0:y=0:w=1080:h=1920:color=0x110022@0.5:t=fill,"
            f"drawtext=text='MISTÉRIO':fontcolor=white:fontsize=48:x=(w-text_w)/2:y=250:box=1:boxcolor=black@0.6:boxborderw=10,"
            f"drawtext=text='{titulo[:28]}':fontcolor=yellow:fontsize=42:x=(w-text_w)/2:y=340:box=1:boxcolor=black@0.7:boxborderw=10"
        ),
        "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        output_path
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        print("Erro FFmpeg:", res.stderr.decode('utf-8', errors='ignore'))
        raise RuntimeError("Falha ao gerar o video")
    print(f"Video pronto: {output_path}")

def upload_youtube(video_path: str, tema: dict):
    print("[3/4] Autenticando com YouTube API...")
    client_id = os.environ.get("YOUTUBE_CLIENT_ID")
    client_secret = os.environ.get("YOUTUBE_CLIENT_SECRET")
    refresh_token = os.environ.get("YOUTUBE_REFRESH_TOKEN")

    if not client_id or not client_secret or not refresh_token:
        print("AVISO: Chaves do YouTube nao configuradas nos Secrets do GitHub.")
        print("O video foi gerado com sucesso localmente para validacao.")
        return

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret
    )

    youtube = build("youtube", "v3", credentials=creds)

    print("[4/4] Enviando video para o canal...")
    body = {
        "snippet": {
            "title": tema["titulo"],
            "description": tema["descricao"],
            "tags": tema["tags"],
            "categoryId": "27" # Educacao / Fatos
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
    tema = random.choice(TEMAS_MISTERIO)
    print(f"Iniciando producao do video de hoje: {tema['titulo']}")

    audio_file = "audio.mp3"
    video_file = "video_final.mp4"

    asyncio.run(gerar_audio(tema["roteiro"], audio_file))
    montar_video(audio_file, video_file, tema["titulo"])
    upload_youtube(video_file, tema)

if __name__ == '__main__':
    main()
