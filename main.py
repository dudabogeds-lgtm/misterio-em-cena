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

# Catalogo rico de terror, lendas urbanas e misterios
# Textos completos de ~2 minutos de narracao
HISTORIAS = [
    {
        "titulo": "A Lenda Urbana do Homem da Meia-Noite",
        "buscas": [
            "abandoned dark house night",
            "creepy dark hallway candle",
            "dark shadowy figure silhouette",
            "antique mirror dark reflection",
            "foggy cemetery night horror"
        ],
        "descricao": "O aterrorizante ritual do Homem da Meia-Noite que atravessou geracoes. Voce teria coragem de jogar? #terror #lendasurbanas #historiasdeterror #shorts",
        "tags": ["terror", "lendas urbanas", "sobrenatural", "historias de terror", "curiosidades", "shorts"],
        "roteiro": (
            "Dizem que existem rituais antigos que nunca deveriam ser repetidos por ninguem, e o jogo do Homem da Meia-Noite e considerado o mais perigoso de todos. "
            "A lenda conta que, exatamente a meia-noite, a pessoa deve colocar seu nome em um papel com uma gota de sangue, acender uma vela e bater vinte e duas vezes na porta de entrada da casa. "
            "Na vigesima segunda batida, a porta e aberta e a vela e apagada. Ao fechar a porta, voce acabou de convidar uma entidade sombria para dentro da sua residencia. "
            "A regra macabra e simples: voce tem que andar pela casa completamente no escuro com apenas uma vela acesa ate as tres e trinta e tres da manha. "
            "Se a chama da vela comecar a tremer sem nenhum vento, ou a temperatura cair repentinamente ao ponto de congelar seu halito, significa que ele esta a poucos centimetros de voce. "
            "Se a vela se apagar, voce tem exatamente dez segundos para reacende-la. Se falhar, a unica defesa e criar imediatamente um circulo de sal ao seu redor e ficar imovel ate o amanhecer. "
            "Muitos jovens que tentaram provar que era apenas um mito relataram alucinacoes sonoras, vultos gigantescos rastejando pelo teto e traumas que duraram anos. "
            "Voce teria coragem de passar uma noite trancado no escuro com essa presenca? Deixe sua opiniao nos comentarios e se inscreva para mais relatos."
        )
    },
    {
        "titulo": "O Mistério Macabro do Hotel Cecil",
        "buscas": [
            "cecil hotel los angeles exterior",
            "creepy dark hotel hallway vintage",
            "vintage elevator inside dark",
            "water tank rooftop abandoned",
            "foggy city night street dark"
        ],
        "descricao": "As mortes inexplicaveis e a energia sinistra no hotel mais amaldicoado do mundo. #terror #cecilhotel #misterio #shorts",
        "tags": ["cecil hotel", "misterio", "terror", "elisalam", "casos criminais", "shorts"],
        "roteiro": (
            "Localizado no centro de Los Angeles, o Hotel Cecil carrega uma fama tao aterrorizante que muitos acreditam que suas paredes atraem o proprio mal. "
            "Inaugurado na decada de 1920 com promessas de luxo, o hotel rapidamente se transformou em um antro de mortes sem explicacao, suicidios em massa e esconderijo para os assassinos em serie mais crueis da historia, como Richard Ramirez. "
            "Mas o caso que mais chocou o planeta aconteceu em 2013, com a jovem estudante Elisa Lam. "
            "Cameras de seguranca do elevador gravaram seus ultimos momentos em vida, onde ela agia de forma completamente bizarra, apertando todos os botoes, se escondendo de uma forca invisivel e gesticulando com o nada. "
            "Dias depois, hospedes comecaram a reclamar do cheiro e da pressao estranha na agua das torneiras e chuveiros. "
            "Ao subirem no telhado, funcionarios encontraram o corpo de Elisa dentro de uma caixa d agua lacrada, com tampas pesadissimas e travas que seriam impossiveis de fechar pelo lado de dentro. "
            "Como ela chegou la sem disparar nenhum alarme e como a tampa foi fechada? Ate hoje ninguem tem uma resposta conclusiva. Forcas sombrias ou crime acobertado?"
        )
    },
    {
        "titulo": "A Estacao de Radio Fantasma UVB-76",
        "buscas": [
            "military radio tower night fog",
            "abandoned cold war bunker dark",
            "vintage radio transmitter equipment",
            "creepy abandoned radar station",
            "snowy dark russian forest"
        ],
        "descricao": "A misteriosa transmissao militar russa que nunca para de tocar. #misterio #creepypasta #curiosidades #shorts",
        "tags": ["uvb76", "misterio", "guerra fria", "radio fantasma", "terror", "shorts"],
        "roteiro": (
            "No meio das florestas geladas e isoladas da Russia, existe uma estacao de radio militar que emite o mesmo sinal perturbador, dia e noite, ha mais de quarenta anos. "
            "Conhecida mundialmente como UVB-76 ou A Sirene, a transmissao consiste em um zumbido monotonico repetido vinte e cinco vezes por minuto, sem nenhuma interrupcao comercial ou aviso. "
            "O som foi ao ar pela primeira vez na decada de 1970, durante o auge da Guerra Fria, e ate hoje continua ativo. "
            "O mais aterrorizante e que, em raras ocasioes, o zumbido para abruptamente. Uma voz humana distante, sussurrando codigos de nomes e numeros criptografados em russo, assume o microfone por alguns segundos e depois o bipe volta a ecoar. "
            "Quando curiosos rastrearam as coordenadas e chegaram a base abandonada na cidade de Povarovo, encontraram bunkers subterraneos alagados, documentos rasgados e um diario de registros com anotacoes apavorantes. "
            "Cientistas acreditam que o sinal faz parte do sistema Mao Morta, projetado para disparar armas nucleares automaticamente caso a lideranca do pais seja eliminada. "
            "Se um dia essa estacao parar de tocar para sempre, o mundo pode estar em perigo real. Voce teria coragem de sintonizar essa frequencia sozinho a noite?"
        )
    },
    {
        "titulo": "A Boneca Robert: A Verdadeira Annabelle",
        "buscas": [
            "creepy antique doll vintage",
            "dark victorian bedroom night",
            "old doll glass case museum",
            "vintage rocking chair abandoned",
            "creepy attic dark shadows"
        ],
        "descricao": "A historia real da boneca amaldicoada que aterrorizou uma familia por decadas. #terror #bonecamaldita #lendasurbanas #shorts",
        "tags": ["robert the doll", "terror", "boneca amaldicoada", "lendas urbanas", "sobrenatural", "shorts"],
        "roteiro": (
            "Muito antes de Hollywood criar historias sobre bonecos assassinos, na Florida existiu um caso que aterrorizou uma familia inteira por decadas. "
            "Em 1904, um garoto chamado Robert Eugene recebeu de uma criada um boneco de pano em tamanho real, vestido de marinheiro. "
            "O garoto deu seu proprio nome ao boneco e tornou-se inseparavel dele. Mas, em pouco tempo, coisas perturbadoras comecaram a acontecer na mansao. "
            "Os pais ouviam o menino conversando no quarto e, de repente, uma voz grossa e rouca respondia de volta. "
            "Moveis eram encontrados virados de cabeca para baixo, brinquedos eram despedacados e vizinhos juravam ver o boneco se movendo de janela em janela quando a casa estava vazia. "
            "Eugene culpava o boneco aos prantos, dizendo apenas: Foi o Robert, nao fui eu. "
            "Anos mais tarde, o boneco foi doado a um museu em Key West, onde permanece trancado em uma redoma de vidro. "
            "Visitantes afirmam que suas cameras travam ao tentar fotografa-lo sem pedir permissao antes, e cartas de perdao chegam de todas as partes do mundo de pessoas que zombavam dele e sofreram acidentes logo em seguida. "
            "Voce pediria permissao para olhar nos olhos dele?"
        )
    }
]

