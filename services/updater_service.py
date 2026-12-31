import json
import os
import shutil
import subprocess
import hashlib
import sys
import tempfile
import threading
import zipfile
import urllib.request
from pathlib import Path
from utils import resource_path

GITHUB_USER = "IsaqueAsantos"
GITHUB_REPO = "LK-Pedidos-Android"

_config_path = Path(resource_path("updater_config.json"))
GITHUB_TOKEN = (
    json.loads(_config_path.read_text(encoding="utf-8"))["token"]
    if _config_path.exists()
    else ""
)

# ── helpers ───────────────────────────────────────────────────────────────────

def get_current_version() -> str:
    # no .exe vale a versão embutida nele; um version.json solto ao lado é ignorado
    try:
        return json.loads(Path(resource_path("version.json")).read_text(encoding="utf-8-sig"))["version"]
    except Exception:
        return "0.0.0"


def _request(url: str, accept: str = "application/vnd.github+json"):
    req = urllib.request.Request(url, headers={"User-Agent": "LK-Updater", "Accept": accept})
    if GITHUB_TOKEN:  # não repassa o token no redirecionamento do download
        req.add_unredirected_header("Authorization", f"token {GITHUB_TOKEN}")
    return urllib.request.urlopen(req, timeout=60)


from utils import ANDROID


def _numero(versao: str) -> tuple:
    return tuple(int(n) for n in versao.lstrip("v").split(".") if n.isdigit())


# ── check ─────────────────────────────────────────────────────────────────────

def check_update() -> dict | None:
    try:
        url = f"https://api.github.com/repos/{GITHUB_USER}/{GITHUB_REPO}/releases/latest"
        with _request(url) as resp:
            release = json.load(resp)
        remota = release["tag_name"].lstrip("v")
        if _numero(remota) <= _numero(get_current_version()):
            return None
        pacote = next((a for a in release.get("assets", []) if a["name"].lower().endswith(".apk" if ANDROID else ".zip")), None)
        if not pacote:
            raise RuntimeError(f"a release {remota} não tem o arquivo do programa anexado")
        return {
            "version": remota,
            "tag": release["tag_name"],
            "files": [pacote["name"]],
            "n_files": 1,
            "asset_url": pacote["url"],
            "download_url": pacote.get("browser_download_url"),
            "release_notes": (release.get("body") or "").strip(),
            "release_url": release.get("html_url", ""),
        }
    except Exception as e:
        raise RuntimeError(f"Erro ao verificar atualização: {e}")


# ── apply ─────────────────────────────────────────────────────────────────────

PRESERVAR = ("data/", "exports/", "_internal/data/", "_internal/exports/")
SO_NOVOS = "_internal/assets/images/"


def _hash(arq: Path) -> str:
    return hashlib.sha256(arq.read_bytes()).hexdigest()


def instalar(novo: Path, app: Path, on_progress=None) -> int:
    """Troca só os arquivos diferentes. Em caso de erro, desfaz tudo."""
    mudar = []
    for origem in sorted(p for p in novo.rglob("*") if p.is_file()):
        rel = origem.relative_to(novo).as_posix()
        destino = app / rel
        if destino.exists() and (rel.startswith(PRESERVAR + (SO_NOVOS,)) or _hash(origem) == _hash(destino)):
            continue
        mudar.append((origem, destino, rel))
    feitos = []
    try:
        for i, (origem, destino, rel) in enumerate(mudar, 1):
            destino.parent.mkdir(parents=True, exist_ok=True)
            antigo = None
            if destino.exists():
                # o Windows deixa renomear um arquivo em uso, mas não sobrescrever
                antigo = destino.with_name(destino.name + ".old")
                os.replace(destino, antigo)
            feitos.append((destino, antigo))
            shutil.copy2(origem, destino)
            if on_progress:
                on_progress(i, len(mudar), rel)
    except Exception:
        for destino, antigo in reversed(feitos):
            if destino.exists():
                os.replace(destino, destino.with_name(destino.name + ".falha.old"))
            if antigo:
                os.replace(antigo, destino)
        raise
    return len(mudar)


def limpar_antigos():
    """Apaga, na abertura, as sobras da última atualização."""
    if getattr(sys, "frozen", False):
        for arq in Path(sys.executable).parent.rglob("*.old"):
            try:
                arq.unlink()
            except OSError:
                pass


def apply_update(update_info: dict, on_progress=None, on_done=None, on_error=None):
    def _run():
        try:
            if not getattr(sys, "frozen", False):
                raise RuntimeError("rodando pelo Python, atualize com git pull")
            if on_progress:
                on_progress(0, 1, f"Baixando {update_info['files'][0]}...")
            with tempfile.TemporaryDirectory(prefix="lk_update_") as tmp:
                temp = Path(tmp)
                with _request(update_info["asset_url"], "application/octet-stream") as resp:
                    with open(temp / "pacote.zip", "wb") as f:
                        shutil.copyfileobj(resp, f)
                with zipfile.ZipFile(temp / "pacote.zip") as z:
                    z.extractall(temp / "novo")
                novo = temp / "novo"
                if not (novo / Path(sys.executable).name).is_file() or not (novo / "_internal").is_dir():
                    raise RuntimeError("o zip precisa ter o .exe e a pasta _internal na raiz")
                total = instalar(novo, Path(sys.executable).parent, on_progress)
            if on_done:
                on_done(total)
        except Exception as e:
            if on_error:
                on_error(str(e))

    threading.Thread(target=_run, daemon=True).start()


def reiniciar():
    """Abre a versão nova; quem chama deve fechar o app em seguida."""
    subprocess.Popen([sys.executable], cwd=str(Path(sys.executable).parent),
                     env=dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1"))
