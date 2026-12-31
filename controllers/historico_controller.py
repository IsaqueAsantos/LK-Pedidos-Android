from services.historico_service import carregar_historico
from collections import defaultdict

class HistoricoController:
    def get_historico_agrupado(self):
        """Retorna pedidos agrupados por data, mais recentes primeiro."""
        historico = carregar_historico()
        grupos = defaultdict(list)
        for pedido in reversed(historico):
            data = pedido.get("data", "Sem data")
            grupos[data].append(pedido)
        return dict(grupos)