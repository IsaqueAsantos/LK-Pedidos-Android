import sys
import os
import shutil
import json
import time

ANDROID = "ANDROID_ARGUMENT" in os.environ or os.environ.get("FLET_PLATFORM") == "android"
# no Android os dados ficam fora do pacote, para sobreviver às atualizações
DADOS_ANDROID = os.environ.get("FLET_APP_STORAGE_DATA") if ANDROID else None
GRAVAVEIS = ("data", "exports", "assets/images")
TELA = {"largura": 1200}


def L(largura: int) -> int:
    """Limita larguras fixas ao tamanho da tela."""
    return int(min(largura, TELA["largura"] - 40))


def preparar_dados():
    """1ª abertura no celular: copia dados e imagens sem sobrescrever."""
    if not DADOS_ANDROID:
        return
    raiz = os.path.dirname(os.path.abspath(__file__))
    for pasta in GRAVAVEIS:
        for atual, _, nomes in os.walk(os.path.join(raiz, pasta)):
            destino = os.path.join(DADOS_ANDROID, os.path.relpath(atual, raiz))
            os.makedirs(destino, exist_ok=True)
            for nome in nomes:
                if not os.path.exists(os.path.join(destino, nome)):
                    shutil.copy2(os.path.join(atual, nome), os.path.join(destino, nome))


def resource_path(relative_path: str) -> str:
    """Arquivos somente leitura — dentro do _internal/"""
    if DADOS_ANDROID and relative_path.startswith(GRAVAVEIS):
        return os.path.join(DADOS_ANDROID, relative_path)
    if hasattr(sys, '_MEIPASS'):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, relative_path)

def writable_path(relative_path: str) -> str:
    """Arquivos que o app escreve — ao lado do .exe"""
    if DADOS_ANDROID and relative_path.startswith(GRAVAVEIS):
        return os.path.join(DADOS_ANDROID, relative_path)
    if hasattr(sys, '_MEIPASS'):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, relative_path)

def salvar_imagem(origem: str, destino_sem_ext: str, lado: int = 400) -> str:
    """Salva miniatura WebP; se falhar, copia o original."""
    try:
        from PIL import Image, ImageOps
        destino = destino_sem_ext + ".webp"
        with Image.open(origem) as img:
            img = ImageOps.exif_transpose(img).convert("RGBA")
            img.thumbnail((lado, lado))
            img.save(destino, "WEBP", quality=82)
    except Exception as ex:
        print(f"[imagem] sem otimização: {ex}")
        destino = destino_sem_ext + os.path.splitext(origem)[1]
        shutil.copy2(origem, destino)
    return destino.replace("\\", "/")


# ── Caminhos ──
# Rodando pelo Python: pasta do projeto. No .exe: pasta _internal.
IMAGENS_DIR = resource_path("assets/images")
PREFIXO_IMAGEM = "_internal/assets/images/"  # formato gravado no itens.json


def imagem_src(ref: str) -> str:
    """Converte a referência do JSON no caminho real (ou default.png)."""
    caminho = os.path.join(IMAGENS_DIR, os.path.basename(ref or ""))
    if not os.path.isfile(caminho):
        caminho = os.path.join(IMAGENS_DIR, "default.png")
    return caminho


def salvar_imagem_item(origem: str, item_id: int) -> str:
    """Salva a imagem do item e devolve a referência para o JSON."""
    os.makedirs(IMAGENS_DIR, exist_ok=True)
    base = os.path.join(IMAGENS_DIR, f"item_{item_id}_{int(time.time())}")
    return PREFIXO_IMAGEM + os.path.basename(salvar_imagem(origem, base))


def salvar_json(caminho, dados):
    """Gravação segura: não corrompe o arquivo se o app fechar no meio."""
    caminho = os.fspath(caminho)
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    tmp = caminho + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(dados, f, indent=2, ensure_ascii=False)
    os.replace(tmp, caminho)
