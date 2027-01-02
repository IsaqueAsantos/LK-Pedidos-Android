from utils import L, ANDROID
import flet as ft
from ui.theme import *
from ui.tag_colors import get_tag_color
from ui.theme import PRIMARY, TEXT_PRIMARY


class ResumoPedidoDialog(ft.Stack):
    def __init__(self, controller, on_finalizar, on_close, pedido_existente=None):
        super().__init__(expand=True)
        self.controller = controller
        self.on_finalizar = on_finalizar
        self.on_close = on_close
        self.pedido_existente = pedido_existente
        label_btn = "Atualizar Pedido" if pedido_existente else "Criar Pedido"

        # ── apenas UMA definição de cada input ──
        self.cliente_input = ft.TextField(
            label="Nome do cliente",
            value=pedido_existente.get("cliente", "") if pedido_existente else "",
            text_size=14,
            content_padding=ft.Padding(12, 14, 12, 14),
            expand=True,
            on_change=self._on_cliente_change,
        )

        desconto_atual = controller.get_desconto()
        desconto_inicial = str(int(desconto_atual)) if desconto_atual > 0 else ""

        self.desconto_input = ft.TextField(
            label="Desconto (%)",
            value=desconto_inicial,
            keyboard_type=ft.KeyboardType.NUMBER,
            prefix_icon=ft.Icons.PERCENT,
            text_size=14,
            content_padding=ft.Padding(12, 14, 12, 14),
            expand=True,
            on_change=self._on_desconto_change,
        )

        # ================= TEXTOS =================
        self.subtotal_text = ft.Text(size=13, color=TEXT_MUTED)
        self.desconto_valor_text = ft.Text(size=13, color=TEXT_MUTED)
        self.total_text = ft.Text(size=18, weight=ft.FontWeight.BOLD, color=PRIMARY)

        # ================= LISTA =================
        self.itens_list = ft.ListView(spacing=8, expand=True)

        # ================= OVERLAY =================
        overlay = ft.Container(
            expand=True,
            bgcolor=ft.Colors.with_opacity(0.6, ft.Colors.BLACK),
            on_click=lambda e: self.fechar(),
        )

        # ================= MODAL =================
        modal = ft.Container(
            width=L(420),
            height=620,
            bgcolor=BG_CARD,
            border_radius=20,
            padding=20,
            content=ft.Column(
                spacing=14,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text("Resumo do Pedido", size=20, weight=ft.FontWeight.BOLD),
                            ft.IconButton(icon=ft.Icons.CLOSE, icon_color=TEXT_MUTED, on_click=lambda e: self.fechar()),
                        ],
                    ),
                    self.cliente_input,
                    ft.Container(height=220, content=self.itens_list),
                    ft.Divider(),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[ft.Text("Subtotal:", color=TEXT_MUTED), self.subtotal_text],
                    ),
                    self.desconto_input,
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[ft.Text("Desconto:", color=TEXT_MUTED), self.desconto_valor_text],
                    ),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[ft.Text("Total Final:", size=16, weight=ft.FontWeight.BOLD), self.total_text],
                    ),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.END,
                        controls=[
                            ft.Button(
                                content=ft.Text(label_btn, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                                height=48,
                                width=L(200),
                                style=ft.ButtonStyle(
                                    bgcolor={ft.ControlState.DEFAULT: ft.Colors.GREEN},
                                    shape=ft.RoundedRectangleBorder(radius=16),
                                    elevation=0,
                                ),
                                on_click=self._finalizar,
                            ),
                        ],
                    ),
                ],
            ),
        )

        if ANDROID:  # com o teclado aberto, o resumo rola em vez de espremer
            modal.height = None
            modal.margin = 12
            modal.content.scroll = ft.ScrollMode.AUTO
            modal.content.tight = True

        self.controls = [
            overlay,
            ft.Container(expand=True, alignment=ft.Alignment(0, 0), content=modal),
        ]
    # ======================================================
    def rebuild(self):
        self.itens_list.controls.clear()

        resumo = self.controller.get_resumo()
        subtotal = self.controller.calcular_subtotal()
        desconto_pct = self.controller.get_desconto()
        desconto_total = self.controller.calcular_subtotal_desconto() * (desconto_pct / 100)
        total = self.controller.calcular_total()

        for item in resumo:
            preco_unit = item["subtotal"] / item["qtd"] if item["qtd"] else 0

            # linha de desconto do item (só aparece se elegível e desconto > 0)
            desconto_row = []
            if item["elegivel_desconto"] and item["desconto_item"] > 0:
                desconto_row = [
                    ft.Text(
                        f"- R$ {item['desconto_item']:.2f}",
                        size=11,
                        color=ft.Colors.GREEN_400,
                        weight=ft.FontWeight.BOLD,
                    )
                ]

            cartao = (
                ft.Container(
                    padding=12,
                    border_radius=14,
                    bgcolor=ft.Colors.with_opacity(0.08, ft.Colors.WHITE),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Column(
                                spacing=2,
                                controls=[
                                    ft.Row(
                                        spacing=6,
                                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                        controls=[
                                            ft.Text(item["nome"], weight=ft.FontWeight.BOLD),
                                            ft.Container(
                                                padding=ft.Padding.symmetric(vertical=2, horizontal=8),
                                                bgcolor=get_tag_color(item.get("categoria"), PRIMARY),
                                                border_radius=20,
                                                content=ft.Text(
                                                    item.get("categoria", ""),
                                                    size=10,
                                                    color=TEXT_PRIMARY,
                                                ),
                                            ),
                                        ],
                                    ),
                                    ft.Text(
                                        f"{item['qtd']}x R$ {preco_unit:.2f}",
                                        size=12,
                                        color=TEXT_MUTED,
                                    ),
                                ],
                            ),
                            # coluna direita: subtotal + desconto do item
                            ft.Column(
                                horizontal_alignment=ft.CrossAxisAlignment.END,
                                spacing=2,
                                controls=[
                                    ft.Text(
                                        f"R$ {item['subtotal']:.2f}",
                                        weight=ft.FontWeight.BOLD,
                                    ),
                                    *desconto_row,
                                ],
                            ),
                        ],
                    ),
                )
            )
            if ANDROID:
                esquerda = cartao.content.controls[0]
                esquerda.expand = True
                linha_nome = esquerda.controls[0]
                _, marca = linha_nome.controls
                linha_nome.controls = [ft.Text(p, weight=ft.FontWeight.BOLD)
                                       for p in item["nome"].split()] + [marca]
                linha_nome.spacing = 4
                linha_nome.run_spacing = 2
                linha_nome.wrap = True
            self.itens_list.controls.append(cartao)

        self.subtotal_text.value = f"R$ {subtotal:.2f}"
        self.desconto_valor_text.value = f"- R$ {desconto_total:.2f}"
        self.total_text.value = f"R$ {total:.2f}"

    # ======================================================

    def _on_desconto_change(self, e):
        try:
            valor = float(self.desconto_input.value or 0)
        except ValueError:
            valor = 0

        # limita visualmente o input e funcionalmente a 5% de desconto aplicado
        if valor > 5:
            self.desconto_input.value = "5"
        else:
            self.desconto_input.error_text = None

        self.controller.set_desconto(min(valor, 5.0))
        self.rebuild()

        if self.page:
            self.page.update()

    def _on_cliente_change(self, e):
        texto = e.control.value
        if texto:
            # primeira letra de cada palavra maiúscula, resto minúsculo
            formatado = texto.title()
            if formatado != texto:
                e.control.value = formatado
                e.control.update()

    def _finalizar(self, e):
        from services.pedido_service import criar_pedido, atualizar_pedido

        cliente = self.cliente_input.value or "Cliente"
        itens = self.controller.get_resumo()
        subtotal = self.controller.calcular_subtotal()
        desconto_pct = self.controller.get_desconto()
        total = self.controller.calcular_total()
        desconto_valor_real = round(subtotal - total, 2)

        if self.pedido_existente:
            atualizar_pedido(
                self.pedido_existente["id"],
                cliente,        # ← passa cliente também
                itens,
                subtotal,
                desconto_pct,
                total,
                desconto_valor_real,
            )
        else:
            criar_pedido(cliente, itens, subtotal, desconto_pct, total, desconto_valor_real)

        self.fechar()
        self.on_finalizar()

    def fechar(self):
        if self.page and self in self.page.controls:
            self.page.controls.remove(self)
            self.page.update()

        self.on_close()
