"""
Checagem de segurança antes de postar (anti-strike).
O Gemini ASSISTE e ESCUTA o vídeo inteiro e diz se tem algo que não pode:
- música famosa / com direitos autorais
- trecho de TV, novela, filme, série, jogo de futebol, show ou streaming
- logo de emissora ou marca d'água de outro canal/app
- conteúdo proibido (violência real, sangue, acidente grave, nudez, armas, drogas, ódio)

Decisão:
- TV/filme/novela/esporte/show ou conteúdo proibido  -> NÃO posta.
- Música com direitos: se a graça depende do som/fala -> NÃO posta.
                      se a graça é visual           -> tira o som original (fica narração + nossa música).
- Logo/marca d'água num canto                        -> borra só aquela área.
- Gemini não respondeu                               -> NÃO posta (na dúvida, evita).
"""
import os
import json
import base64
import subprocess
import time

import curadoria_ia
from curadoria_ia import MODELOS_GEMINI

# Resposta completa do último vídeo analisado (criança, título, descrição, tags),
# pra o resto do robô NÃO precisar pedir de novo pro Gemini.
ULTIMA_ANALISE = {}

PROMPT = (
    "Você é o revisor de direitos autorais e diretrizes de um canal de memes no YouTube Shorts. "
    "Assista e ESCUTE este vídeo inteiro com muita atenção. Na dúvida, marque como problema. Responda só com JSON:\n"
    "{\n"
    " \"musica_com_direitos\": true/false (toca alguma música conhecida, comercial, de artista, trilha de filme/novela, funk/sertanejo/pop famoso etc.),\n"
    " \"musica_qual\": \"nome se souber\",\n"
    " \"graca_depende_do_som\": true/false (a piada precisa da fala, do grito, do barulho ou da própria música pra ter graça),\n"
    " \"tv_filme_novela_esporte\": true/false (é gravação ou trecho de TV, novela, filme, série, desenho oficial, jogo de futebol/esporte transmitido, show, reality ou streaming),\n"
    " \"conteudo_proibido\": true/false (violência real, sangue, ferimento grave, acidente sério, nudez ou sexual, armas, drogas, discurso de ódio, crueldade com animais),\n"
    " \"marcas_para_borrar\": [ {\"box_2d\": [ymin, xmin, ymax, xmax] em escala 0-1000, \"o_que\": \"logo da emissora / marca d'água do TikTok / @ de outro canal\"} ] (só logos, marcas d'água e @ de outros perfis fixos num canto; lista vazia se não tiver),\n"
    " \"motivo\": \"frase curta explicando\",\n"
    " \"menor_de_idade\": true/false (aparece alguma pessoa que é ou pode ser menor de 18 anos: bebê, criança, pré-adolescente ou adolescente, mesmo de costas, de longe, pequena no fundo ou parcialmente visível. NA DÚVIDA, true),\n"
    " \"motivo_menor\": \"frase curta\",\n"
    " \"titulo\": \"de 12 a 35 caracteres, no estilo dos Shorts que mais viralizaram neste canal: a PIADA do vídeo dita de forma direta e curta, como manchete engraçada (ex.: Vacilou, tomou 😂 | BRASILEIRO NÃO TEM LIMITE 😂 | Homem de Ferro com dengue 😂 | Nunca comemore antes do tempo 🤣). Pode ser em caixa alta se for frase curta de impacto. NUNCA comece com Mano, Esse, Ele ou Quando. Termine com UM emoji, variando (😂 🤣 💀 😭 😅). Específico deste vídeo, nada genérico como tente não rir. Sem pergunta, sem hashtag\",\n"
    " \"faixa\": \"comentário engraçado em PRIMEIRA PESSOA, como quem assistiu e comenta a cena, de 30 a 60 caracteres, frase normal (NÃO caixa alta), específico desta cena, sem emoji. Igual ao Short que mais viralizou no canal: Eu no lugar dele já tinha caído fora desse evento.\",\n"
    " \"descricao\": \"2 frases curtas e engraçadas contando o que acontece NESTE vídeo, sem hashtag\",\n"
    " \"tags\": [5 palavras-chave curtas sobre o assunto DESTE vídeo],\n"
    " \"momento_desfecho\": segundos (número: o segundo exato em que a piada ESTOURA, o desfecho/momento mais engraçado, onde a pessoa cai na risada)\n"
    "}\n"
    "Título, faixa e descrição em português do Brasil, do jeito que o brasileiro fala na internet. Não invente nomes de pessoas."
)


