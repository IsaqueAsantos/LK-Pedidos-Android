class NovoPedidoController:
    PAGE_SIZE = 12

    def __init__(self, itens):
        self.itens = itens
        self.carrinho = {}
        self.desconto = 0.0
        self._query = ""
        self.somente_carrinho = False
        self.pagina = 0 
        self.DESCONTO_MAX = 5.0
        self.CATEGORIAS_DESCONTO = {"marlboro", "souza cruz", "jti"}  # ← set com as 3 categorias que dão desconto

    def get_pagina(self, itens_filtrados):
        """Retorna (itens da página atual, total de páginas)."""
        total = max(1, -(-len(itens_filtrados) // self.PAGE_SIZE))
        self.pagina = max(0, min(self.pagina, total - 1))
        inicio = self.pagina * self.PAGE_SIZE
        return itens_filtrados[inicio:inicio + self.PAGE_SIZE], total

    def reset_pagina(self):
        self.pagina = 0

    # ========= BUSCA =========
    def set_query(self, texto: str):
        self._query = texto.strip().lower()

    def reset_query(self):
        self._query = ""

    def get_itens_filtrados(self):
        itens = self.itens
        if self.somente_carrinho:
            itens = [i for i in itens if i["id"] in self.carrinho]
        if not self._query:
            return itens
        return [
            i for i in itens
            if self._query in i["nome"].lower()
            or self._query in i.get("categoria", "").lower()
        ]

    # ========= CARRINHO =========
    def add_item(self, item_id):
        self.carrinho[item_id] = self.carrinho.get(item_id, 0) + 1

    def remove_item(self, item_id):
        qtd = self.carrinho.get(item_id, 0)
        if qtd > 1:
            self.carrinho[item_id] -= 1
        elif qtd == 1:
            del self.carrinho[item_id]

    def get_qtd(self, item_id):
        return self.carrinho.get(item_id, 0)

    # ========= DESCONTO =========
    def set_desconto(self, valor: float):
        self.desconto = max(0.0, min(valor, self.DESCONTO_MAX))  # ← máximo 5%

    def get_desconto(self):
        return self.desconto

    # ========= CÁLCULOS =========
    def calcular_subtotal(self):
        return sum(
            (item["valor"] - item.get("desconto", 0)) * self.carrinho.get(item["id"], 0)
            for item in self.itens
        )

    def calcular_total(self):
        subtotal = self.calcular_subtotal()
        desconto_valor = self.calcular_subtotal_desconto() * (self.desconto / 100)
        return round(subtotal - desconto_valor, 2)
    
    def calcular_subtotal_desconto(self):
        return sum(
            (item["valor"] - item.get("desconto", 0)) * self.carrinho.get(item["id"], 0)
            for item in self.itens
            if item.get("categoria", "").lower() in self.CATEGORIAS_DESCONTO  # ← in ao invés de ==
        )

    # ========= RESUMO =========

    def get_resumo(self):
        resumo = []
        for item in self.itens:
            qtd = self.carrinho.get(item["id"], 0)
            if qtd:
                preco_unit = item["valor"] - item.get("desconto", 0)
                subtotal_item = preco_unit * qtd
                elegivel = item.get("categoria", "").lower() in self.CATEGORIAS_DESCONTO  # ← in
                desconto_item = round(subtotal_item * (self.desconto / 100), 2) if elegivel else 0.0
                resumo.append({
                    "id": item["id"],
                    "nome": item["nome"],
                    "qtd": qtd,
                    "subtotal": round(subtotal_item, 2),
                    "desconto_item": desconto_item,
                    "elegivel_desconto": elegivel,
                    "categoria": item.get("categoria", ""),
                })
        return resumo
    
    # ========= RESET =========
    def limpar(self):
        self.carrinho.clear()
        self.desconto = 0.0