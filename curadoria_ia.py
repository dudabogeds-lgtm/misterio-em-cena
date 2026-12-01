"""
Módulo de Inteligência Artificial para Curadoria, Originalidade e Auditoria de Direitos
Preserva 100% da rotina existente sem quebrar nenhuma função atual.
"""
import os
import re
import json
import random
import subprocess
import asyncio
from datetime import datetime

# Vozes neurais brasileiras ultra-naturais (não robóticas)
VOZ_PRINCIPAL = "pt-BR-ThalitaMultilingualNeural"  # Multilingual de alta fidelidade
VOZ_ALTERNATIVA = "pt-BR-AntonioNeural"           # Alternativa expressiva

ESTILOS_INTRODUCAO = {
    "desastre": [
        "Presta atenção no que vai acontecer agora, olha só!",
        "Tava na cara que não ia dar certo, se liga nisso!",
        "Eu não acredito que ele teve coragem de fazer isso!",
        "Repara bem no detalhe que quase ninguém vê!"
    ],
    "audacia": [
        "Olha a audácia dessa criatura, presta atenção!",
        "A cara de pau não tem limite, olha o que ele fez!",
        "Se eu não visse em vídeo, eu não acreditava, dá uma olhada!"
    ],
    "inesperado": [
        "Você não tá preparado pro final desse vídeo!",
        "Espera só até você ver como isso termina!",
        "Eu tô passando mal de rir com esse vídeo, olha só!"
    ],
    "geral": [
        "Se liga nessa que acabou de acontecer!",
        "Olha a ideia desse cara, presta muita atenção!",
        "Essa aqui é daquelas que a gente não cansa de ver!"
    ]
}

def classificar_estilo_video(caption=""):
    cap_lower = caption.lower()
    if any(p in cap_lower for p in ["caiu", "tombo", "bateu", "quebrou", "deu ruim", "errou", "machucou"]):
        return "desastre"
    elif any(p in cap_lower for p in ["coragem", "cara de pau", "audacia", "sem vergonha", "malandro"]):
        return "audacia"
    elif any(p in cap_lower for p in ["final", "esperava", "do nada", "repente", "susto"]):
        return "inesperado"
    return "geral"

def gerar_textos_autorais(video_obj):
    caption = (video_obj.get("caption") or "").strip()
    estilo = classificar_estilo_video(caption)
    intro_fala = random.choice(ESTILOS_INTRODUCAO[estilo])
    
    if caption and len(caption) > 8 and caption != "...":
        caption_clean = re.sub(r'[#@]\w+', '', caption).strip()
        faixa_texto = caption_clean[:45].upper() if caption_clean else "OLHA O QUE ACONTECEU"
    else:
        faixa_texto = "ESPERA ATÉ O FINAL PRA VER"
        
    return {
        "estilo": estilo,
        "intro_fala": intro_fala,
        "faixa_texto": faixa_texto
    }

async def sintetizar_fala_async(texto, output_path, voz=VOZ_PRINCIPAL):
    import edge_tts
    # Taxa levemente acelerada para humor dinâmico (+8%)
    comm = edge_tts.Communicate(texto, voz, rate="+8%")
    await comm.save(output_path)

def sintetizar_fala(texto, output_path, voz=VOZ_PRINCIPAL):
    try:
        asyncio.run(sintetizar_fala_async(texto, output_path, voz))
        return os.path.exists(output_path) and os.path.getsize(output_path) > 1000
    except Exception as e:
        print(f"Tentando voz alternativa após erro na principal: {e}")
        try:
            asyncio.run(sintetizar_fala_async(texto, output_path, VOZ_ALTERNATIVA))
            return os.path.exists(output_path) and os.path.getsize(output_path) > 1000
        except Exception as e2:
            print(f"Erro em ambas as vozes: {e2}")
            return False

def auditar_direitos_e_originalidade(video_obj, tem_intro_autoral=True, tem_edicao_propria=True):
    photo_id = str(video_obj.get("photo_id") or "")
    author_name = video_obj.get("author_name") or video_obj.get("kwaiId") or "somemes08"
    share_url = video_obj.get("share_url") or f"https://www.kwai.com/photo/{photo_id}"
    
    pontos = 0
    motivos = []
    
    # 1. Rastreabilidade
    if photo_id:
        pontos += 30
        motivos.append("Fonte original e ID do Kwai catalogados")
    else:
        motivos.append("Falta identificador seguro da fonte")

    # 2. Camada autoral (Intro antes do vídeo)
    if tem_intro_autoral:
        pontos += 40
        motivos.append("Apresentação autoral por voz neural antes da cena")
    else:
        motivos.append("Sem apresentação autoral")

    # 3. Edição visual própria
    if tem_edicao_propria:
        pontos += 30
        motivos.append("Identidade visual personalizada (faixa, emojis, reação)")
    
    if pontos >= 80:
        status = "APROVADO PARA REVISÃO"
        parecer = "Edição com camada autoral satisfatória para revisão no YouTube Studio."
    elif pontos >= 50:
        status = "ATENÇÃO"
        parecer = "Transformação moderada. Recomendado conferir antes de tornar público."
    else:
        status = "BLOQUEADO"
        parecer = "Risco elevado de conteúdo reutilizado. Publicação suspensa automaticamente."

    return {
        "timestamp": datetime.now().isoformat(),
        "photo_id": photo_id,
        "autor_origem": author_name,
        "url_origem": share_url,
        "pontos_originalidade": pontos,
        "status": status,
        "motivos": motivos,
        "parecer": parecer
    }