def _sim(v):
    return v is True or str(v).strip().lower() in ("true", "sim", "yes", "1")


def _video_leve(video_path, out="/tmp/seg_check.mp4"):
    """Versão pequena (360p, som mantido) pra mandar pro Gemini."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video_path,
                    "-vf", "scale=-2:360,fps=10", "-c:v", "libx264", "-preset", "veryfast", "-crf", "32",
                    "-c:a", "aac", "-b:a", "64k", "-ac", "1", out], check=True, timeout=120)
    return out


def analisar_video(video_path, titulos_anteriores=None):
    """Devolve (status, dados). status: 'ok', 'erro'.
    UM pedido só ao Gemini: direitos, conteúdo proibido, criança, título, faixa, descrição e tags."""
    ULTIMA_ANALISE.clear()
    chave = os.getenv("GEMINI_API_KEY", "").strip()
    if not chave:
        return "erro", {"motivo": "GEMINI_API_KEY não configurada"}
    try:
        import requests
        evitar = "; ".join([t for t in (titulos_anteriores or [])[-40:] if t]) or "nenhum"
        leve = _video_leve(video_path)
        with open(leve, "rb") as f:
            dados_video = base64.b64encode(f.read()).decode()
        corpo = {"contents": [{"parts": [
                    {"inline_data": {"mime_type": "video/mp4", "data": dados_video}},
                    {"text": PROMPT + "\nNão repita nem pareça com estes títulos já usados: " + evitar}]}],
                 "generationConfig": {"temperature": 0.4, "responseMimeType": "application/json"}}
        for rodada in range(3):
            if not curadoria_ia.modelos_disponiveis():
                print("Cota do Gemini acabou em todos os modelos: paro de tentar nesta rodada.")
                break
            if rodada:
                print(f"Checagem anti-strike: Gemini ocupado, tentando de novo em {30*rodada}s...")
                time.sleep(30 * rodada)
            for modelo in curadoria_ia.modelos_disponiveis():
                try:
                    resp = requests.post(
                        f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent",
                        headers={"x-goog-api-key": chave, "Content-Type": "application/json"},
                        json=corpo, timeout=90)
                    curadoria_ia.marcar_se_esgotado(modelo, resp.status_code)
                    if resp.status_code != 200:
                        print(f"Anti-strike Gemini ({modelo}) respondeu {resp.status_code}: {resp.text[:200]}")
                        continue
                    texto = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                    texto = texto.strip().strip("`").replace("json\n", "", 1)
                    d = json.loads(texto)
                    if isinstance(d, list) and d:
                        d = d[0]
                    print(f"Anti-strike Gemini ({modelo}): {json.dumps(d, ensure_ascii=False)[:600]}")
                    if isinstance(d, dict):
                        ULTIMA_ANALISE.update(d)
                    return "ok", d
                except Exception as e:
                    print(f"Anti-strike Gemini ({modelo}) falhou: {e}")
        return "erro", {"motivo": "nenhum modelo do Gemini respondeu"}
    except Exception as e:
        return "erro", {"motivo": str(e)}


def _borrar_e_silenciar(video_path, out_path, caixas, tirar_som):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", video_path], capture_output=True, text=True, check=True)
    w, h = [int(x) for x in r.stdout.strip().split(",")[:2]]
    filtros = []
    atual = "[0:v]"
    for i, c in enumerate(caixas):
        try:
            y0, x0, y1, x1 = [float(v) for v in c["box_2d"]]
        except Exception:
            continue
        # margem de 3% pra cobrir bem
        x0, y0 = max(0, x0 - 30), max(0, y0 - 30)
        x1, y1 = min(1000, x1 + 30), min(1000, y1 + 30)
        bx, by = int(w * x0 / 1000) // 2 * 2, int(h * y0 / 1000) // 2 * 2
        bw, bh = max(4, int(w * (x1 - x0) / 1000) // 2 * 2), max(4, int(h * (y1 - y0) / 1000) // 2 * 2)
        if bw * bh > 0.25 * w * h:  # área grande demais: borrar estragaria o vídeo
            print(f"Marca grande demais pra borrar ({c.get('o_que')}).")
            return None
        filtros.append(f"{atual}split[b{i}][c{i}];[c{i}]crop={bw}:{bh}:{bx}:{by},boxblur=20:3[k{i}];"
                       f"[b{i}][k{i}]overlay={bx}:{by}[v{i}]")
        atual = f"[v{i}]"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", video_path]
    if tirar_som:
        # troca o som original por silêncio (a narração e a nossa música entram depois)
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
    if filtros:
        cmd += ["-filter_complex", ";".join(filtros), "-map", atual]
    else:
        cmd += ["-map", "0:v"]
    if tirar_som:
        cmd += ["-map", "1:a", "-shortest"]
    else:
        cmd += ["-map", "0:a?"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac", "-b:a", "160k", out_path]
    subprocess.run(cmd, check=True, timeout=300)
    return out_path


def checar_e_limpar(video_path, out_path="/tmp/kwai_limpo.mp4", titulos_anteriores=None, ignorar_crianca=False):
    """
    Devolve (decisao, caminho, motivo):
      decisao = 'postar'   -> caminho é o vídeo seguro (pode ter sido borrado/silenciado)
                'descartar'-> não posta este vídeo nunca
                'crianca'  -> possível menor de idade: não posta este vídeo nunca
                'erro'     -> Gemini fora do ar, não posta nada agora
    """
    status, d = analisar_video(video_path, titulos_anteriores)
    if status != "ok":
        return "erro", None, d.get("motivo", "erro")
    motivo = str(d.get("motivo", ""))[:200]
    if not ignorar_crianca and (d.get("menor_de_idade") is None or _sim(d.get("menor_de_idade"))):
        # Na dúvida (ou se o Gemini não respondeu esse campo) trata como criança
        return "crianca", None, f"Gemini: {str(d.get('motivo_menor', 'possível menor'))[:150]}"
    if _sim(d.get("tv_filme_novela_esporte")):
        return "descartar", None, f"TV/filme/novela/esporte: {motivo}"
    if _sim(d.get("conteudo_proibido")):
        return "descartar", None, f"conteúdo proibido: {motivo}"
    tirar_som = False
    if _sim(d.get("musica_com_direitos")):
        if _sim(d.get("graca_depende_do_som")):
            return "descartar", None, f"música com direitos ({d.get('musica_qual','')}) e a graça depende do som"
        tirar_som = True
        print(f"Música com direitos ({d.get('musica_qual','')}): tirando o som original, a piada é visual.")
    caixas = [c for c in (d.get("marcas_para_borrar") or []) if isinstance(c, dict) and c.get("box_2d")]
    if not caixas and not tirar_som:
        return "postar", video_path, "limpo"
    if caixas:
        print(f"Borrando {len(caixas)} marca(s): {[c.get('o_que') for c in caixas]}")
    try:
        res = _borrar_e_silenciar(video_path, out_path, caixas, tirar_som)
    except Exception as e:
        return "descartar", None, f"não consegui limpar o vídeo: {e}"
    if not res:
        return "descartar", None, "marca/logo grande demais pra esconder sem estragar o vídeo"
    return "postar", res, ("som original removido; " if tirar_som else "") + (f"{len(caixas)} marca(s) borrada(s)" if caixas else "")
