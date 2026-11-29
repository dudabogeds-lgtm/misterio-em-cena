# -*- coding: utf-8 -*-
"""
Robô Oficial de Produção e Publicação Automática de Novelhas / Causos Rurais de Terror.
Estilo: Dark Fantasy 3D CGI / Lendas Rurais (Abrakdabra ofc).
Sincronia 1-a-1: Cada frase narrada troca para a cena visual correspondente com zoom dinâmico e legendas em destaque.
"""

import os
import sys
import json
import random
import asyncio
import argparse
import subprocess
from PIL import Image, ImageDraw, ImageFont

HISTORIAS = [
  {
    "id": "porteira_assombrada",
    "titulo": "A Criatura da Porteira: O Que Espera na Estrada #shorts #terror #causos",
    "thumb_titulo": "CUIDADO NA ESTRADA",
    "thumb_sub": "A CRIATURA DA PORTEIRA",
    "cenas": [
      {
        "texto": "Cuidado ao voltar pela estrada de terra sozinho depois da meia-noite.",
        "img": "assets/cenas/cena_porteira_neblina.jpg",
        "l1": "CUIDADO AO VOLTAR",
        "c1": "yellow",
        "l2": "PELA ESTRADA DE TERRA",
        "c2": "white",
        "zoom": "in"
      },
      {
        "texto": "O velho Tião sempre avisava a todos no vilarejo: quando a neblina baixar, nunca olhe para trás.",
        "img": "assets/cenas/cena_velho_sertao.jpg",
        "l1": "O VELHO TIÃO AVISAVA",
        "c1": "white",
        "l2": "NUNCA OLHE PARA TRÁS",
        "c2": "yellow",
        "zoom": "out"
      },
      {
        "texto": "Mas naquela noite escura, os cachorros do sítio começaram a uivar desesperados para a mata.",
        "img": "assets/cenas/cena_cachorro_assustado.jpg",
        "l1": "OS CACHORROS COMEÇARAM",
        "c1": "white",
        "l2": "A UIVAR NO ESCURO",
        "c2": "yellow",
        "zoom": "in"
      },
      {
        "texto": "Um rangido pesado cortou o silêncio. A porteira velha do pasto, trancada com corrente, abriu devagar.",
        "img": "assets/cenas/cena_porteira_neblina.jpg",
        "l1": "A PORTEIRA VELHA",
        "c1": "yellow",
        "l2": "ABRIU NO SILÊNCIO",
        "c2": "white",
        "zoom": "out"
      },
      {
        "texto": "Foi quando ele viu: uma silhueta de mais de três metros, com roupas em farrapos e chapéu cobrindo a face.",
        "img": "assets/cenas/cena_criatura_porteira_looming.jpg",
        "l1": "UMA SILHUETA GIGANTE",
        "c1": "yellow",
        "l2": "DE MAIS DE TRÊS METROS",
        "c2": "white",
        "zoom": "in"
      },
      {
        "texto": "A criatura não caminhava, ela flutuava rente ao chão lamacento soltando uma respiração gélida.",
        "img": "assets/cenas/cena_criatura_estrada.jpg",
        "l1": "A CRIATURA FLUTUAVA",
        "c1": "yellow",
        "l2": "RENTE AO CHÃO GÉLIDO",
        "c2": "white",
        "zoom": "out"
      },
      {
        "texto": "O pavor congelou o peito. As pernas mal obedeciam ao desespero de tentar fugir.",
        "img": "assets/cenas/cena_olhar_pavor.jpg",
        "l1": "O PAVOR CONGELOU",
        "c1": "yellow",
        "l2": "O CORPO INTEIRO",
        "c2": "white",
        "zoom": "in"
      },
      {
        "texto": "Ele correu pela lama na escuridão, ouvindo passos gigantescos estalando a madeira logo atrás.",
        "img": "assets/cenas/cena_homem_fugindo.jpg",
        "l1": "ELE CORREU PELA LAMA",
        "c1": "yellow",
        "l2": "OUVINDO PASSOS ATRÁS",
        "c2": "white",
        "zoom": "out"
      },
      {
        "texto": "Ao longe, o único abrigo era o casarão abandonado no alto da colina sob os relâmpagos.",
        "img": "assets/cenas/cena_casarao_abandonado.jpg",
        "l1": "O CASARÃO ABANDONADO",
        "c1": "yellow",
        "l2": "SOB OS RELÂMPAGOS",
        "c2": "white",
        "zoom": "in"
      },
      {
        "texto": "Dizem os antigos que quem escuta esse aviso na estrada... nunca mais dorme em paz. Você teria coragem de encarar? Deixe nos comentários.",
        "img": "assets/cenas/cena_criatura_porteira_looming.jpg",
        "l1": "QUEM ESCUTA ESSE AVISO",
        "c1": "white",
        "l2": "DEIXE NOS COMENTÁRIOS",
        "c2": "yellow",
        "zoom": "out"
      }
    ]
  },
  {
    "id": "o_uivo_da_mata",
    "titulo": "O Uivo da Mata: O Que os Cães Viram no Escuro #shorts #terror #lendas",
    "thumb_titulo": "O UIVO DA MATA",
    "thumb_sub": "NUNCA SAIA À NOITE",
    "cenas": [
      {
        "texto": "Se os cachorros do sítio pararem de latir e começarem a ganir baixinho... feche todas as portas.",
        "img": "assets/cenas/cena_cachorro_assustado.jpg",
        "l1": "SE OS CÃES GANIREM",
        "c1": "yellow",
        "l2": "TRANQUE AS PORTAS",
        "c2": "white",
        "zoom": "in"
      },
      {
        "texto": "Os moradores mais velhos contam que certas noites o vento para de repente na serra.",
        "img": "assets/cenas/cena_velho_sertao.jpg",
        "l1": "O VENTO PARA",
        "c1": "white",
        "l2": "DE REPENTE NA SERRA",
        "c2": "yellow",
        "zoom": "out"
      },
      {
        "texto": "Na beira da estrada deserta, vultos negros começam a surgir por entre os galhos secos.",
        "img": "assets/cenas/cena_porteira_neblina.jpg",
        "l1": "VULTOS NEGROS",
        "c1": "yellow",
        "l2": "SURGEM NA ESTRADA",
        "c2": "white",
        "zoom": "in"
      },
      {
        "texto": "Olhos brilhando na escuridão observam cada movimento de quem ousa passar por ali.",
        "img": "assets/cenas/cena_criatura_estrada.jpg",
        "l1": "OLHOS BRILHANDO",
        "c1": "yellow",
        "l2": "NA ESCURIDÃO",
        "c2": "white",
        "zoom": "out"
      },
      {
        "texto": "Uma respiração pesada atinge a nuca de quem caminha desavisado.",
        "img": "assets/cenas/cena_olhar_pavor.jpg",
        "l1": "UMA RESPIRAÇÃO",
        "c1": "yellow",
        "l2": "GÉLIDA NA NUCA",
        "c2": "white",
        "zoom": "in"
      },
      {
        "texto": "Quando a criatura de três metros se ergue na neblina, não adianta pedir socorro.",
        "img": "assets/cenas/cena_criatura_porteira_looming.jpg",
        "l1": "A CRIATURA SE ERGUE",
        "c1": "yellow",
        "l2": "DE MAIS DE TRÊS METROS",
        "c2": "white",
        "zoom": "out"
      },
      {
        "texto": "O homem corre desesperado pela lama, tropeçando nas pedras da encruzilhada.",
        "img": "assets/cenas/cena_homem_fugindo.jpg",
        "l1": "CORRE DESESPERADO",
        "c1": "yellow",
        "l2": "PELA LAMA",
        "c2": "white",
        "zoom": "in"
      },
      {
        "texto": "A única luz no fim do caminho é o velho casarão com telhas quebradas e janelas abertas.",
        "img": "assets/cenas/cena_casarao_abandonado.jpg",
        "l1": "O VELHO CASARÃO",
        "c1": "yellow",
        "l2": "NO FIM DA LINHA",
        "c2": "white",
        "zoom": "out"
      },
      {
        "texto": "Você teria coragem de atravessar essa estrada sozinho? Inscreva-se e conte seu relato.",
        "img": "assets/cenas/cena_velho_sertao.jpg",
        "l1": "VOCÊ TERIA CORAGEM?",
        "c1": "white",
        "l2": "INSCREVA-SE NO CANAL",
        "c2": "yellow",
        "zoom": "in"
      }
    ]
  },
  {
    "id": "o_casarao_da_colina",
    "titulo": "O Mistério do Casarão da Colina: A Luz Que Nunca Apaga #shorts #terror #misterio",
    "thumb_titulo": "O CASARÃO ASSOMBRADO",
    "thumb_sub": "NINGUÉM SAI VIVO",
    "cenas": [
      {
        "texto": "No alto da colina escura, o casarão abandonado esconde um segredo que ninguém ousa revelar.",
        "img": "assets/cenas/cena_casarao_abandonado.jpg",
        "l1": "O CASARÃO ABANDONADO",
        "c1": "yellow",
        "l2": "ESCONDE UM SEGREDO",
        "c2": "white",
        "zoom": "in"
      },
      {
        "texto": "O ancião da vila conta que na década de setenta, algo estranho desceu do céu sobre aquele telhado.",
        "img": "assets/cenas/cena_velho_sertao.jpg",
        "l1": "O ANCIÃO DA VILA",
        "c1": "white",
        "l2": "CONTA O SEGREDO",
        "c2": "yellow",
        "zoom": "out"
      },
      {
        "texto": "Toda meia-noite chuvosa, a porteira de ferro começa a ranger e bater sozinha com força.",
        "img": "assets/cenas/cena_porteira_neblina.jpg",
        "l1": "A PORTEIRA RANGENDO",
        "c1": "yellow",
        "l2": "BATE SOZINHA",
        "c2": "white",
        "zoom": "in"
      },
      {
        "texto": "Os animais do pasto entram em pânico total, uivando para o nada.",
        "img": "assets/cenas/cena_cachorro_assustado.jpg",
        "l1": "ANIMAIS EM PÂNICO",
        "c1": "yellow",
        "l2": "UIVANDO NO VAZIO",
        "c2": "white",
        "zoom": "out"
      },
      {
        "texto": "Uma sombra colossal aparece na varanda, vigiando qualquer forasteiro que se aproxime.",
        "img": "assets/cenas/cena_criatura_porteira_looming.jpg",
        "l1": "UMA SOMBRA COLOSSAL",
        "c1": "yellow",
        "l2": "VIGIANDO NA VARANDA",
        "c2": "white",
        "zoom": "in"
      },
      {
        "texto": "Quem olhou nos olhos da criatura sentiu a alma congelar e perdeu a fala para sempre.",
        "img": "assets/cenas/cena_olhar_pavor.jpg",
        "l1": "QUEM ENCAROU OS OLHOS",
        "c1": "yellow",
        "l2": "PERDEU A FALA",
        "c2": "white",
        "zoom": "out"
      },
      {
        "texto": "Um viajante tentou fugir a cavalo, mas os passos da entidade o alcançaram na curva da estrada.",
        "img": "assets/cenas/cena_homem_fugindo.jpg",
        "l1": "TENTOU FUGIR",
        "c1": "yellow",
        "l2": "MAS FOI ALCANÇADO",
        "c2": "white",
        "zoom": "in"
      },
      {
        "texto": "Até hoje o casarão permanece intocado, guardado pela sombra do sertão.",
        "img": "assets/cenas/cena_casarao_abandonado.jpg",
        "l1": "O CASARÃO PERMANECE",
        "c1": "white",
        "l2": "GUARDADO PELA SOMBRA",
        "c2": "yellow",
        "zoom": "out"
      },
      {
        "texto": "Você entraria nesse casarão por um milhão de reais? Deixe sua resposta nos comentários.",
        "img": "assets/cenas/cena_criatura_estrada.jpg",
        "l1": "VOCÊ ENTRARIA?",
        "c1": "white",
        "l2": "DEIXE NOS COMENTÁRIOS",
        "c2": "yellow",
        "zoom": "in"
      }
    ]
  }
]

