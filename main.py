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
        "titulo": "O Misterio do Voo 19 no Triangulo das Bermudas",
        "busca_imagem": "Flight 19 Grumman",
        "descricao": "Cinco bombardeiros decolaram em dia ensolarado e desapareceram sem deixar vestigios. #misterio #aviacao #triangulodasbermudas #shorts",
        "tags": ["misterio", "triangulo das bermudas", "voo 19", "aviacao", "curiosidades", "shorts"],
        "roteiro": "Em dezembro de 1945, cinco bombardeiros da marinha americana decolaram da Florida em uma missao de treinamento sob ceu azul. Horas depois, as transmissoes de radio comecaram a ficar caoticas. O lider do esquadrao relatou que todas as bussolas haviam enlouquecido e que o oceano nao parecia o mesmo. Pouco tempo depois, o sinal cortou no meio de um ruido estranho. Um aviao gigante de resgate decolou imediatamente para busca-los, mas vinte minutos depois, tambem desapareceu no ar. Quatorze aviadores e treze tripulantes de resgate simplesmente evaporaram sem deixar uma unica mancha de oleo ou destroco. Ate hoje, ninguem sabe o destino do Voo 19. Qual a sua teoria?"
    },
    {
        "titulo": "O Navio Fantasma Mary Celeste",
        "busca_imagem": "Mary Celeste",
        "descricao": "O enigma do navio encontrado navegando a deriva sem nenhuma alma viva a bordo. #misterio #historia #naviofantasma #shorts",
        "tags": ["misterio", "naviofantasma", "mary celeste", "oceano", "curiosidades", "shorts"],
        "roteiro": "Em dezembro de 1872, no meio do oceano Atlantico, marinheiros avistaram o navio comercial Mary Celeste navegando de forma erratica. Ao subirem a bordo, o cenario era de arrepiar: as velas estavam armadas, as camas intocadas, o jantar ainda pronto e toda a carga de alcool intacta. Porem, o capitao, sua esposa, sua filha de dois anos e todos os tripulantes haviam simplesmente desaparecido. O unico bote salva-vidas sumiu, mas nao havia sinais de tempestade, ataque ou luta. O diario de bordo parou dias antes com anotacoes normais. Porque uma tripulacao experiente abandonaria um navio perfeito no meio do mar? O misterio nunca foi resolvido."
    },
    {
        "titulo": "O Incidente Perturbador da Passagem Dyatlov",
        "busca_imagem": "Dyatlov Pass incident",
        "descricao": "Nove jovens experientes rasgaram a barraca e fugiram para a morte no gelo da Russia. #misterio #fatosreais #terror #shorts",
        "tags": ["misterio", "passagem dyatlov", "fatos reais", "russia", "curiosidades", "shorts"],
        "roteiro": "Em 1959, nas montanhas geladas da Siberia, nove esquiadores experientes rasgaram a propria barraca de dentro para fora no meio de uma nevasca brutal. Em panico absoluto, eles fugiram descalcos e sem casacos em uma temperatura de trinta graus negativos. Semanas depois, seus corpos foram encontrados espalhados na floresta. Alguns apresentavam fraturas cranianas e costelas quebradas equivalentes ao impacto de um carro em alta velocidade, mas sem nenhum arranhao na pele. Para piorar, as roupas continham niveis inexplicaveis de radiacao e a pele estava com tons alaranjados. Forca militar secreta, avalanche ou algo desconhecido? O enigma permanece."
    },
    {
        "titulo": "O Farol das Ilhas Flannan: 3 Homens Sumiram",
        "busca_imagem": "Flannan Isles Lighthouse",
        "descricao": "Tres homens desapareceram de uma ilha isolada deixando a mesa posta e as portas trancadas. #misterio #lendas #shorts",
        "tags": ["misterio", "farol", "ilhas flannan", "curiosidades", "shorts"],
        "roteiro": "Em uma ilha remota da Escocia, tres guardas cuidavam de um imponente farol solitario. Em dezembro de 1900, a luz parou de girar. Quando um navio de suprimentos chegou dias depois, a bandeira nao estava hasteada e ninguem veio receber o barco. Ao arrombarem as portas, encontraram o fogo apagado na lareira, a mesa pronta e capas de chuva penduradas. Mas nenhum dos tres homens estava la. As anotacoes no diario falavam de ventos aterrorizantes e choros desesperados dos guardas, mas o registro meteorologico do continente garantia ceu aberto. Como tres homens adultos somem de um rochedo cercado por precipicios?"
    },
    {
        "titulo": "O Bizarro Caso do Homem de Taured",
        "busca_imagem": "Tokyo Haneda Airport 1950s",
        "descricao": "Um viajante desembarcou em Toquio com documentos oficiais de um pais que nao existe na Terra. #misterio #multiverso #shorts",
        "tags": ["misterio", "homem de taured", "viagem no tempo", "curiosidades", "shorts"],
        "roteiro": "Em julho de 1954, no aeroporto de Toquio, um homem bem vestido entregou seu passaporte a alfandega. O documento era totalmente autentico, com carimbos de viagens de varios paises, mas emitido por uma nacao chamada Taured. Os fiscais disseram que esse pais nunca existiu. Irritado, o homem apontou para o mapa onde ficava Andorra e jurou que Taured existia ha mais de mil anos com lingua propria. Desconfiada, a policia o hospedou em um quarto no decimo quinto andar com guardas na porta. Na manha seguinte, o quarto estava trancado por dentro e vazio. Sem janelas abertas e sem saidas, o homem e todos os seus pertences sumiram para sempre."
    }
]

