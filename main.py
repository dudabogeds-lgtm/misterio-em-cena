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
        "titulo": "O Misterio do Voo Que Desapareceu sem Deixar Rastros",
        "descricao": "Uma historia real e perturbadora sobre desaparecimentos inexplicaveis na historia da aviacao. #misterio #curiosidades #shorts",
        "tags": ["misterio", "curiosidades", "fatos desconhecidos", "shorts", "aviacao"],
        "roteiro": "Em 1945, cinco avioes militares decolaram em uma missao de treinamento sob ceu limpo. Horas depois, desapareceram completamente sem nenhum pedido de socorro. Os destrocos e os tripulantes nunca foram encontrados. Ate hoje, nenhum radar ou especialista conseguiu explicar o que realmente aconteceu naquele dia. O que voce acha que aconteceu com eles? Deixe nos comentarios."
    },
    {
        "titulo": "O Farol Abandonado Onde 3 Homens Sumiram",
        "descricao": "O enigma das Ilhas Flannan que intriga historiadores ha mais de um seculo. #misterio #bizarro #shorts",
        "tags": ["misterio", "curiosidades", "lendas", "shorts"],
        "roteiro": "Em dezembro de 1900, em uma ilha isolada na Escocia, um navio chegou para abastecer um farol. Ao entrarem, encontraram as portas trancadas, a mesa posta para o jantar e o relogio parado. Mas os tres guardas haviam simplesmente evaporado. O diario de bordo registrava uma tempestade assustadora, mas o tempo naquele dia estava calmo. O misterio permanece sem solucao ate hoje."
    },
    {
        "titulo": "O Sinal Vindo do Espaco Que Nunca Se Repetiu",
        "descricao": "O famoso sinal Wow captado em 1977 que ate hoje ninguem sabe de onde veio. #espaco #misterio #ciencia",
        "tags": ["espaco", "universo", "alienigenas", "misterio", "shorts"],
        "roteiro": "Em 1977, um radiotelescopio captou um sinal eletromagnetico tao potente e focado vindo do espaco profundo que o astronomo circulou os dados e escreveu apenas a palavra Wow. O sinal durou exatamente 72 segundos. Decadas se passaram, varreduras foram feitas na mesma regiao, mas o som nunca mais se repetiu. Estariamos recebendo um chamado ou foi apenas uma anomalia cosmica?"
    },
    {
        "titulo": "O Navio Fantasma Mary Celeste",
        "descricao": "O enigma do navio encontrado a deriva em pleno oceano sem nenhuma alma viva. #misterio #historia #shorts",
        "tags": ["misterio", "naviofantasma", "oceano", "curiosidades", "shorts"],
        "roteiro": "Em 1872, o navio Mary Celeste foi avistado navegando em pleno oceano Atlantico. Quando marinheiros subiram a bordo para prestar ajuda, encontraram algo assustador: a carga intacta, os pertences da tripulacao nos mesmos lugares, comida servida, mas nenhuma pessoa a bordo. O bote salva-vidas havia sumido, sem sinais de luta ou tempestade. Para onde foi a tripulacao? Ninguem jamais soube."
    },
    {
        "titulo": "O Incidente da Passagem Dyatlov",
        "descricao": "Nove esquiadores experientes morreram misteriosamente nas montanhas geladas da Russia. #enigmas #misterio #shorts",
        "tags": ["misterio", "dyatlov", "fatosreais", "terror", "shorts"],
        "roteiro": "Em 1959, nove esquiadores experientes rasgaram a propria barraca de dentro para fora no meio da noite gelada dos Montes Urais. Eles fugiram descalcos na neve com temperaturas abaixo de 30 graus. Semanas depois, seus corpos foram encontrados com fraturas internas inexplicaveis, sem marcas externas de violencia, e alguns com niveis anormais de radiacao. O que os fez fugir em panico?"
    },
    {
        "titulo": "O Homem de Taured: O Viajante de Outra Dimensao",
        "descricao": "Em 1954, um homem pousou no Japao com um passaporte de um pais que nao existe na Terra. #ficcao #misterio #viagemnotempo",
        "tags": ["misterio", "multiverso", "viagemnotempo", "curiosidades", "shorts"],
        "roteiro": "Em julho de 1954, um homem bem vestido pousou no aeroporto de Toquio. Ao apresentar seu passaporte oficial, os fiscais ficaram em choque: o documento era autentico, mas emitido por um pais chamado Taured. O homem insistia furioso que seu pais existia ha mais de mil anos. Ele foi levado a um hotel vigiado por policiais armados. Na manha seguinte, o quarto no decimo quinto andar estava trancado por dentro e vazio. Ele sumiu no ar."
    },
    {
        "titulo": "A Colonia Perdida de Roanoke",
        "descricao": "Mais de 100 colonos sumiram de uma ilha inteira deixando apenas uma palavra misteriosa. #historia #enigmas #shorts",
        "tags": ["historia", "misterio", "roanoke", "curiosidades", "shorts"],
        "roteiro": "Em 1587, mais de cem colonos ingleses estabeleceram uma comunidade na ilha de Roanoke. Tres anos depois, quando os navios de suprimento finalmente retornaram, encontraram a vila completamente deserta. Casas desmontadas, sem corpos, sem rastros de ataque. A unica pista encontrada foi uma unica palavra entalhada em uma arvore de madeira: Croatoan. Ate hoje historiadores debatem o paradeiro dessas pessoas."
    },
    {
        "titulo": "A Misteriosa Explosao de Tunguska",
        "descricao": "Uma forca mil vezes maior que a bomba atomica destruiu florestas na Siberia sem deixar cratera. #espaco #planeta #shorts",
        "tags": ["misterio", "tunguska", "ciencia", "explosao", "shorts"],
        "roteiro": "Em 1908, uma explosao colossal abalou a Siberia, derrubando mais de 80 milhoes de arvores em uma area gigante. O clarom clareou o ceu da Europa a milhares de quilometros de distancia. Cientistas que foram ate o local anos depois esperavam encontrar uma cratera gigantesca de meteoro, mas nao acharam nada, nem um unico pedaco de rocha espacial. O que explodiu sobre os ceus da Siberia?"
    },
    {
        "titulo": "O Manuscrito Voynich Que Ninguem Consegue Ler",
        "descricao": "Um livro medieval com ilustracoes de plantas desconhecidas e um codigo indecifravel. #livros #misterio #codigos",
        "tags": ["misterio", "criptografia", "idade_media", "curiosidades", "shorts"],
        "roteiro": "Existe um livro de seculos atras escrito em um alfabeto que nao pertence a nenhuma lingua conhecida da historia humana. O Manuscrito Voynich contem desenhos de plantas que nao existem na Terra, diagramas astronomicos misteriosos e rituais desconhecidos. Os melhores criptografos do mundo e as maiores inteligencias artificiais ja tentaram traduzir as paginas, mas todas falharam. Mensagem antiga ou farsa genial?"
    },
    {
        "titulo": "O Enigma do Ladrao D.B. Cooper",
        "descricao": "O homem que sequestrou um aviao comercial, saltou de paraquedas no escuro e nunca foi achado. #crime #misterio #shorts",
        "tags": ["crime", "misterio", "dbcooper", "historia", "shorts"],
        "roteiro": "Em 1971, um homem chamado D.B. Cooper sequestrou um aviao nos Estados Unidos, exigiu duzentos mil dolares em dinheiro e quatro paraquedas. Com o dinheiro nas maos, mandou o piloto voar em baixa altitude em plena noite de chuva torrencial. No meio da floresta escura, ele abriu a porta traseira e saltou para o nada. A maior cacada humana da historia do FBI nunca encontrou seu corpo ou seu paraquedas."
    },
    {
        "titulo": "As Gigantescas Linhas de Nazca",
        "descricao": "Desenhos colossais no deserto do Peru que so podem ser vistos do ceu. #arqueologia #misterio #civilizacoes",
        "tags": ["arqueologia", "misterio", "nazca", "alienigenas", "shorts"],
        "roteiro": "No deserto do sul do Peru, existem desenhos monumentais de animais, figuras geometricas e seres humanoides gravados no solo. Cada figura tem centenas de metros de comprimento e so pode ser apreciada quando vista a centenas de metros de altitude. A civilizacao que criou essas linhas viveu ha mais de dois mil anos, muito antes de qualquer aviao ou balao existir. Como eles desenharam com tamanha precisao?"
    },
    {
        "titulo": "O Desaparecimento do Submarino USS Scorpion",
        "descricao": "Um submarino nuclear dos Estados Unidos afundou no Atlantico em circunstancias misteriosas. #militar #oceano #shorts",
        "tags": ["misterio", "submarino", "guerrafria", "curiosidades", "shorts"],
        "roteiro": "Em maio de 1968, o submarino nuclear americano USS Scorpion, com 99 tripulantes a bordo, simplesmente desapareceu no oceano Atlantico. Cinco meses depois, os destrocos foram encontrados a tres mil metros de profundidade. Gravacoes acusticas da epoca registraram uma sequencia de explosoes estranhas antes do naufragio. Acidente com o proprio torpedo ou combate secreto na Guerra Fria? O caso continua cercado de segredos."
    },
    {
        "titulo": "A Cidade Perdida de Z e Percy Fawcett",
        "descricao": "O explorador britanico que entrou na Floresta Amazonica atras de uma civilizacao antiga e sumiu. #amazonia #aventura #shorts",
        "tags": ["amazonia", "misterio", "exploracao", "historia", "shorts"],
        "roteiro": "Em 1925, o coronel Percy Fawcett, o explorador mais respeitado da epoca, partiu para o coracao da floresta amazonica brasileira em busca de uma lendaria cidade de pedra que ele chamava de Cidade Z. Ele enviou uma ultima carta dizendo para ninguem ir resgata-lo caso nao voltasse. Fawcett, seu filho e o amigo nunca mais sairam da selva. Dezenas de expedicoes de resgate foram enviadas e muitas pessoas tambem desapareceram."
    },
    {
        "titulo": "O Som Bloop: O Rugido Misterioso do Fundo do Mar",
        "descricao": "Um som ultra-baixo captado nos abismos do Oceano Pacifico mais alto que qualquer baleia azul. #oceano #monstro #shorts",
        "tags": ["oceano", "misterio", "bloop", "curiosidades", "shorts"],
        "roteiro": "Em 1997, microfones submarinos instalados pela marinha dos Estados Unidos a milhares de quilometros de distancia captaram um som assustador vindo do fundo do mar. O som, batizado de Bloop, era varias vezes mais potente que o chamado de qualquer animal conhecido na Terra. A ciencia oficial diz que pode ter sido o colapso de uma geleira antartica, mas muitos acreditam que criaturas colossais e desconhecidas ainda habitam os abismos dos oceanos."
    },
    {
        "titulo": "O Misterio dos Pinguins Sem Rumo na Antartida",
        "descricao": "O bizarro comportamento de pinguins que abandonam o bando e caminham para a morte certa. #natureza #animais #shorts",
        "tags": ["natureza", "misterio", "animais", "curiosidades", "shorts"],
        "roteiro": "Na Antartida, cientistas observaram um dos comportamentos mais enigmaticos do reino animal. Sem nenhuma razao fisica aparente, alguns pinguins simplesmente se viram de costas para a colonia, para o mar e para o alimento, e comecam a caminhar em direcao ao interior montanhoso do continente de gelo. Eles andam centenas de quilometros ate a morte inevitavel, e se humanos tentam trazelos de volta, eles se viram e continuam na mesma direcao. O que os chama?"
    }
]

