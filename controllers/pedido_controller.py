from services.pedido_service import (
    carregar_pedidos, 
    atualizar_status, excluir_pedido
)

class PedidoController:
    STATUSES = ["Aguardando Pagamento", "Pago"]

    def get_pedidos(self):
        return carregar_pedidos()

    def avancar_status(self, pedido_id, status_atual):
        idx = self.STATUSES.index(status_atual) if status_atual in self.STATUSES else 0
        if idx < len(self.STATUSES) - 1:
            novo = self.STATUSES[idx + 1]
            atualizar_status(pedido_id, novo)
            return novo
        return status_atual

    def excluir(self, pedido_id):
        excluir_pedido(pedido_id)