async def gerar_audio(texto: str, output_path: str):
    print("[1/4] Gerando narracao neural de ~2 minutos...")
    voice = "pt-BR-AntonioNeural"
    # Tom de suspense, ritmo pausado e firme
    communicate = edge_tts.Communicate(texto, voice, rate="-6%", pitch="-4Hz", volume="+6%")
    await communicate.save(output_path)
    print(f"Audio completo gerado: {output_path}")

def baixar_imagens_commons(buscas: list) -> list:
    print(f"[1.5/4] Buscando {len(buscas)} imagens reais no Wikimedia Commons...")
    headers = {"User-Agent": "MisterioTerrorBot/1.0 (termuxxptop@gmail.com)"}
    arquivos_salvos = []

    for idx, busca in enumerate(buscas):
        try:
            url = "https://commons.wikimedia.org/w/api.php"
            params = {
                "action": "query",
                "generator": "search",
                "gsrsearch": busca,
                "gsrnamespace": 6,
                "gsrlimit": 4,
                "prop": "imageinfo",
                "iiprop": "url",
                "iiurlwidth": 1080,
                "format": "json"
            }
            r = requests.get(url, params=params, headers=headers, timeout=12).json()
            pages = r.get("query", {}).get("pages", {})
            for _, v in pages.items():
                if "imageinfo" in v and len(v["imageinfo"]) > 0:
                    thumb = v["imageinfo"][0].get("thumburl") or v["imageinfo"][0].get("url")
                    if thumb and any(ext in thumb.lower() for ext in [".jpg", ".jpeg", ".png"]):
                        resp = requests.get(thumb, headers=headers, timeout=12)
                        if resp.status_code == 200 and len(resp.content) > 10000:
                            path = f"cena_{idx}.jpg"
                            with open(path, "wb") as f:
                                f.write(resp.content)
                            arquivos_salvos.append(path)
                            print(f"  + Imagem {idx+1} obtida com sucesso ({len(resp.content)} bytes)")
                            break
        except Exception as e:
            print(f"Erro buscando imagem para '{busca}': {e}")

    print(f"Total de imagens reais capturadas: {len(arquivos_salvos)}")
    return arquivos_salvos

