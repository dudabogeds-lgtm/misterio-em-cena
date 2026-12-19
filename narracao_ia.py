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
_ZONA_RISADA = None  # (inicio, fim) da risada original, usado pra cortar a música antes da piada
_MOMENTO_GEMINI = None
_FALAS_ORIGINAIS = []  # trechos [(ini, fim)] em que alguém fala/grita/ri no vídeo original (o narrador nunca entra neles)
_FIM_ULTIMA_FALA = None  # segundo em que o narrador termina a última fala  # segundo do momento mais engraçado segundo o Gemini (pista pra achar a risada)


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
        "- NUNCA fale por cima das falas, gritos ou risadas das pessoas do vídeo: coloque cada fala sua só nos momentos em que ninguém do vídeo está falando.\n"
        "- Liste também TODOS os trechos em que alguém do vídeo fala, grita, canta ou ri (com início e fim em segundos).\n"
        "- Não invente nomes, não use palavrão pesado, não peça like nem inscrição.\n"
        "- NUNCA repita nem pareça com estas falas que o canal já usou: " + evitar + "\n"
        "- Diga também em que segundo acontece o MOMENTO MAIS ENGRAÇADO (o clímax / a risada original do vídeo).\n"
        "Responda só com JSON: {\"momento_engracado\": segundos, \"falas_originais\": [{\"inicio\": segundos, \"fim\": segundos}], \"falas\": [{\"inicio\": segundos, \"fala\": \"...\"}]}"
    )
    corpo_base = {"contents": [{"parts": partes + [{"text": instrucao}]}]}
    for tentativa, temp in enumerate([0.9, 1.1, 1.3]):
        corpo = dict(corpo_base)
        corpo["generationConfig"] = {"temperature": temp, "responseMimeType": "application/json"}
        try:
            import curadoria_ia as _cur
            modelos_ok = _cur.modelos_disponiveis(MODELOS_TEXTO)
        except Exception:
            _cur, modelos_ok = None, MODELOS_TEXTO
        if not modelos_ok:
            print("Cota do Gemini acabou: sem roteiro de narração nesta rodada.")
            return []
        for modelo in modelos_ok:
            try:
                r = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent",
                    headers={"x-goog-api-key": chave, "Content-Type": "application/json"},
                    json=corpo, timeout=120)
                if _cur:
                    _cur.marcar_se_esgotado(modelo, r.status_code)
                if r.status_code != 200:
                    print(f"Roteiro Gemini ({modelo}) respondeu {r.status_code}: {r.text[:200]}")
                    continue
                texto = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                texto = texto.strip().strip("`").replace("json\n", "", 1)
                dados = json.loads(texto)
                itens = dados.get("falas", []) if isinstance(dados, dict) else dados
                if isinstance(dados, dict):
                    try:
                        global _MOMENTO_GEMINI
                        _MOMENTO_GEMINI = max(0.0, min(float(dados.get("momento_engracado")), dur))
                    except Exception:
                        pass
                    global _FALAS_ORIGINAIS
                    _FALAS_ORIGINAIS = []
                    for z in dados.get("falas_originais", []) or []:
                        try:
                            zi, zf = float(z.get("inicio")), float(z.get("fim"))
                            if zf > zi:
                                _FALAS_ORIGINAIS.append((max(0.0, zi - 0.2), min(dur, zf + 0.3)))
                        except Exception:
                            continue
                    print(f"Trechos com fala/risada original (narrador não entra): {_FALAS_ORIGINAIS}")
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


def _energia_audio(video_path, passo=0.25):
    """Volume (RMS) do áudio do vídeo a cada 'passo' segundos."""
    import numpy as np
    sr = 8000
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", video_path, "-vn", "-ac", "1",
                                   "-ar", str(sr), "-f", "s16le", "-"], timeout=120)
    a = np.frombuffer(raw, dtype=np.int16).astype(float)
    w = int(sr * passo)
    n = len(a) // w
    if n == 0:
        return np.zeros(0)
    return np.sqrt((a[:n * w].reshape(n, w) ** 2).mean(axis=1))


