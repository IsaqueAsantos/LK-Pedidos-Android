import json
import os
from utils import resource_path, salvar_imagem_item, salvar_json

class CadastrarItemController:
    def __init__(self, path=None):
        self.path = path or resource_path("data/itens.json")
        self.data = self._load()

    def _load(self):
        if not os.path.exists(self.path):
            return []
        with open(self.path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save(self):
        salvar_json(self.path, self.data)

    def gerar_id(self):
        if not self.data:
            return 1
        return max(item["id"] for item in self.data) + 1

    def validar(self, nome, valor, categoria):
        if not nome or not valor or not categoria:
            return False, "Preencha todos os campos"
        try:
            if not 0 <= float(valor) < float("inf"):
                return False, "Valor inválido"
        except ValueError:
            return False, "Valor inválido"
        return True, ""

    def copiar_imagem(self, src_path: str) -> str:
        return salvar_imagem_item(src_path, self.gerar_id())

    def salvar_item(self, nome, valor, categoria, imagem):
        novo_item = {
            "id": self.gerar_id(),
            "nome": nome,
            "valor": float(valor),
            "categoria": categoria,
            "imagem": imagem
        }
        self.data.append(novo_item)
        self._save()
        return novo_item