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


# ==========================================
# DETECÇÃO E FILTRAGEM INTELIGENTE DE CRIANÇAS
# ==========================================
TERMOS_CRIANCA = [
    "crianca", "criancas", "criança", "crianças",
    "bebe", "bebes", "bebê", "bebês",
    "nenem", "nenens", "neném", "nenéns",
    "filho", "filha", "filhos", "filhas", "filhinho", "filhinha",
    "moleque", "molequinho", "molequinha",
    "garoto", "garota", "garotinho", "garotinha",
    "menino", "menina", "menininho", "menininha",
    "pivete", "sobrinho", "sobrinha", "neto", "neta", "netinho", "netinha",
    "priminho", "priminha", "toddler", "infantil",
    "chupeta", "mamadeira", "fralda", "recem-nascido", "recém-nascido",
    "kids", "baby", "child", "children", "creche", "pre-escola", "pré-escola"
]

def verificar_crianca_em_texto(texto):
    if not texto:
        return False, None
    import unicodedata
    norm = unicodedata.normalize("NFKD", str(texto)).encode("ASCII", "ignore").decode("utf-8").lower()
    for termo in TERMOS_CRIANCA:
        if re.search(r"\b" + re.escape(termo) + r"\b", norm):
            return True, termo
    return False, None

def verificar_metadados_tem_crianca(video_obj):
    textos = []
    if video_obj.get("caption"):
        textos.append(video_obj["caption"])
    if video_obj.get("coverCaption"):
        textos.append(video_obj["coverCaption"])
    if video_obj.get("tags"):
        textos.extend([str(t) for t in video_obj["tags"]])
    if video_obj.get("photoTags"):
        textos.extend([str(t) for t in video_obj["photoTags"]])
    if video_obj.get("music"):
        textos.append(str(video_obj["music"]))
    
    texto_total = " ".join(textos)
    tem_c, termo = verificar_crianca_em_texto(texto_total)
    if tem_c:
        return True, f"Metadados mencionam criança ('{termo}')"
    return False, None

def detectar_crianca_no_video(video_path):
    """
    Analisa os quadros do vídeo para detectar presença de crianças:
    1. OCR nos quadros (identifica textos/memes mencionando criança/bebê/filho)
    2. Detecção facial com estimativa de idade por IA (Age & Gender)
    """
    from PIL import Image

    # Obter duração do vídeo
    try:
        dur_res = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", video_path],
            capture_output=True, text=True, check=True
        )
        duration = float(dur_res.stdout.strip())
    except Exception:
        duration = 10.0

    # Amostrar 5 pontos ao longo do vídeo (15%, 35%, 55%, 75%, 90%)
    timestamps = [duration * p for p in [0.15, 0.35, 0.55, 0.75, 0.90]]

    ag_predictor = None
    try:
        from age_and_gender import AgeAndGender
        ag_predictor = AgeAndGender()
    except Exception as e:
        print(f"Aviso: detector facial AgeAndGender não carregado: {e}")

    for idx, ts in enumerate(timestamps):
        frame_path = f"/tmp/check_child_{idx}.jpg"
        subprocess.run([
            "ffmpeg", "-y", "-ss", f"{ts:.2f}", "-i", video_path,
            "-vframes", "1", "-q:v", "2", frame_path
        ], capture_output=True)

        if not os.path.exists(frame_path):
            continue

        try:
            # 1. OCR no quadro
            try:
                ocr_res = subprocess.run(["tesseract", frame_path, "stdout"], capture_output=True, text=True, timeout=5)
                ocr_text = ocr_res.stdout
                tem_c, termo = verificar_crianca_em_texto(ocr_text)
                if tem_c:
                    print(f"Criança identificada via texto na tela (OCR: '{termo}') aos {ts:.1f}s")
                    return True, f"Texto de criança na tela ({termo})"
            except Exception:
                pass

            # 2. IA Facial: estimativa de idade
            if ag_predictor:
                try:
                    img = Image.open(frame_path).convert("RGB")
                    preds = ag_predictor.predict(img)
                    for p in preds:
                        age_val = p.get("age", {}).get("value", 99)
                        conf = p.get("age", {}).get("confidence", 0)
                        if age_val <= 13:
                            print(f"Criança detectada visualmente aos {ts:.1f}s (Idade estimada: {age_val} anos, confiança {conf}%)")
                            return True, f"Rosto de criança detectado (Idade estimada: {age_val} anos)"
                except Exception as e:
                    print(f"Aviso na análise de quadro {ts:.1f}s: {e}")
        finally:
            if os.path.exists(frame_path):
                try:
                    os.remove(frame_path)
                except Exception:
                    pass

    return False, None

