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

# Catalogo focado em terror, lendas urbanas e misterios profundos
# Cada historia tem ~260 a 300 palavras (tempo de narracao em torno de 2 minutos)
# e uma lista com multiplas buscas de imagens para alternar durante o video
TEMAS_TERROR_E_MISTERIO = [
    {
        "titulo": "A Lenda Urbana do Homem da Meia-Noite",
        "buscas_imagens": ["Dark abandoned hallway", "Night shadow silhouette", "Candle in dark room", "Old vintage mirror dark"],
        "descricao": "O ritual e a lenda do Homem da Meia-Noite que apavora pessoas ha geracoes. #terror #lendasurbanas #historiasdeterror #shorts",
        "tags": ["terror", "lendas urbanas", "sobrenatural", "historias de terror", "curiosidades", "shorts"],
        "roteiro": (
            "Dizem que existem rituais antigos que nunca deveriam ser repetidos, e o jogo do Homem da Meia-Noite e considerado o mais perigoso deles. "
            "A lenda conta que, exatamente a meia-noite, a pessoa deve colocar seu nome em um papel com uma gota de sangue, acender uma vela e bater vinte e duas vezes na porta de entrada da casa. "
            "Na vigesima segunda batida, a porta e aberta e a vela e apagada. Ao fechar a porta, voce acabou de convidar uma entidade sombria para dentro da sua propria residencia. "
            "A regra macabra e simples: voce tem que andar pela casa completamente no escuro com apenas uma vela acesa ate as tres e trinta e tres da manha. "
            "Se a chama da vela comecar a tremer sem nenhum vento, ou a temperatura cair repentinamente ao ponto de congelar seu halito, significa que ele esta a poucos centimetros de voce. "
            "Se a vela se apagar, voce tem exatamente dez segundos para reacende-la. Se falhar, a unica defesa e criar imediatamente um circulo de sal ao seu redor e ficar imovel ate o amanhecer. "
            "Muitos jovens que tentaram provar que era apenas um mito relataram alucinacoes sonoras, vultos gigantescos rastejando pelo teto e traumas que duraram anos. "
            "Voce teria coragem de passar uma noite trancado no escuro com essa presenca? Conta pra mim nos comentarios."
        )
    },
    {
        "titulo": "O Mistério Macabro do Hotel Cecil",
        "buscas_imagens": ["Cecil Hotel Los Angeles", "Old hotel dark corridor", "Vintage elevator button", "Water tank rooftop"],
        "descricao": "As mortes inexplicaveis e a energia sinistra no hotel mais amaldicoado do mundo. #terror #cecilhotel #misterio #shorts",
        "tags": ["cecil hotel", "misterio", "terror", "elisalam", "casos criminais", "shorts"],
        "roteiro": (
            "Localizado no centro de Los Angeles, o Hotel Cecil carrega uma fama tao aterrorizante que muitos acreditam que suas paredes atraem o proprio mal. "
            "Inaugurado na decada de 1920 com promessas de luxo, o hotel rapidamente se transformou em um antro de mortes sem explicacao, suicidios em massa e esconderijo para os assassinos em serie mais crueis da historia, como Richard Ramirez. "
            "Mas o caso que mais chocou a humanidade aconteceu em 2013, com a jovem Elisa Lam. "
            "Cameras de seguranca do elevador gravaram seus ultimos momentos em vida, onde ela agia de forma completamente bizarra, apertando todos os botoes, se escondendo de uma forca invisivel e conversando com o vazio. "
            "Dias depois, hospedes comecaram a reclamar do cheiro e da pressao estranha na agua das torneiras e chuveiros. "
            "Ao subirem no telhado, funcionarios encontraram o corpo de Elisa dentro de uma caixa d agua gigante, lacrada e com cadeados que seriam impossiveis de fechar pelo lado de dentro. "
            "Como ela chegou la sem disparar os alarmes ou como a tampa pesadissima foi trancada? Ate hoje, ninguem tem uma resposta conclusiva. Ilusao, forcas sombrias ou crime acobertado?"
        )
    },
    {
        "titulo": "A Estacao de Radio Fantasma UVB-76",
        "buscas_imagens": ["Old military radio station", "Radio tower fog night", "Cold War abandoned base", "Creepy radio microphone"],
        "descricao": "A misteriosa transmissao russa que emite bipes desde a Guerra Fria sem parar. #misterio #creepypasta #curiosidades #shorts",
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
        "buscas_imagens": ["Creepy antique doll", "Old victorian dark house", "Antique glass museum case", "Dark child bedroom vintage"],
        "descricao": "A historia real da boneca amaldicoada que inspirou filmes de terror pelo mundo. #terror #bonecamaldita #lendasurbanas #shorts",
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
    print("[1/4] Gerando narracao neural completa de ~2 minutos via Edge-TTS...")
    voice = "pt-BR-AntonioNeural"
    # Tom de suspense, ritmo levemente mais pausado e solene para prender a atencao
    communicate = edge_tts.Communicate(texto, voice, rate="-6%", pitch="-4Hz", volume="+6%")
    await communicate.save(output_path)
    print(f"Audio completo gerado: {output_path}")

def baixar_multiplas_imagens(buscas: list) -> list:
    print(f"[1.5/4] Buscando {len(buscas)} imagens variadas para o video...")
    headers = {"User-Agent": "MisterioTerrorBot/1.0 (termuxxptop@gmail.com)"}
    arquivos_salvos = []
    
    for idx, busca in enumerate(buscas):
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
            r = requests.get(url, params=params, headers=headers, timeout=12)
            pages = r.json().get("query", {}).get("pages", {})
            for _, v in pages.items():
                if "thumbnail" in v:
                    img_url = v["thumbnail"]["source"]
                    resp = requests.get(img_url, headers=headers, timeout=12)
                    if resp.status_code == 200 and len(resp.content) > 5000:
                        path = f"cena_{idx}.jpg"
                        with open(path, "wb") as f:
                            f.write(resp.content)
                        arquivos_salvos.append(path)
                        break
        except Exception as e:
            print(f"Erro buscando imagem para '{busca}': {e}")
            
    print(f"Total de imagens capturadas: {len(arquivos_salvos)}")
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
        return 120.0

def montar_video(audio_path: str, output_path: str, titulo: str, imagens: list):
    print("[2/4] Montando video cinematografico no FFmpeg...")
    duracao_total = obter_duracao_audio(audio_path)
    print(f"Duracao exata do audio: {duracao_total:.1f} segundos")

    if imagens:
        # Pre-processa cada imagem para 1080x1920 com degradê e escala vertical
        imagens_processadas = []
        for i, img in enumerate(imagens):
            proc_path = f"proc_{i}.jpg"
            cmd_proc = [
                "ffmpeg", "-y", "-i", img,
                "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,drawbox=x=0:y=0:w=1080:h=1920:color=black@0.45:t=fill",
                "-q:v", "2",
                proc_path
            ]
            subprocess.run(cmd_proc, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            imagens_processadas.append(proc_path)

        # Divide o tempo total igualmente entre as imagens
        tempo_por_imagem = max(10.0, duracao_total / len(imagens_processadas))
        
        with open("slideshow.txt", "w") as f:
            for img in imagens_processadas:
                f.write(f"file '{img}'\nduration {tempo_por_imagem:.2f}\n")
            f.write(f"file '{imagens_processadas[-1]}'\n")

        cmd = [
            "ffmpeg", "-y",
            "-f", "concat", "-safe", "0", "-i", "slideshow.txt",
            "-i", audio_path,
            "-vf", (
                "drawtext=text='HISTÓRIA REAL':fontcolor=white:fontsize=50:x=(w-text_w)/2:y=240:box=1:boxcolor=black@0.75:boxborderw=12,"
                f"drawtext=text='{titulo[:26]}':fontcolor=yellow:fontsize=42:x=(w-text_w)/2:y=330:box=1:boxcolor=black@0.8:boxborderw=12"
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
                "drawtext=text='RELATO DE TERROR':fontcolor=white:fontsize=48:x=(w-text_w)/2:y=250:box=1:boxcolor=black@0.7:boxborderw=10,"
                f"drawtext=text='{titulo[:28]}':fontcolor=yellow:fontsize=42:x=(w-text_w)/2:y=340:box=1:boxcolor=black@0.8:boxborderw=10"
            ),
            "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest",
            output_path
        ]

    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        print("Erro FFmpeg:", res.stderr.decode('utf-8', errors='ignore'))
        raise RuntimeError("Falha ao montar o video")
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

    print("[4/4] Enviando video de 2 minutos para o canal...")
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
    tema = random.choice(TEMAS_TERROR_E_MISTERIO)
    print(f"Iniciando producao do video: {tema['titulo']}")

    audio_file = "audio.mp3"
    video_file = "video_final.mp4"

    asyncio.run(gerar_audio(tema["roteiro"], audio_file))
    
    imagens = baixar_multiplas_imagens(tema.get("buscas_imagens", []))
    montar_video(audio_file, video_file, tema["titulo"], imagens)
    upload_youtube(video_file, tema)

if __name__ == '__main__':
    main()
