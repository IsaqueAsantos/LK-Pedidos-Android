import json
from pathlib import Path
import os
from utils import resource_path, imagem_src, salvar_json

class ItensController:
    PAGE_SIZE = 12  # ← quantos itens por página

    def __init__(self, path=None):
        self.path = Path(path or resource_path("data/itens.json"))
        self._query = ""
        self.pagina = 0           # ← adicionado
        self._itens = self._load() # ← adicionado

    def _load(self):
        if not self.path.exists():
            return []
        with open(self.path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save(self, data):
        salvar_json(self.path, data)

    def excluir_item(self, item_id: int):
        data = self._load()
        
        # ← encontra e apaga a imagem antes de remover o item
        for item in data:
            if item["id"] == item_id:
                imagem_path = imagem_src(item.get("imagem", ""))
                # nunca apaga a imagem padrão
                if os.path.basename(imagem_path) != "default.png":
                    try:
                        os.remove(imagem_path)
                    except Exception as e:
                        print(f"[itens] erro ao apagar imagem: {e}")
                break

        data = [i for i in data if i["id"] != item_id]
        self._save(data)

    def editar_item(self, item_id: int, nome: str, valor: float, categoria: str, imagem: str = None):
        data = self._load()
        for item in data:
            if item["id"] == item_id:
                item["nome"] = nome
                item["valor"] = float(valor)
                item["categoria"] = categoria
                if imagem:
                    item["imagem"] = imagem
                break
        self._save(data)

    # ── Filtro ──────────────────────────────────────────
    def set_query(self, texto: str):
        self._query = texto.strip().lower()

    def reset_query(self):
        self._query = ""

    def get_itens_filtrados(self):
        itens = self._itens
        if self._query:
            itens = [
                i for i in itens
                if self._query in i["nome"].lower()
                or self._query in i.get("categoria", "").lower()
            ]
        return itens  # retorna todos filtrados — a view pagina

    def get_pagina(self, itens_filtrados):
        """Retorna (itens da página atual, total de páginas)."""
        total = max(1, -(-len(itens_filtrados) // self.PAGE_SIZE))
        self.pagina = max(0, min(self.pagina, total - 1))
        inicio = self.pagina * self.PAGE_SIZE
        return itens_filtrados[inicio:inicio + self.PAGE_SIZE], total

    def reset_pagina(self):
        self.pagina = 0