async def gerar_audio(texto: str, output_path: str):
    print("[1/4] Gerando narracao neural gratuita via Edge-TTS...")
    voice = "pt-BR-AntonioNeural"
    communicate = edge_tts.Communicate(texto, voice, rate="-5%", pitch="-3Hz", volume="+5%")
    await communicate.save(output_path)
    print(f"Audio salvo com sucesso: {output_path}")

def montar_video(audio_path: str, output_path: str, titulo: str):
    print("[2/4] Montando video com FFmpeg...")
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", "color=c=0x0a0a0f:s=1080x1920:r=30",
        "-i", audio_path,
        "-vf", (
            "drawbox=x=0:y=0:w=1080:h=1920:color=0x110022@0.5:t=fill,"
            "drawtext=text='MISTERIO':fontcolor=white:fontsize=48:x=(w-text_w)/2:y=250:box=1:boxcolor=black@0.6:boxborderw=10,"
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
    print(f"Iniciando producao do video de hoje: {tema['titulo']}")

    audio_file = "audio.mp3"
    video_file = "video_final.mp4"

    asyncio.run(gerar_audio(tema["roteiro"], audio_file))
    montar_video(audio_file, video_file, tema["titulo"])
    upload_youtube(video_file, tema)

if __name__ == '__main__':
    main()
