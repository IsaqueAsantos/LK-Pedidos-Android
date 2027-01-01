from utils import L, ANDROID
from utils import imagem_src
import asyncio
import flet as ft
from ui.paginacao import controles_paginacao
from ui.theme import *
from services.item_service import carregar_itens
from ui.tag_colors import get_tag_color
from controllers.novo_pedido_controller import NovoPedidoController
from views.resumo_pedido_dialog import ResumoPedidoDialog
from views.pedido_voz_dialog import PedidoVozDialog


class NovoPedidoView:
    def __init__(self, app, pedido_existente=None):
        self.app = app
        self.itens = carregar_itens()
        self.controller = NovoPedidoController(self.itens)
        self.pedido_existente = pedido_existente  # ← pedido sendo editado

        # pré-carrega carrinho e desconto se for edição
        if pedido_existente:
            for item_resumo in pedido_existente.get("itens", []):
                item_id = item_resumo.get("id")
                qtd = item_resumo.get("qtd", 0)
                if item_id:
                    self.controller.carrinho[item_id] = qtd
            self.controller.set_desconto(pedido_existente.get("desconto_pct", 0))

        self.lista_column = ft.Column(scroll=ft.ScrollMode.AUTO, controls=[])
        self.root_stack = ft.Stack(expand=True)
        self._busca_seq = 0

        total_inicial = self.controller.calcular_total()
        self.total_text = ft.Text(
            f"R$ {total_inicial:.2f}" if pedido_existente else "R$ 0.00",
            size=18, weight=ft.FontWeight.BOLD,
        )
        total_itens_inicial = sum(self.controller.carrinho.values())
        self.itens_count_text = ft.Text(
            f"{total_itens_inicial} {'item' if total_itens_inicial == 1 else 'itens'}",
            size=12, color=TEXT_MUTED,
        )

        label_btn = "Editar Pedido" if pedido_existente else "Resumo do Pedido"

        self.resumo_button = ft.Button(
            content=ft.Text(label_btn),
            height=44,
            disabled=total_inicial == 0,
            on_click=self.abrir_resumo,
            style=ft.ButtonStyle(
                bgcolor={
                    ft.ControlState.DEFAULT: PRIMARY,
                    ft.ControlState.HOVERED: PRIMARY_HOVER,
                },
                color={
                    ft.ControlState.DEFAULT: ft.Colors.WHITE,
                    ft.ControlState.DISABLED: ft.Colors.WHITE_30,
                },
                shape=ft.RoundedRectangleBorder(radius=20),
            ),
        )

    # ================= MODAL =================
    def abrir_resumo(self, e):
        if len(self.root_stack.controls) > 1:
            return

        # seta o desconto no controller ANTES de criar o dialog
        if self.pedido_existente:
            self.controller.set_desconto(self.pedido_existente.get("desconto_pct", 0))

        dialog = ResumoPedidoDialog(
            controller=self.controller,
            on_finalizar=self.finalizar_pedido,
            on_close=self.fechar_resumo,
            pedido_existente=self.pedido_existente,
        )
        dialog.rebuild()
        self.root_stack.controls.append(dialog)
        self.root_stack.update()

    def fechar_resumo(self):
        if len(self.root_stack.controls) > 1:
            self.root_stack.controls.pop()
            self.root_stack.update()

    def finalizar_pedido(self):
        self.controller.limpar()
        self.app.show_view("PedidosView")

    # ================= VOZ =================
    def abrir_voz(self, e):
        if len(self.root_stack.controls) > 1:
            return
        dialog = PedidoVozDialog(
            itens=self.itens,
            on_adicionar=self.adicionar_por_voz,
            on_close=self.fechar_resumo,  # remove o overlay do topo
        )
        dialog.gravar()
        self.root_stack.controls.append(dialog)
        self.root_stack.update()

    def adicionar_por_voz(self, pedido):
        for item_id, qtd in pedido:  # soma ao que já está no carrinho
            self.controller.carrinho[item_id] = self.controller.get_qtd(item_id) + qtd

        total = self.controller.calcular_total()
        total_itens = sum(self.controller.carrinho.values())
        self.total_text.value = f"R$ {total:.2f}"
        self.resumo_button.disabled = total == 0
        self.itens_count_text.value = f"🛒 {total_itens} {'item' if total_itens == 1 else 'itens'}"
        self._rebuild_lista(reset=False)
        self.lista_column.update()
        self.total_text.update()
        self.resumo_button.update()
        self.itens_count_text.update()

    # ================= FILTRO DO CARRINHO =================
    def alternar_carrinho(self, e):
        ativo = not self.controller.somente_carrinho
        self.controller.somente_carrinho = ativo
        e.control.bgcolor = PRIMARY if ativo else BG_CARD
        e.control.tooltip = "Mostrar todos os itens" if ativo else "Mostrar só o carrinho"
        self._rebuild_lista()
        e.control.update()
        self.lista_column.update()

    # ================= BUSCA =================
    def _rebuild_lista(self, reset=True):
        if reset:
            self.controller.reset_pagina()

        itens_filtrados = self.controller.get_itens_filtrados()
        itens_pagina, total = self.controller.get_pagina(itens_filtrados)

        cards = [self.item_selector_card(item) for item in itens_pagina]
        paginacao = ft.Row(
            alignment=ft.MainAxisAlignment.CENTER,
            controls=controles_paginacao(self.controller.pagina, total, self._ir_para),
        )

        if not cards and self.controller.somente_carrinho:
            cards = [ft.Text("Nenhum item do carrinho para mostrar.", color=TEXT_MUTED)]

        self.lista_column.controls = [
            ft.Row(wrap=True, spacing=12, run_spacing=12, controls=cards),
            paginacao,
            ft.Container(height=120),
        ]

    def _ir_para(self, pagina):
        self.controller.pagina = pagina
        self._rebuild_lista(reset=False)
        self.lista_column.update()

    async def _on_busca_change(self, e):
        # espera o usuário parar de digitar antes de filtrar
        self._busca_seq += 1
        seq = self._busca_seq
        await asyncio.sleep(0.3)
        if seq != self._busca_seq:
            return
        self.controller.set_query(e.control.value)
        self._rebuild_lista()
        self.lista_column.update()

    # ================= ITEM CARD =================
    def item_selector_card(self, item):
        item_id = item["id"]
        valor = item["valor"] - item.get("desconto", 0)
        tag_color = get_tag_color(item.get("categoria"), PRIMARY)

        qtd_atual = self.controller.get_qtd(item_id)

        # ← campo de texto no lugar do Text
        qtd_field = ft.TextField(
            value=str(qtd_atual),
            width=48,
            height=36,
            text_align=ft.TextAlign.CENTER,
            border_radius=8,
            bgcolor=BG_MAIN,
            border_color=BG_CARD,
            content_padding=ft.Padding.symmetric(vertical=0, horizontal=4),
            keyboard_type=ft.KeyboardType.NUMBER,
        )

        card = ft.Container(
            width=L(360),
            padding=14,
            border_radius=18,
            bgcolor=BG_CARD,
            border=ft.Border.all(1, PRIMARY if qtd_atual > 0 else BG_CARD),
        )

        def atualizar_ui():
            qtd = self.controller.get_qtd(item_id)
            qtd_field.value = str(qtd)
            card.border = ft.Border.all(1, PRIMARY if qtd > 0 else BG_CARD)
            total = self.controller.calcular_total()
            self.total_text.value = f"R$ {total:.2f}"
            self.resumo_button.disabled = total == 0
            total_itens = sum(self.controller.carrinho.values())
            self.itens_count_text.value = f"🛒 {total_itens} {'item' if total_itens == 1 else 'itens'}"
            # ← atualiza só os 4 controles que mudaram, não a view inteira (era o gargalo)
            card.update()
            self.total_text.update()
            self.resumo_button.update()
            self.itens_count_text.update()

        def add(_):
            self.controller.add_item(item_id)
            atualizar_ui()

        def remove(_):
            self.controller.remove_item(item_id)
            atualizar_ui()

        # ← digitou direto no campo
        def on_field_change(e):
            texto = e.control.value.strip()
            if texto == "" or not texto.isdigit():
                return
            nova_qtd = int(texto)
            if nova_qtd == 0:
                self.controller.carrinho.pop(item_id, None)
            else:
                self.controller.carrinho[item_id] = nova_qtd
            # atualiza tudo sem mexer no field (usuário ainda está digitando)
            card.border = ft.Border.all(1, PRIMARY if nova_qtd > 0 else BG_CARD)
            total = self.controller.calcular_total()
            self.total_text.value = f"R$ {total:.2f}"
            self.resumo_button.disabled = total == 0
            total_itens = sum(self.controller.carrinho.values())
            self.itens_count_text.value = f"🛒 {total_itens} {'item' if total_itens == 1 else 'itens'}"
            # ← mesma ideia: só os controles afetados, não a view inteira
            card.update()
            self.total_text.update()
            self.resumo_button.update()
            self.itens_count_text.update()

        qtd_field.on_change = on_field_change

        card.content = ft.Row(
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Container(
                    width=56,
                    height=56,
                    border_radius=14,
                    clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                    content=ft.Image(
                        src=imagem_src(item.get("imagem", "")),
                        fit="contain",
                        error_content=ft.Icon(ft.Icons.IMAGE_NOT_SUPPORTED_OUTLINED, color=TEXT_MUTED),
                    ),
                ),
                ft.Container(width=12),
                ft.Column(
                    expand=True,
                    spacing=4,
                    controls=[
                        ft.Text(item["nome"], weight=ft.FontWeight.BOLD, size=14),
                        ft.Container(height=5),
                        ft.Container(
                            padding=ft.Padding.symmetric(vertical=4, horizontal=10),
                            bgcolor=tag_color,
                            border_radius=20,
                            content=ft.Text(item.get("categoria", ""), size=11, color=TEXT_PRIMARY),
                        ),
                    ],
                ),
                ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=4,
                    controls=[
                        ft.Text(f"R$ {valor:.2f}", size=13, weight=ft.FontWeight.BOLD, color=TEXT_MUTED),
                        ft.Row(
                            spacing=6,
                            controls=[
                                ft.IconButton(icon=ft.Icons.REMOVE, icon_color=ft.Colors.RED_400, on_click=remove),
                                qtd_field,  # ← campo editável
                                ft.IconButton(icon=ft.Icons.ADD, icon_color=ft.Colors.BLUE_400, on_click=add),
                            ],
                        ),
                    ],
                ),
            ],
        )
        if ANDROID:  # nome em cima; preço e quantidade embaixo
            imagem, espaco, nome, compra = card.content.controls
            card.content = ft.Column(spacing=10, controls=[
                ft.Row(controls=[imagem, espaco, nome]),
                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=compra.controls),
            ])
        return card
    # ================= VIEW =================
    def render(self):
        self._rebuild_lista()  # popula a lista antes de renderizar

        main_view = ft.Container(
            expand=True,
            bgcolor=BG_MAIN,
            content=ft.Column(
                expand=True,
                controls=[
                    # HEADER
                    ft.Container(
                        padding=20,
                        content=ft.Row(
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.IconButton(
                                    icon=ft.Icons.ARROW_BACK_ROUNDED,
                                    icon_color=TEXT_SECONDARY,
                                    bgcolor=BG_CARD,
                                    width=42,
                                    height=36,
                                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12)),
                                    on_click=lambda e: self.app.show_view("PedidosView"),
                                ),
                                ft.Container(width=12),
                                ft.Text("Novo Pedido", style=font_header()),
                            ],
                        ),
                    ),

                    # BUSCA
                    ft.Container(
                        padding=20,
                        content=ft.Column(
                            controls=[
                                ft.Text("Filtro de Busca", style=font_label()),
                                ft.Row(
                                    controls=[
                                        ft.TextField(
                                            hint_text="Digite o nome do produto",
                                            expand=True,
                                            bgcolor=BG_CARD,
                                            border_radius=20,
                                            border_color=BG_CARD,
                                            prefix_icon=ft.Icons.SEARCH_OUTLINED,
                                            on_change=self._on_busca_change,
                                        ),
                                        ft.IconButton(
                                            icon=ft.Icons.MIC,
                                            icon_color=ft.Colors.WHITE,
                                            bgcolor=PRIMARY,
                                            tooltip="Fazer pedido por voz",
                                            on_click=self.abrir_voz,
                                        ),
                                        ft.IconButton(
                                            icon=ft.Icons.SHOPPING_CART,
                                            icon_color=ft.Colors.WHITE,
                                            bgcolor=BG_CARD,
                                            tooltip="Mostrar só o carrinho",
                                            on_click=self.alternar_carrinho,
                                        ),
                                    ],
                                ),
                            ],
                        ),
                    ),

                    # TÍTULO
                    ft.Container(
                        padding=ft.Padding.only(left=20, top=16, right=20, bottom=8),
                        content=ft.Text(
                            "SELECIONE OS ITENS",
                            size=12,
                            weight=ft.FontWeight.BOLD,
                            color=TEXT_MUTED,
                        ),
                    ),

                    # LISTA
                    ft.Container(
                        expand=True,
                        padding=20,
                        content=self.lista_column,
                    ),

                    # FOOTER
                    ft.Container(
                        margin=ft.Margin.all(16),
                        padding=20,
                        bgcolor=BG_CARD,
                        border_radius=28,
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Column(
                                    spacing=2,
                                    controls=[
                                        self.itens_count_text,  # ← linha de contagem
                                        self.total_text,
                                    ],
                                ),
                                self.resumo_button,
                            ],
                        ),
                    ),
                ],
            ),
        )

        self.root_stack.controls = [main_view]
        return self.root_stack