"""
Narração original em cada Short.
O Gemini assiste o vídeo JÁ EDITADO, escreve comentários engraçados novos sobre
o que acontece (do começo até o final) e a voz do Gemini narra por cima.
Sempre a mesma voz; as falas usadas ficam guardadas no historico.json para nunca repetir.
Se qualquer coisa falhar, o vídeo segue sem narração (o robô nunca deixa de postar).
"""
import os
import re
import json
import base64
import subprocess
import unicodedata
from difflib import SequenceMatcher

VOZ_GEMINI = "Puck"  # voz fixa do canal (masculina, animada)
MODELOS_TEXTO = ["gemini-3.5-flash", "gemini-3.8-flash", "gemini-flash-latest"]
MODELOS_VOZ = ["gemini-3.8-flash-tts", "gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"]
VOZ_RESERVA_EDGE = "pt-BR-AntonioNeural"


def _dur(path):
    try:
        out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                       "-of", "csv=p=0", path]).decode().strip()
        return float(out)
    except Exception:
        return 0.0


def _norm(t):
    t = unicodedata.normalize("NFKD", (t or "").lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", t).split())


def fala_repetida(fala, anteriores_norm, limite=0.72):
    n = _norm(fala)
    if len(n) < 4:
        return True
    for a in anteriores_norm:
        if n == a or SequenceMatcher(None, n, a).ratio() >= limite:
            return True
    return False


def _partes_do_video(video_path, dur):
    partes = []
    if os.path.getsize(video_path) <= 18 * 1024 * 1024:
        with open(video_path, "rb") as f:
            partes.append({"inline_data": {"mime_type": "video/mp4", "data": base64.b64encode(f.read()).decode()}})
        return partes
    for i in range(10):
        t = dur * (i + 0.5) / 10
        q = f"/tmp/narr_quadro_{i}.jpg"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", video_path,
                        "-frames:v", "1", "-vf", "scale=480:-2", q],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
        if os.path.exists(q):
            partes.append({"text": f"Quadro no segundo {t:.1f}:"})
            with open(q, "rb") as f:
                partes.append({"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(f.read()).decode()}})
    return partes


def gerar_roteiro(video_path, falas_anteriores, chave):
    """Devolve lista [{'inicio': s, 'fala': '...'}] com comentários novos do começo ao fim do vídeo."""
    import requests
    dur = _dur(video_path)
    if dur <= 2:
        return []
    partes = _partes_do_video(video_path, dur)
    if not partes:
        return []
    anteriores_norm = [_norm(f) for f in falas_anteriores]
    evitar = " | ".join(falas_anteriores[-60:]) or "nenhuma"
    qtd = 2 if dur < 12 else (3 if dur < 25 else 4)
    instrucao = (
        f"Você é o narrador de um canal brasileiro de humor no YouTube Shorts. Este vídeo tem {dur:.1f} segundos. "
        f"Assista com atenção e escreva {qtd} comentários falados, em português do Brasil, bem animados, "
        "do jeito que um brasileiro engraçado comenta vendo o vídeo com os amigos e rindo junto.\n"
        "Regras:\n"
        "- Cada comentário fala de algo ESPECÍFICO que acontece naquele momento do vídeo (nada genérico como 'olha isso' ou 'tente não rir').\n"
        "- Distribua do começo até o final: o primeiro nos 2 primeiros segundos e o último reagindo ao final/desfecho.\n"
        "- Curtos: no máximo 12 palavras cada, para caber sem atrapalhar o som do vídeo.\n"
        "- Deixe espaço: não comente em cima do momento mais engraçado, comente logo depois.\n"
        "- Não invente nomes, não use palavrão pesado, não peça like.\n"
        "- NUNCA repita nem pareça com estas falas que o canal já usou: " + evitar + "\n"
        "Responda só com JSON: {\"falas\": [{\"inicio\": segundos, \"fala\": \"...\"}]}"
    )
    corpo_base = {"contents": [{"parts": partes + [{"text": instrucao}]}]}
    for tentativa, temp in enumerate([0.9, 1.1, 1.3]):
        corpo = dict(corpo_base)
        corpo["generationConfig"] = {"temperature": temp, "responseMimeType": "application/json"}
        for modelo in MODELOS_TEXTO:
            try:
                r = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent",
                    headers={"x-goog-api-key": chave, "Content-Type": "application/json"},
                    json=corpo, timeout=120)
                if r.status_code != 200:
                    print(f"Roteiro Gemini ({modelo}) respondeu {r.status_code}: {r.text[:200]}")
                    continue
                texto = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                texto = texto.strip().strip("`").replace("json\n", "", 1)
                dados = json.loads(texto)
                itens = dados.get("falas", []) if isinstance(dados, dict) else dados
                roteiro, usadas = [], list(anteriores_norm)
                for it in itens:
                    fala = " ".join(str(it.get("fala", "")).split()).strip()
                    try:
                        ini = max(0.0, min(float(it.get("inicio", 0)), dur - 1.0))
                    except Exception:
                        continue
                    if not fala or fala_repetida(fala, usadas):
                        print(f"Fala descartada (repetida/vazia): {fala}")
                        continue
                    usadas.append(_norm(fala))
                    roteiro.append({"inicio": ini, "fala": fala})
                if len(roteiro) >= 2:
                    roteiro.sort(key=lambda x: x["inicio"])
                    print(f"Roteiro da narração ({modelo}): {roteiro}")
                    return roteiro
                print("Roteiro com falas repetidas, pedindo outro...")
                break
            except Exception as e:
                print(f"Roteiro Gemini ({modelo}) falhou: {e}")
    return []


def falar_gemini(texto, out_wav, chave):
    import requests
    corpo = {
        "contents": [{"parts": [{"text": "Fale em português do Brasil, bem animado e rindo, como quem comenta um vídeo engraçado com os amigos: " + texto}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": VOZ_GEMINI}}},
        },
    }
    for modelo in MODELOS_VOZ:
        try:
            r = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent",
                headers={"x-goog-api-key": chave, "Content-Type": "application/json"},
                json=corpo, timeout=120)
            if r.status_code != 200:
                print(f"Voz Gemini ({modelo}) respondeu {r.status_code}: {r.text[:200]}")
                continue
            parte = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
            pcm = base64.b64decode(parte["data"])
            m = re.search(r"rate=(\d+)", parte.get("mimeType", ""))
            rate = m.group(1) if m else "24000"
            raw = out_wav + ".pcm"
            with open(raw, "wb") as f:
                f.write(pcm)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", rate, "-ac", "1",
                            "-i", raw, out_wav], check=True)
            if _dur(out_wav) > 0.3:
                return True
        except Exception as e:
            print(f"Voz Gemini ({modelo}) falhou: {e}")
    return False


