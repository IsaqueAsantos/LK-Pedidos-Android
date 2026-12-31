"""Pedido por voz: grava o microfone, transcreve e identifica itens e quantidades."""
import json
import os
import re
import sys
import unicodedata
from array import array
from difflib import SequenceMatcher
from utils import writable_path, salvar_json

TAXA = 16000  # Hz, mono, 16 bits


# ========= GRAVAÇÃO =========
class Gravador:
    def __init__(self):
        self._stream = None
        self._partes = []

    def iniciar(self):
        import sounddevice as sd  # importado aqui: se faltar, o app continua abrindo
        self._partes = []
        self._stream = sd.RawInputStream(
            samplerate=TAXA, channels=1, dtype="int16",
            callback=lambda dados, *_: self._partes.append(bytes(dados)),
        )
        self._stream.start()

    def parar(self) -> bytes:
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        return b"".join(self._partes)


def _dividir(audio: bytes, minimo=12, maximo=20):
    """Corta áudios longos no ponto mais silencioso, para não partir palavras."""
    seg = TAXA * 2
    janela = int(seg * 0.3) // 2 * 2
    while len(audio) > maximo * seg:
        corte = min(
            range(minimo * seg, maximo * seg - janela, janela),
            key=lambda i: sum(map(abs, array("h", audio[i:i + janela]))),
        ) + janela // 2
        corte -= corte % 2
        yield audio[:corte]
        audio = audio[corte:]
    yield audio


def _usar_flac_embutido():
    """No Windows (inclusive ARM64), usa o FLAC que vem com o SpeechRecognition.

    A biblioteca só o escolhe em processadores x86; no ARM ele roda por emulação.
    """
    if os.name != "nt":
        return
    import speech_recognition as sr
    flac = os.path.join(os.path.dirname(sr.__file__), "flac-win32.exe")
    if not os.path.isfile(flac):
        raise RuntimeError(f"flac-win32.exe não encontrado em {flac}")
    sys.modules[sr.AudioData.__module__].get_flac_converter = lambda: flac


def transcrever(audio: bytes, itens: list) -> str:
    """Usa o reconhecimento de voz do Google (precisa de internet)."""
    import speech_recognition as sr
    _usar_flac_embutido()
    reconhecedor = sr.Recognizer()
    reconhecedor.operation_timeout = 20
    textos = []
    for parte in _dividir(audio):
        try:
            resposta = reconhecedor.recognize_google(
                sr.AudioData(parte, TAXA, 2), language="pt-BR", show_all=True)
        except sr.UnknownValueError:
            continue
        if resposta:  # vem vazio quando não há fala
            opcoes = [a["transcript"] for a in resposta["alternative"] if a.get("transcript")]
            textos.append(escolher_transcricao(opcoes, itens))
    return " ".join(textos)


# ========= INTERPRETAÇÃO =========
_NUMEROS = {
    "um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5,
    "seis": 6, "sete": 7, "oito": 8, "nove": 9, "dez": 10, "onze": 11, "doze": 12,
    "treze": 13, "quatorze": 14, "catorze": 14, "quinze": 15, "dezesseis": 16,
    "dezessete": 17, "dezoito": 18, "dezenove": 19, "vinte": 20, "trinta": 30,
    "quarenta": 40, "cinquenta": 50, "sessenta": 60, "setenta": 70,
    "oitenta": 80, "noventa": 90, "cem": 100,
}
# variações de fala/escrita -> forma única (vale para a fala e para o catálogo)
_APELIDOS = {
    "lucky": "luck", "sapoerna": "sampoerna", "chesterfiel": "chesterfield",
    "winton": "winston", "sao": "san", "massa": "maco", "un": "unidade",
}
_IGNORAR = {
    "de", "da", "do", "o", "a", "os", "as", "quero", "adiciona", "adicionar",
    "coloca", "colocar", "pacote", "por", "favor", "tambem", "ai", "entao",
}
_SEPARADORES = {"|", "e", "mais", "depois"}