def detectar_momento_engracado(video_path, dica=None, inicio_min=2.0, passo=0.25):
    """Acha o trecho da RISADA / clímax ORIGINAL do vídeo (o pico de som mais forte),
    usando o segundo que o Gemini indicou como pista. Devolve (inicio, fim) ou None."""
    try:
        import numpy as np
        e = _energia_audio(video_path, passo)
        dur = len(e) * passo
        if len(e) < 8:
            return None
        suave = np.convolve(e, np.ones(4) / 4, mode="same")  # média de 1s
        i0 = min(int(inicio_min / passo), len(e) - 1)  # pula o gancho repetido do começo
        if dica is not None and dica >= inicio_min:
            c = int(dica / passo)
            lo, hi = max(i0, c - 8), min(len(e), c + 9)  # procura 2s antes/depois da dica
        else:
            lo, hi = max(i0, int(len(e) * 0.3)), len(e)
        if hi - lo < 2:
            lo, hi = i0, len(e)
        pico = lo + int(np.argmax(suave[lo:hi]))
        base = float(np.median(suave[i0:])) if len(suave[i0:]) else 0.0
        if suave[pico] < max(150.0, base * 1.3):
            if dica is None:
                return None
            ini, fim = max(0.0, dica - 0.5), min(dur, dica + 2.5)
            return ini, fim
        limiar = base + (suave[pico] - base) * 0.45
        a = pico
        while a > i0 and suave[a - 1] >= limiar and (pico - a) * passo < 2.0:
            a -= 1
        b = pico
        while b < len(e) - 1 and suave[b + 1] >= limiar and (b - pico) * passo < 3.5:
            b += 1
        ini = max(0.0, a * passo - 0.3)
        fim = min(dur, (b + 1) * passo + 0.5)
        if fim - ini < 1.5:
            fim = min(dur, ini + 1.5)
        return ini, fim
    except Exception as ex:
        print(f"Não consegui achar o momento da risada original: {ex}")
        return None


def _juntar_zonas(zonas):
    zonas = sorted((a, b) for a, b in zonas if b > a)
    out = []
    for a, b in zonas:
        if out and a <= out[-1][1] + 0.1:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def zonas_com_som_original(video_path, passo=0.25, folga=0.35):
    """Trava de segurança: mede o som REAL do vídeo e marca como protegido todo trecho
    em que tem fala, grito, risada ou barulho. Assim, mesmo que a IA não perceba uma fala,
    o narrador nunca entra por cima dela."""
    try:
        import numpy as np
        e = _energia_audio(video_path, passo)
        if len(e) == 0:
            return []
        suave = np.convolve(e, np.ones(2) / 2, mode="same")
        ref = float(np.percentile(suave, 90))
        limiar = max(350.0, ref * 0.12)
        zonas, ini = [], None
        for i, v in enumerate(suave):
            if v >= limiar and ini is None:
                ini = i
            elif v < limiar and ini is not None:
                zonas.append((max(0.0, ini * passo - folga), i * passo + folga))
                ini = None
        if ini is not None:
            zonas.append((max(0.0, ini * passo - folga), len(suave) * passo + folga))
        return _juntar_zonas(zonas)
    except Exception as ex:
        print(f"Aviso ao medir o som original: {ex}")
        return []


def _espacos_livres(dur_video, zonas):
    """Trechos em que ninguém do vídeo fala nem ri (onde o narrador pode entrar)."""
    livres, t = [], 0.0
    for a, b in _juntar_zonas(zonas):
        if a > t:
            livres.append((t, a))
        t = max(t, b)
    if t < dur_video - 0.1:
        livres.append((t, dur_video - 0.1))
    return livres


