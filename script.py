import os

import flet as ft

from views.home_view import HomeView
from views.pedido_view import PedidosView
from views.novo_pedido_view import NovoPedidoView
from views.itens_cadastrados_view import ItensView
from views.atualizacao_view import AtualizacoesView
from views.cadastrar_item_view import CadastrarView
from views.editar_item_view import EditarItemView
from views.historico_view import HistoricoView
from services.updater_service import get_current_version, limpar_antigos
from utils import resource_path, preparar_dados, TELA
from ui.theme import BG_MAIN
from ui.responsivo import adaptar
from utils import ANDROID


class App:
    def __init__(self, page: ft.Page):
        self.page = page
        self._current_view = None  # guarda a view ativa para lifecycle

        page.title = f"LK - v{get_current_version()}"
        page.window.width = 1200
        page.window.height = 750
        page.window.resizable = True
        page.bgcolor = BG_MAIN
        page.window.icon = resource_path(os.path.join("assets", "lk_optimized.ico"))
        self._estado_itens = None  # (página, busca) para voltar da edição

        self.container = ft.Container(expand=True)
        TELA["largura"] = page.width or 1200
        page.add(ft.SafeArea(content=self.container, expand=True))

        self.show_view("HomeView")

    def show_view(self, name: str, **kwargs):
        # ── 1. desmonta a view anterior (cancela tarefas como o relógio) ──────
        if self._current_view is not None:
            if hasattr(self._current_view, "will_unmount"):
                self._current_view.will_unmount()

        if name == "EditarItemView" and isinstance(self._current_view, ItensView):
            atual = self._current_view
            self._estado_itens = (atual.controller.pagina, atual.texto_busca)

        # ── 2. instancia a nova view ──────────────────────────────────────────
        if name == "EditarItemView":
            view = EditarItemView(self, kwargs["item"])
        elif name == "NovoPedidoView":
            view = NovoPedidoView(self, pedido_existente=kwargs.get("pedido"))
        else:
            views_map = {
                "HomeView":       HomeView,
                "PedidosView":    PedidosView,
                "ItensView":      ItensView,
                "AtualizacoesView": AtualizacoesView,
                "CadastrarView":  CadastrarView,
                "HistoricoView":  HistoricoView,
            }
            view = views_map[name](self)

        if name == "ItensView" and isinstance(self._current_view, EditarItemView) and self._estado_itens:
            view.restaurar(*self._estado_itens)

        # ── 3. renderiza e atualiza a página ──────────────────────────────────
        tela = view.render()
        if ANDROID:
            adaptar(tela, self.page.width or 360)
        self.container.content = tela
        self.page.update()

        # ── 4. monta a nova view (inicia o relógio) ─────────────────────
        if hasattr(view, "did_mount"):
            view.did_mount()

        self._current_view = view


def main(page: ft.Page):
    App(page)


if __name__ == "__main__":
    limpar_antigos()
    preparar_dados()
    ft.run(
        main,
        assets_dir=resource_path("assets")
    )