# ==========================================
# FILTRO DE CRIANÇAS COM GEMINI (olha vários quadros do vídeo)
# ==========================================
MODELOS_GEMINI = ["gemini-3.5-flash", "gemini-3.8-flash", "gemini-flash-latest"]

# Economia de cota: quando o Google responde 429 (cota acabou) pra um modelo,
# ele entra aqui e o robô não pede mais pra ele nesta rodada (cada pedido gasta cota).
MODELOS_ESGOTADOS = set()

def marcar_se_esgotado(modelo, status_code):
    if status_code == 429:
        MODELOS_ESGOTADOS.add(modelo)
        print(f"Cota do Gemini ({modelo}) acabou: não peço mais pra esse modelo nesta rodada.")

def modelos_disponiveis(lista=None):
    return [m for m in (lista or MODELOS_GEMINI) if m not in MODELOS_ESGOTADOS]

def detectar_crianca_com_gemini(video_path, n_quadros=8):
    """
    Pergunta ao Gemini se aparece alguém que pode ser menor de idade em qualquer quadro.
    Devolve (status, motivo): status = "crianca", "ok" ou "erro".
    Na dúvida o Gemini deve responder que tem criança (o vídeo é descartado).
    Se der erro, o robô NÃO posta esse vídeo.
    """
    chave = os.getenv("GEMINI_API_KEY", "").strip()
    if not chave:
        return "erro", "GEMINI_API_KEY não configurada"
    try:
        import base64
        import requests
        try:
            r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                "-of", "default=noprint_wrappers=1:nokey=1", video_path],
                               capture_output=True, text=True, check=True)
            dur = float(r.stdout.strip())
        except Exception:
            dur = 10.0
        partes = []
        for i in range(n_quadros):
            t = dur * (i + 0.5) / n_quadros
            q = f"/tmp/gemini_crianca_{i}.jpg"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", video_path,
                            "-frames:v", "1", "-vf", "scale=512:-2", q],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
            if os.path.exists(q):
                with open(q, "rb") as f:
                    partes.append({"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(f.read()).decode()}})
                os.remove(q)
        if not partes:
            return "erro", "não consegui extrair quadros"
        partes.append({"text": (
            "Estes são quadros de um vídeo curto que vai ser postado no YouTube. "
            "Verifique com atenção TODOS os quadros: aparece alguma pessoa que é ou pode ser menor de 18 anos "
            "(bebê, criança, pré-adolescente ou adolescente), mesmo de costas, de longe, pequena no fundo, "
            "parcialmente visível, em desenho realista ou só pelo corpo/tamanho/roupa? "
            "Se houver qualquer dúvida, responda que sim. Responda só com JSON: "
            "{\"menor\": true ou false, \"motivo\": \"frase curta\"}"
        )})
        corpo = {"contents": [{"parts": partes}],
                 "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}}
        for rodada in range(3):
          if rodada:
              print(f"Filtro de criança: Gemini ocupado, tentando de novo em {30*rodada}s...")
              import time as _t; _t.sleep(30 * rodada)
          for modelo in MODELOS_GEMINI:
            try:
                resp = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent",
                    headers={"x-goog-api-key": chave, "Content-Type": "application/json"},
                    json=corpo, timeout=45)
                if resp.status_code != 200:
                    print(f"Filtro de criança Gemini ({modelo}) respondeu {resp.status_code}: {resp.text[:200]}")
                    continue
                texto = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                texto = texto.strip().strip("`").replace("json\n", "", 1)
                dados = json.loads(texto)
                if isinstance(dados, list) and dados:
                    dados = dados[0]
                menor = dados.get("menor")
                motivo = str(dados.get("motivo", ""))[:150]
                if menor is False or str(menor).lower() in ("false", "nao", "não", "no"):
                    print(f"Filtro de criança Gemini ({modelo}): sem menores -> {motivo}")
                    return "ok", motivo
                print(f"Filtro de criança Gemini ({modelo}): possível menor -> {motivo}")
                return "crianca", f"Gemini: {motivo}"
            except Exception as e:
                print(f"Filtro de criança Gemini ({modelo}) falhou: {e}")
        return "erro", "nenhum modelo do Gemini respondeu"
    except Exception as e:
        return "erro", str(e)