def mixar_narracao(video_path, clipes, out_path, zona_risada=None, zonas_fala=None):
    """clipes: [(inicio, wav)]. O narrador SÓ fala nos silêncios do vídeo original:
    nunca por cima das falas, gritos ou risadas das pessoas do vídeo (zonas_fala) nem do
    clímax (zona_risada). O som original não é abaixado. Fala que não cabe num silêncio é pulada."""
    dur_video = _dur(video_path)
    print(f"Duração do vídeo pra narrar: {dur_video:.1f}s")
    zonas = list(zonas_fala or [])
    zonas_som = zonas_com_som_original(video_path)
    print(f"Trechos com som original (fala/risada) protegidos: {[(round(a, 1), round(b, 1)) for a, b in zonas_som]}")
    zonas += zonas_som
    if zona_risada:
        zonas.append(tuple(zona_risada))
    livres = _espacos_livres(dur_video, zonas)
    print(f"Silêncios livres pro narrador: {[(round(a, 1), round(b, 1)) for a, b in livres]}")
    ocupados = []  # trechos já usados por outras falas do narrador
    ajustados = []
    for ini_desejado, wav in sorted(clipes, key=lambda c: c[0]):
        d = _dur(wav)
        if d <= 0:
            continue
        melhor = None
        for a, b in livres:
            # tira do silêncio o que outras falas do narrador já usaram
            pedacos = [(a, b)]
            for oa, ob in ocupados:
                novos = []
                for pa, pb in pedacos:
                    if ob <= pa or oa >= pb:
                        novos.append((pa, pb))
                    else:
                        if oa > pa:
                            novos.append((pa, oa))
                        if ob < pb:
                            novos.append((ob, pb))
                pedacos = novos
            for pa, pb in pedacos:
                pa2, pb2 = pa + 0.15, pb - 0.15
                espaco = pb2 - pa2
                if espaco < 0.6:
                    continue
                fator = d / espaco if d > espaco else 1.0
                if fator > 1.35:
                    continue
                d_final = d / fator
                ini = min(max(ini_desejado, pa2), pb2 - d_final)
                distancia = abs(ini - ini_desejado)
                if melhor is None or distancia < melhor[0]:
                    melhor = (distancia, ini, fator, d_final)
        if melhor is None or melhor[0] > 6.0:
            print(f"Fala pulada: não tem silêncio no vídeo pra ela sem atrapalhar as falas originais ({d:.1f}s): {wav}")
            continue
        _, ini, fator, d_final = melhor
        if fator > 1.02:
            rap = wav.replace(".wav", "_rap.wav")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-af", f"atempo={fator:.3f}", rap], check=True)
            wav = rap
            print(f"Fala acelerada {fator:.2f}x pra caber no silêncio.")
        ajustados.append((ini, wav))
        ocupados.append((ini - 0.25, ini + d_final + 0.25))
    if not ajustados:
        print("Nenhuma fala coube nos silêncios do vídeo: vai sem narração pra não atrapalhar o original.")
        return None
    ajustados.sort(key=lambda c: c[0])
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", video_path]
    filtros = []
    for i, (ini, wav) in enumerate(ajustados, start=1):
        cmd += ["-i", wav]
        ms = int(ini * 1000)
        filtros.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo,volume=2.2,adelay={ms}|{ms}[n{i}]")
    global _FIM_ULTIMA_FALA
    _FIM_ULTIMA_FALA = max(ini + _dur(wav) for ini, wav in ajustados)
    rotulos = "".join(f"[n{i}]" for i in range(1, len(ajustados) + 1))
    filtros.append(f"{rotulos}amix=inputs={len(ajustados)}:duration=longest:normalize=0,apad[narr]")
    reforco = ""
    if zona_risada:
        reforco = f",volume=2.5:enable='between(t,{zona_risada[0]:.2f},{zona_risada[1]:.2f})'"
    filtros.append(f"[0:a]aresample=44100,aformat=channel_layouts=stereo{reforco}[orig]")
    filtros.append("[orig][narr]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.98[a]")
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
        global _FALAS_ORIGINAIS
        _FALAS_ORIGINAIS = []
        # Economia de cota: mede os silêncios do vídeo SEM IA. Se não tem nenhuma pausa
        # onde o narrador caiba (fala do começo ao fim), nem pede roteiro pro Gemini.
        try:
            livres = _espacos_livres(_dur(video_path), zonas_com_som_original(video_path))
            maior = max([b - a for a, b in livres], default=0.0)
        except Exception:
            maior = 99.0
        if maior < 1.5:
            print(f"Sem pausa livre no som original (maior: {maior:.1f}s): vídeo vai sem narração, sem gastar pedido do Gemini.")
            return video_path, []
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
        zona = detectar_momento_engracado(video_path, dica=_MOMENTO_GEMINI)
        global _ZONA_RISADA
        _ZONA_RISADA = zona
        if zona:
            print(f"Risada/clímax original em {zona[0]:.1f}s-{zona[1]:.1f}s: narração não fala por cima e o som ganha reforço.")
        final = mixar_narracao(video_path, [(c[0], c[1]) for c in clipes], out_path, zona_risada=zona,
                               zonas_fala=_FALAS_ORIGINAIS)
        if not final:
            return video_path, []
        falas = [c[2] for c in clipes]
        print(f"Narração original aplicada: {falas}")
        return final, falas
    except Exception as e:
        print(f"Narração falhou ({e}): vídeo vai sem narração.")
        return video_path, []