async def gerar_audio(texto: str, output_path: str):
    print("[1/4] Gerando narracao neural gratuita via Edge-TTS...")
    voice = "pt-BR-AntonioNeural"
    communicate = edge_tts.Communicate(texto, voice, rate="-4%", pitch="-3Hz", volume="+5%")
    await communicate.save(output_path)
    print(f"Audio salvo com sucesso: {output_path}")

def baixar_imagem(busca: str, output_path: str = "fundo.jpg") -> bool:
    print(f"[1.5/4] Buscando imagem historica real para: '{busca}'...")
    headers = {"User-Agent": "MisterioBot/1.0 (termuxxptop@gmail.com)"}
    try:
        url = "https://en.wikipedia.org/w/api.php"
        params = {
            "action": "query",
            "generator": "search",
            "gsrsearch": busca,
            "gsrlimit": 1,
            "prop": "pageimages",
            "pithumbsize": 1080,
            "format": "json"
        }
        r = requests.get(url, params=params, headers=headers, timeout=15)
        data = r.json()
        pages = data.get("query", {}).get("pages", {})
        for _, v in pages.items():
            if "thumbnail" in v:
                img_url = v["thumbnail"]["source"]
                img_resp = requests.get(img_url, headers=headers, timeout=15)
                if img_resp.status_code == 200 and len(img_resp.content) > 5000:
                    with open(output_path, "wb") as f:
                        f.write(img_resp.content)
                    print(f"Imagem encontrada com sucesso ({len(img_resp.content)} bytes).")
                    return True
    except Exception as e:
        print(f"Aviso ao buscar imagem da Wikipedia: {e}")
    return False

def montar_video(audio_path: str, output_path: str, titulo: str, img_path: str = None):
    print("[2/4] Montando video vertical com FFmpeg...")
    
    if img_path and os.path.exists(img_path):
        cmd = [
            "ffmpeg", "-y",
            "-loop", "1", "-i", img_path,
            "-i", audio_path,
            "-vf", (
                "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
                "drawbox=x=0:y=0:w=1080:h=1920:color=black@0.45:t=fill,"
                "drawtext=text='CASO REAL':fontcolor=white:fontsize=52:x=(w-text_w)/2:y=240:box=1:boxcolor=black@0.7:boxborderw=12,"
                f"drawtext=text='{titulo[:26]}':fontcolor=yellow:fontsize=44:x=(w-text_w)/2:y=330:box=1:boxcolor=black@0.8:boxborderw=12"
            ),
            "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest",
            output_path
        ]
    else:
        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", "color=c=0x0a0a0f:s=1080x1920:r=30",
            "-i", audio_path,
            "-vf", (
                "drawbox=x=0:y=0:w=1080:h=1920:color=0x110022@0.5:t=fill,"
                "drawtext=text='MISTÉRIO':fontcolor=white:fontsize=48:x=(w-text_w)/2:y=250:box=1:boxcolor=black@0.6:boxborderw=10,"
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
    print(f"Video montado com sucesso: {output_path}")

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

    print("[4/4] Enviando video para o canal...")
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
    tema = random.choice(TEMAS_MISTERIO)
    print(f"Iniciando producao do video: {tema['titulo']}")

    audio_file = "audio.mp3"
    img_file = "fundo.jpg"
    video_file = "video_final.mp4"

    asyncio.run(gerar_audio(tema["roteiro"], audio_file))
    
    tem_imagem = baixar_imagem(tema.get("busca_imagem", tema["titulo"]), img_file)
    fundo_usado = img_file if tem_imagem else None

    montar_video(audio_file, video_file, tema["titulo"], fundo_usado)
    upload_youtube(video_file, tema)

if __name__ == '__main__':
    main()
