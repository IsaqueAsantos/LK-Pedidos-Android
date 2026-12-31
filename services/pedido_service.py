import json
from pathlib import Path
from datetime import datetime
from utils import resource_path, salvar_json

PEDIDOS_PATH = Path(resource_path("data/pedidos.json"))

def carregar_pedidos():
    if not PEDIDOS_PATH.exists():
        return []
    try:
        with open(PEDIDOS_PATH, "r", encoding="utf-8") as f:
            conteudo = f.read().strip()
            if not conteudo:
                return []
            return json.loads(conteudo)
    except (json.JSONDecodeError, ValueError):
        return []

def salvar_pedidos(pedidos):
    salvar_json(PEDIDOS_PATH, pedidos)

def criar_pedido(cliente, itens, subtotal, desconto_pct, total, desconto_valor=0.0):
    pedidos = carregar_pedidos()
    novo = {
        "id": int(datetime.now().timestamp() * 1000),
        "cliente": cliente or "Cliente",
        "data": datetime.now().strftime("%d/%m/%Y"),
        "hora": datetime.now().strftime("%H:%M"),
        "itens": itens,
        "subtotal": subtotal,
        "desconto_pct": desconto_pct,
        "desconto_valor": desconto_valor,
        "total": total,
        "status": "Aguardando Pagamento",
    }
    pedidos.append(novo)
    salvar_pedidos(pedidos)
    return novo

def atualizar_pedido(pedido_id, cliente, itens, subtotal, desconto_pct, total, desconto_valor=0.0):
    pedidos = carregar_pedidos()
    for p in pedidos:
        if p["id"] == pedido_id:
            p["cliente"] = cliente 
            p["itens"] = itens
            p["subtotal"] = subtotal
            p["desconto_pct"] = desconto_pct
            p["desconto_valor"] = desconto_valor
            p["total"] = total
            break
    salvar_pedidos(pedidos)

def atualizar_status(pedido_id, novo_status):
    pedidos = carregar_pedidos()
    for p in pedidos:
        if p["id"] == pedido_id:
            p["status"] = novo_status
            break
    salvar_pedidos(pedidos)

def excluir_pedido(pedido_id):
    pedidos = carregar_pedidos()
    pedidos = [p for p in pedidos if p["id"] != pedido_id]
    salvar_pedidos(pedidos)