HISTORICO_FILE = "historico.json"

def carregar_historico():
    if os.path.exists(HISTORICO_FILE):
        try:
            with open(HISTORICO_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    publicados = [item.get("id", item) if isinstance(item, dict) else str(item) for item in data]
                    return {"publicados": publicados}
                elif isinstance(data, dict):
                    return data
        except Exception as e:
            print(f"Aviso ao ler historico: {e}")
    return {"publicados": []}

def salvar_historico(historico):
    try:
        with open(HISTORICO_FILE, "w", encoding="utf-8") as f:
            json.dump(historico, f, indent=2, ensure_ascii=False)
        print("Histórico de publicações atualizado com sucesso!")
    except Exception as e:
        print(f"Erro ao salvar historico: {e}")

def escolher_historia():
    historico = carregar_historico()
    publicados = historico.get("publicados", [])
    
    disponiveis = [h for h in HISTORIAS if h["id"] not in publicados]
    
    if not disponiveis:
        print("Todos os causos do catálogo já foram publicados! Reiniciando ciclo de histórias.")
        historico["publicados"] = []
        salvar_historico(historico)
        disponiveis = HISTORIAS
        
    escolhida = random.choice(disponiveis)
    print(f"História selecionada: {escolhida['titulo']} (ID: {escolhida['id']})")
    return escolhida, historico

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

def gerar_thumbnail(historia, output_path="thumbnail.jpg"):
    print("Gerando thumbnail no estilo Dark Fantasy de alto impacto...")
    # Usa a cena mais impactante da história (criatura ou casarão)
    img_base = "assets/cenas/cena_criatura_porteira_looming.jpg"
    if not os.path.exists(img_base):
        img_base = historia["cenas"][0]["img"]
        
    im = Image.open(img_base).convert("RGB")
    im = im.resize((720, 1280), Image.Resampling.LANCZOS)
    
    draw = ImageDraw.Draw(im)
    font_title, _ = obter_fonte(56)
    font_sub, _ = obter_fonte(42)
    
    # Caixa escura semitransparente para legibilidade extrema
    draw.rectangle([(20, 100), (700, 250)], fill=(0, 0, 0, 200))
    
    t1 = historia.get("thumb_titulo", "CAUSO DE TERROR")
    t2 = historia.get("thumb_sub", "NÃO ANDE SOZINHO")
    
    draw.text((360, 145), t1, font=font_title, fill=(255, 40, 40), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0))
    draw.text((360, 205), t2, font=font_sub, fill=(255, 230, 0), anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))
    
    im.save(output_path, "JPEG", quality=92)
    print(f"Thumbnail salva em: {output_path}")
    return output_path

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
        dur = float(res.stdout.strip()) + 0.35
        c["duracao"] = dur
        c["audio_path"] = mp3_path
        print(f"Cena {i+1}/{len(cenas)}: {dur:.2f}s -> {c['texto'][:35]}...")