def preparar_sem_narracao(video_path, out_path="/tmp/kwai_shorts_sem_narr.mp4"):
    """Plano B quando a IA não funciona (cota grátis acabou, etc.): o vídeo vai SEM narração,
    mas a risada original ainda é achada pelo som e ganha reforço de volume, e a música
    some na hora da risada. Se algo falhar, devolve o vídeo como estava."""
    global _ZONA_RISADA
    try:
        zona = detectar_momento_engracado(video_path, dica=_MOMENTO_GEMINI)
        _ZONA_RISADA = zona
        if not zona:
            print("Sem narração e sem risada clara detectada: vídeo segue com o som original.")
            return video_path
        dur = _dur(video_path)
        filtro = (f"aresample=44100,aformat=channel_layouts=stereo,"
                  f"volume=2.5:enable='between(t,{zona[0]:.2f},{zona[1]:.2f})',alimiter=limit=0.98")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video_path, "-af", filtro,
                        "-map", "0:v", "-map", "0:a", "-c:v", "copy",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
                        "-t", f"{dur:.3f}", out_path], check=True, timeout=300)
        print(f"Sem narração: risada original em {zona[0]:.1f}s-{zona[1]:.1f}s ganhou reforço de volume.")
        return out_path
    except Exception as e:
        print(f"Plano B sem narração falhou ({e}): vídeo segue como estava.")
        return video_path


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
        # Padrão dos canais de meme: a música SOME um instante antes da piada e durante a risada,
        # pra risada original "estourar" sozinha. Depois volta.
        corte = ""
        if _ZONA_RISADA:
            za, zb = _ZONA_RISADA
            corte = f"volume=0:enable='between(t,{max(0.0, za - 0.4):.2f},{zb:.2f})',"
        filtro = (
            f"[1:a]aresample=44100,aformat=channel_layouts=stereo,volume=0.05,{corte}"
            f"afade=t=in:st=0:d=0.3,afade=t=out:st={max(0.0, dur - 0.3):.2f}:d=0.3[mus];"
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


def normalizar_volume(video_path, out_path="/tmp/kwai_shorts_volume.mp4"):
    """Deixa o volume final do Short no padrão do YouTube (-14 LUFS), pra risada e falas
    ficarem bem audíveis no celular sem estourar. Se falhar, devolve o vídeo como estava."""
    try:
        dur = _dur(video_path)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video_path,
                        "-af", f"loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100,afade=t=out:st={max(0.0, dur - 0.3):.3f}:d=0.3",  # final sem estalo/chiado
                        "-map", "0:v", "-map", "0:a", "-c:v", "copy",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
                        "-t", f"{dur:.3f}", out_path], check=True, timeout=300)
        print("Volume final ajustado pro padrão do YouTube (-14 LUFS).")
        return out_path
    except Exception as e:
        print(f"Ajuste de volume falhou ({e}): vídeo segue como estava.")
        return video_path


def cortar_para_loop(video_path, out_path="/tmp/kwai_shorts_loop.mp4", dur_minima=8.0):
    """Padrão dos Shorts que viralizam: o vídeo acaba logo depois do desfecho (risada + última fala),
    sem tempo morto no final, e emenda direto no gancho do começo, fazendo a pessoa assistir de novo.
    Nunca corta fala nem risada. Se algo falhar, devolve o vídeo como estava."""
    try:
        dur = _dur(video_path)
        fins = [f for f in [(_ZONA_RISADA or (None, None))[1], _FIM_ULTIMA_FALA] if f]
        if not fins:
            return video_path
        corte = max(max(fins) + 0.4, dur_minima)
        if corte >= dur - 0.8:
            print("Final já está enxuto, não precisa cortar pro loop.")
            return video_path
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video_path, "-t", f"{corte:.3f}",
                        "-af", f"afade=t=out:st={max(0.0, corte - 0.15):.3f}:d=0.15",
                        "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", out_path],
                       check=True, timeout=300)
        print(f"Loop: cortei o tempo morto do final ({dur:.1f}s -> {corte:.1f}s), o vídeo emenda direto no gancho.")
        return out_path
    except Exception as e:
        print(f"Corte pro loop falhou ({e}): vídeo segue inteiro.")
        return video_path