def falar_reserva(texto, out_wav):
    """Reserva grátis caso a voz do Gemini esteja fora do ar."""
    try:
        import asyncio
        import edge_tts
        mp3 = out_wav + ".mp3"
        asyncio.run(edge_tts.Communicate(texto, VOZ_RESERVA_EDGE, rate="+10%").save(mp3))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-ar", "24000", "-ac", "1", out_wav], check=True)
        return _dur(out_wav) > 0.3
    except Exception as e:
        print(f"Voz reserva falhou: {e}")
        return False


def mixar_narracao(video_path, clipes, out_path):
    """clipes: [(inicio, wav)]. Coloca as falas nos tempos certos, sem sobrepor,
    e abaixa o som do vídeo só enquanto o narrador fala."""
    dur_video = _dur(video_path)
    ajustados, fim_anterior = [], 0.0
    for ini, wav in clipes:
        d = _dur(wav)
        ini = max(ini, fim_anterior + 0.25)
        if ini + d > dur_video - 0.1:
            ini = max(fim_anterior + 0.1, dur_video - d - 0.1)
        if ini < 0 or ini + d > dur_video + 0.05:
            print(f"Fala não coube no vídeo, pulando: {wav}")
            continue
        ajustados.append((ini, wav))
        fim_anterior = ini + d
    if not ajustados:
        return None
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", video_path]
    filtros = []
    for i, (ini, wav) in enumerate(ajustados, start=1):
        cmd += ["-i", wav]
        ms = int(ini * 1000)
        filtros.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo,volume=2.2,adelay={ms}|{ms}[n{i}]")
    rotulos = "".join(f"[n{i}]" for i in range(1, len(ajustados) + 1))
    filtros.append(f"{rotulos}amix=inputs={len(ajustados)}:duration=longest:normalize=0,apad[narr]")
    filtros.append("[narr]asplit=2[narr_mix][narr_sc]")
    filtros.append("[0:a]aresample=44100,aformat=channel_layouts=stereo[orig]")
    filtros.append("[orig][narr_sc]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=350[orig_duck]")
    filtros.append("[orig_duck][narr_mix]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.98[a]")
    cmd += ["-filter_complex", ";".join(filtros), "-map", "0:v", "-map", "[a]",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
            "-t", f"{dur_video:.3f}", out_path]
    subprocess.run(cmd, check=True)
    return out_path


def narrar_video(video_path, historico, out_path="/tmp/kwai_shorts_narrado.mp4"):
    """Devolve (caminho_do_video, falas_usadas). Em caso de erro devolve o vídeo original e []."""
    chave = os.getenv("GEMINI_API_KEY", "").strip()
    if not chave:
        print("Sem GEMINI_API_KEY: vídeo vai sem narração.")
        return video_path, []
    try:
        anteriores = list(historico.get("falas_narracao", []))
        roteiro = gerar_roteiro(video_path, anteriores, chave)
        if not roteiro:
            print("Não consegui um roteiro inédito: vídeo vai sem narração.")
            return video_path, []
        clipes = []
        for i, item in enumerate(roteiro):
            wav = f"/tmp/narr_fala_{i}.wav"
            ok = falar_gemini(item["fala"], wav, chave) or falar_reserva(item["fala"], wav)
            if ok:
                clipes.append((item["inicio"], wav, item["fala"]))
        if not clipes:
            return video_path, []
        final = mixar_narracao(video_path, [(c[0], c[1]) for c in clipes], out_path)
        if not final:
            return video_path, []
        falas = [c[2] for c in clipes]
        print(f"Narração original aplicada: {falas}")
        return final, falas
    except Exception as e:
        print(f"Narração falhou ({e}): vídeo vai sem narração.")
        return video_path, []
