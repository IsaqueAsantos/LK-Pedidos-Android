"""Rode depois do pyinstaller: gera o .zip para anexar na release."""
import json
import zipfile
from pathlib import Path

pasta = Path("dist/script")
if not (pasta / "script.exe").is_file():
    raise SystemExit("Gere o programa antes: pyinstaller script.spec --noconfirm")
versao = json.loads(Path("version.json").read_text(encoding="utf-8-sig"))["version"]
destino = Path("dist") / f"LK-{versao}.zip"
privados = {"pedidos.json", "historico.json"}  # dados de clientes não vão para a release
with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
    for arq in pasta.rglob("*"):
        rel = arq.relative_to(pasta)
        if arq.is_file() and "exports" not in rel.parts and arq.name not in privados:
            z.write(arq, rel.as_posix())
print(f"Anexe {destino} na release com a tag v{versao}")