def obter_duracao_audio(audio_path: str) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", audio_path
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        return float(res.stdout.strip())
    except Exception:
        return 115.0

def montar_video(audio_path: str, output_path: str, titulo: str, imagens: list):
    print("[2/4] Montando video cinematografico vertical a 30 FPS...")
    duracao_total = obter_duracao_audio(audio_path)
    print(f"Duracao total da narracao: {duracao_total:.1f} segundos")

    if not imagens:
        # Fallback para fundo atmosferico
        subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=0x08080f:s=1080x1920:d=1", "-vframes", "1", "default_bg.jpg"], check=True)
        imagens = ["default_bg.jpg"]

    # Cria clips de video individuais a 30 FPS para cada imagem com transicao
    tempo_por_clip = duracao_total / len(imagens)
    clips = []
    
    for idx, img in enumerate(imagens):
        clip_name = f"clip_{idx}.mp4"
        # Ajusta para formato vertical 1080x1920 com zoompan e efeito de luz sombrio
        vf = (
            "scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,"
            "zoompan=z='min(zoom+0.0012,1.25)':d=150:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30,"
            "drawbox=x=0:y=0:w=1080:h=1920:color=black@0.35:t=fill"
        )
        cmd_clip = [
            "ffmpeg", "-y",
            "-loop", "1", "-i", img,
            "-vf", vf,
            "-t", f"{tempo_por_clip:.2f}",
            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            clip_name
        ]
        subprocess.run(cmd_clip, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        clips.append(clip_name)

    # Escreve arquivo de concatenacao
    with open("clips_list.txt", "w") as f:
        for c in clips:
            f.write(f"file '{c}'\n")

    # Junta todos os clips de video a 30 fps com o audio completo e letreiro
    vf_text = (
        "drawtext=text='HISTÓRIA DE TERROR':fontcolor=white:fontsize=50:x=(w-text_w)/2:y=240:box=1:boxcolor=black@0.8:boxborderw=14,"
        f"drawtext=text='{titulo[:26]}':fontcolor=yellow:fontsize=44:x=(w-text_w)/2:y=330:box=1:boxcolor=black@0.85:boxborderw=14"
    )

    cmd_final = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", "clips_list.txt",
        "-i", audio_path,
        "-vf", vf_text,
        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        output_path
    ]
    res = subprocess.run(cmd_final, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        print("Erro na renderizacao:", res.stderr.decode('utf-8', errors='ignore'))
        raise RuntimeError("Falha ao gerar o video final")
        
    print(f"Video vertical montado com imagens reais a 30 FPS: {output_path}")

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

    print("[4/4] Enviando video de ~2 minutos para o YouTube...")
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

    audio_file = "audio.mp3"
    video_file = "video_final.mp4"

    asyncio.run(gerar_audio(tema["roteiro"], audio_file))
    imagens = baixar_imagens_commons(tema.get("buscas", []))
    montar_video(audio_file, video_file, tema["titulo"], imagens)
    upload_youtube(video_file, tema)

if __name__ == '__main__':
    main()
