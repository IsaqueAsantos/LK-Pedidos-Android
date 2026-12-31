import json
from pathlib import Path
from utils import resource_path

def carregar_itens():
    caminho = Path(resource_path("data/itens.json")) 

    if not caminho.exists():
        return []

    with open(caminho, "r", encoding="utf-8") as f:
        return json.load(f)