def renderizar_video_novela(historia, output_path="video_final.mp4"):
    temp_dir = "/tmp/render_novela"
    os.makedirs(temp_dir, exist_ok=True)
    
    cenas = historia["cenas"]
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
            
        l1 = c["l1"].replace(":", " - ")
        l2 = c["l2"].replace(":", " - ")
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
            "-c:a", "aac", "-b:a", "128k",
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
        "-c:a", "aac", "-b:a", "128k",
        drone_path
    ], check=True)
    
    mix_cmd = [
        "ffmpeg", "-y",
        "-i", raw_concat,
        "-i", drone_path,
        "-filter_complex", "[0:a]volume=1.2[voice];[1:a]volume=0.4[bg];[voice][bg]amix=inputs=2:duration=first[aout]",
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k",
        output_path
    ]
    subprocess.run(mix_cmd, check=True)
    print(f"Vídeo completo gerado com sucesso em: {output_path}")
    return output_path

def upload_youtube(video_path, thumb_path, historia):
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
    
    titulo = historia["titulo"]
    sinopse = historia["cenas"][0]["texto"]
    descricao = (
        f"{titulo}\n\n"
        f"Causo Rural de Mistério e Terror:\n"
        f"\"{sinopse}\"\n\n"
        f"Gostou da história? Inscreva-se no canal para mais causos sombrios do sertão brasileiro!\n"
        f"Deixe nos comentários: você já passou por algo parecido na estrada?\n\n"
        f"#shorts #terror #lendasurbanas #causos #misterio #assombrado #historiasdeterror"
    )
    
    tags = ["shorts", "terror", "causos", "lendas urbanas", "mistério", "histórias de terror", "assombração", "terror rural"]
    
    body = {
        "snippet": {
            "title": titulo,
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
    print(f"Sucesso absoluto! Video postado no YouTube: https://youtube.com/shorts/{video_id}")
    
    # Upload da Thumbnail personalizada
    if os.path.exists(thumb_path):
        try:
            print("Aplicando thumbnail personalizada...")
            media_thumb = MediaFileUpload(thumb_path, mimetype="image/jpeg")
            youtube.thumbnails().set(videoId=video_id, media_body=media_thumb).execute()
            print("Thumbnail personalizada aplicada com sucesso!")
        except Exception as e:
            print(f"Aviso ao enviar thumbnail: {e}")
            
    return video_id

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--type", default="short", choices=["short", "long"])
    args = parser.parse_args()
    
    historia, historico = escolher_historia()
    
    video_out = "novela_rural_final.mp4"
    thumb_out = "thumb_final.jpg"
    
    gerar_thumbnail(historia, thumb_out)
    renderizar_video_novela(historia, video_out)
    
    vid_id = upload_youtube(video_out, thumb_out, historia)
    
    historico.setdefault("publicados", []).append(historia["id"])
    salvar_historico(historico)
    print("Processo concluído com sucesso total!")

if __name__ == "__main__":
    main()
