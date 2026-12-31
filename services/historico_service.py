
import json
from pathlib import Path
from datetime import datetime
from utils import resource_path, salvar_json

HISTORICO_PATH = Path(resource_path("data/historico.json"))
MAX_HISTORICO = 30

def carregar_historico():
    if not HISTORICO_PATH.exists():
        return []
    try:
        with open(HISTORICO_PATH, "r", encoding="utf-8") as f:
            conteudo = f.read().strip()
            if not conteudo:  # ← arquivo vazio
                return []
            return json.loads(conteudo)
    except (json.JSONDecodeError, ValueError):
        return []  # ← JSON corrompido

def salvar_historico(historico):
    salvar_json(HISTORICO_PATH, historico)

def arquivar_pedido(pedido: dict):
    historico = carregar_historico()
    pedido_arquivado = dict(pedido)
    pedido_arquivado["finalizado_em"] = datetime.now().strftime("%d/%m/%Y %H:%M")
    historico.append(pedido_arquivado)

    # ← mantém só os últimos 30
    if len(historico) > MAX_HISTORICO:
        historico = historico[-MAX_HISTORICO:]

    salvar_historico(historico)