def _normalizar(texto: str) -> list:
    t = unicodedata.normalize("NFD", texto.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    t = t.replace("c/", "com ").replace("&", "")
    t = re.sub(r"\b(l e m|ele e eme)\b", "lm", t)
    t = re.sub(r"[,.;]", " | ", t)
    t = re.sub(r"[^a-z0-9|]+", " ", t)
    t = re.sub(r"\bmeia duzia\b", "6", t)
    t = re.sub(r"\b(uma )?duzia\b", "12", t)
    t = re.sub(r"\bmeio litro\b", "500 ml", t)
    t = re.sub(r"\bsem gas\b", "", t)

    palavras = []
    for p in t.split():
        p = str(_NUMEROS.get(p, p))
        # "vinte e cinco" -> 25
        if (p.isdigit() and int(p) < 10 and len(palavras) > 1 and palavras[-1] == "e"
                and palavras[-2].isdigit() and 20 <= int(palavras[-2]) < 100
                and int(palavras[-2]) % 10 == 0):
            palavras.pop()
            palavras[-1] = str(int(palavras[-1]) + int(p))
            continue
        palavras.append(p)

    # números que fazem parte do nome do produto não são quantidade
    t = " ".join(palavras)
    t = re.sub(r"\b(\d+) ?(l|litro|litros)\b", r"\1l", t)
    t = re.sub(r"\b(600|500)( ?ml)?\b", r"\1ml", t)
    t = re.sub(r"\bred 8\b", "red8", t)

    saida = []
    for p in t.split():
        if len(p) > 3 and p.endswith("s") and p not in _SEPARADORES:
            p = p[:-1]
        p = _APELIDOS.get(p, p)
        if p not in _IGNORAR:
            saida.append(p)
    return saida


def _separar(palavras: list) -> list:
    """Divide a fala em [nome_falado, quantidade ou None]."""
    uteis = [p for p in palavras if p not in _SEPARADORES]
    # "marlboro box 2, camel 3" (quantidade depois do nome)
    depois = bool(uteis) and not uteis[0].isdigit() and uteis[-1].isdigit()

    linhas, nome, qtd = [], [], None

    def fechar():
        nonlocal nome, qtd
        if nome:
            linhas.append([" ".join(nome), qtd])
            nome, qtd = [], None

    for p in palavras:
        if p.isdigit():
            if depois:
                if nome:
                    qtd = int(p)
                    fechar()
                elif linhas:
                    linhas[-1][1] = int(p)
            else:
                fechar()
                qtd = int(p)
        elif p in _SEPARADORES:
            fechar()
        else:
            nome.append(p)
    fechar()
    if qtd is not None and linhas and linhas[-1][1] is None:
        linhas[-1][1] = qtd
    return linhas


def escolher_transcricao(opcoes: list, itens: list) -> str:
    """Entre as versões que o Google devolve, fica com a que mais combina com o catálogo."""
    def pontos(texto):
        return sum(1 if r["certeza"] else -1 for r in interpretar_pedido(texto, itens))
    return max(opcoes, key=pontos, default="")  # empate: a primeira (mais provável)


# ========= APELIDOS APRENDIDOS =========
def _arquivo_apelidos():
    return writable_path("data/apelidos_voz.json")


def carregar_apelidos() -> dict:
    try:
        with open(_arquivo_apelidos(), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def aprender(escolhas: list):
    """escolhas: [(falado, item_id)] confirmadas pelo usuário."""
    if escolhas:
        salvar_json(_arquivo_apelidos(), {**carregar_apelidos(), **dict(escolhas)})


# ========= SEMELHANÇA =========
def _fonetica(p: str) -> str:
    """Aproxima grafias que soam igual: Kent/Quent, Lucky/Luque, Winston/Uinston."""
    for a, b in (("ph", "f"), ("th", "t"), ("ck", "c"), ("qu", "c"), ("k", "c"),
                 ("w", "u"), ("y", "i"), ("z", "s"), ("h", "")):
        p = p.replace(a, b)
    return re.sub(r"(.)\1", r"\1", p)


def ordenar_por_semelhanca(falado: str, itens: list) -> list:
    alvo = _fonetica(falado)

    def nota(item):
        nome = " ".join(_normalizar(item["nome"]))
        return SequenceMatcher(None, alvo, _fonetica(nome)).ratio()

    return sorted(itens, key=nota, reverse=True)


def _parecido(a: str, b: str) -> float:
    if a == b:
        return 1.0
    if any(c.isdigit() for c in a + b):
        return 0.0
    r = max(SequenceMatcher(None, a, b).ratio(),
            SequenceMatcher(None, _fonetica(a), _fonetica(b)).ratio())
    return r if r >= 0.8 else 0.0


def _candidatos(nome: str, catalogo: list):
    """Retorna (itens candidatos, tem_certeza)."""
    falado = nome.split()
    notas = []
    for item, palavras in catalogo:
        livres = list(palavras)
        sobra_fala, erro = 0, 0.0
        for p in falado:
            melhor = max(livres, key=lambda q: _parecido(p, q), default=None)
            nota = _parecido(p, melhor) if melhor else 0.0
            if nota:
                livres.remove(melhor)
                erro += 1 - nota
            else:
                sobra_fala += 1
        if sobra_fala * 2 < len(falado):  # entendeu mais da metade
            notas.append(((sobra_fala, len(livres), erro), item))
    if not notas:
        return [], False

    notas.sort(key=lambda n: n[0])
    melhor = notas[0][0]
    if melhor[0] == 0:
        completos = [n for n in notas if n[0][0] == 0]
        exato = melhor[1] == 0 and (len(completos) == 1 or completos[1][0] != melhor)
        if exato or len(completos) == 1:
            return [completos[0][1]], True
        return [i for _, i in completos], False
    return [i for n, i in notas if n[0] == melhor[0]][:8], False


def interpretar_pedido(texto: str, itens: list) -> list:
    """[{falado, qtd, qtd_informada, candidatos, certeza}]"""
    catalogo = [(i, [p for p in _normalizar(i["nome"]) if p != "|"]) for i in itens]
    apelidos = carregar_apelidos()
    por_id = {i["id"]: i for i in itens}
    resultado = []
    for falado, qtd in _separar(_normalizar(texto)):
        if apelidos.get(falado) in por_id:  # já confirmado antes
            candidatos, certeza = [por_id[apelidos[falado]]], True
        else:
            candidatos, certeza = _candidatos(falado, catalogo)
        resultado.append({
            "falado": falado,
            "qtd": qtd if qtd is not None else 1,
            "qtd_informada": qtd is not None,
            "candidatos": candidatos,
            "certeza": certeza,
        })
    return resultado
