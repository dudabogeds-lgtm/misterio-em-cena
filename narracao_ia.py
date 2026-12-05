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
    qtd = 3 if dur < 12 else (4 if dur < 25 else 5)
    instrucao = (
        f"Você é o NARRADOR de um canal brasileiro de humor no YouTube Shorts, com personalidade própria: "
        f"um cara zoeiro, animado, que conta a cena como se fosse uma história pros amigos. Este vídeo tem {dur:.1f} segundos. "
        f"Assista com atenção e escreva {qtd} falas em português do Brasil que formem uma MINI HISTÓRIA com começo, meio e fim:\n"
        "1) GANCHO (no segundo 0): uma frase curta que prende quem tá passando o dedo, criando expectativa sobre ESTA cena "
        "(ex.: 'Esse cara achou que ia sair por cima...'). Sem entregar o final.\n"
        "2) MEIO: narre o que a pessoa está tentando fazer, com zoeira e exagero, como se você soubesse que vai dar ruim.\n"
        "3) FINAL: logo DEPOIS do momento mais engraçado, uma reação/piada sua que dá um sentido novo à cena (a sua opinião, não descrever o óbvio).\n"
        "Regras:\n"
        "- Tudo ESPECÍFICO deste vídeo (nada genérico como 'olha isso' ou 'tente não rir').\n"
        "- Curtas: no máximo 12 palavras cada, para caber sem atrapalhar o som do vídeo.\n"
        "- Nunca fale em cima do momento mais engraçado, deixe ele respirar e comente logo depois.\n"
        "- Não invente nomes, não use palavrão pesado, não peça like nem inscrição.\n"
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
        "contents": [{"parts": [{"text": "Diga rápido, animado e zoeiro: " + texto}]}],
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
            # corta silêncio do começo e do fim
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", rate, "-ac", "1",
                            "-i", raw, "-af",
                            "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                            "silenceremove=start_periods=1:start_threshold=-45dB,areverse",
                            out_wav], check=True)
            print(f"Voz Gemini ({modelo}): {_dur(out_wav):.1f}s -> {texto[:60]}")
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
    print(f"Duração do vídeo pra narrar: {dur_video:.1f}s")
    for idx, (ini, wav) in enumerate(clipes):
        d = _dur(wav)
        # espaço até a próxima fala (ou até o fim do vídeo)
        prox = clipes[idx + 1][0] if idx + 1 < len(clipes) else dur_video - 0.1
        espaco = max(0.5, max(prox, ini + 0.5) - max(ini, fim_anterior + 0.25))
        if d > espaco and d > 0:
            fator = min(1.45, d / espaco)
            if fator > 1.02:
                rap = wav.replace(".wav", "_rap.wav")
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-af", f"atempo={fator:.3f}", rap], check=True)
                wav, d = rap, _dur(rap)
                print(f"Fala acelerada {fator:.2f}x pra caber: {d:.1f}s")
        ini = max(ini, fim_anterior + 0.25)
        if ini + d > dur_video - 0.1:
            ini = max(fim_anterior + 0.1, dur_video - d - 0.1)
        if ini < 0 or ini + d > dur_video + 0.05:
            print(f"Fala não coube no vídeo ({d:.1f}s num vídeo de {dur_video:.1f}s), pulando: {wav}")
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


def aplicar_musica(video_path, out_path="/tmp/kwai_shorts_musica.mp4", pasta="assets/musicas", historico=None):
    """Coloca uma música ORIGINAL do canal (feita por IA, sem direitos de terceiros) bem baixinha de fundo.
    Alterna as faixas para não repetir a mesma em seguida. Se falhar, devolve o vídeo sem música."""
    try:
        import random
        if not os.path.isdir(pasta):
            return video_path, None
        faixas = sorted(f for f in os.listdir(pasta) if f.lower().endswith((".mp3", ".wav", ".m4a")))
        if not faixas:
            return video_path, None
        ultimas = list((historico or {}).get("musicas_usadas", []))[-2:]
        opcoes = [f for f in faixas if f not in ultimas] or faixas
        escolhida = random.choice(opcoes)
        dur = _dur(video_path)
        inicio = random.uniform(0, max(0.0, _dur(os.path.join(pasta, escolhida)) - min(dur, 25)))
        # Bem baixinha (volume 0.05) e ainda abaixa sozinha quando o meme ou a narração têm som,
        # pra nunca atrapalhar a graça do vídeo.
        filtro = (
            f"[1:a]aresample=44100,aformat=channel_layouts=stereo,volume=0.05,"
            f"afade=t=in:st=0:d=0.6,afade=t=out:st={max(0.0, dur - 1.0):.2f}:d=1.0[mus];"
            "[0:a]aresample=44100,aformat=channel_layouts=stereo,asplit=2[orig][orig_sc];"
            "[mus][orig_sc]sidechaincompress=threshold=0.02:ratio=6:attack=15:release=400[mus_duck];"
            "[orig][mus_duck]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.98[a]"
        )
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video_path,
                        "-stream_loop", "-1", "-ss", f"{inicio:.2f}", "-i", os.path.join(pasta, escolhida),
                        "-filter_complex", filtro, "-map", "0:v", "-map", "[a]",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
                        "-t", f"{dur:.3f}", out_path], check=True)
        print(f"Música original de fundo aplicada: {escolhida}")
        return out_path, escolhida
    except Exception as e:
        print(f"Música de fundo falhou ({e}): vídeo segue sem música.")
        return video_path, None
