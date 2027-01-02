from utils import ANDROID
from utils import L
import flet as ft
from ui.theme import *
from controllers.historico_controller import HistoricoController


class HistoricoView:
    def __init__(self, app):
        self.app = app
        self.controller = HistoricoController()

    def _card_historico(self, pedido):
        expandido_ref = ft.Ref[ft.Column]()
        btn_expandir_ref = ft.Ref[ft.IconButton]()
        expandido = [False] 

        total_itens = sum(i["qtd"] for i in pedido["itens"])
        itens_resumo = ft.Column(
            spacing=6,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text(f"{i['qtd']}x {i['nome']}", size=13, color=TEXT_MUTED),
                        ft.Text(f"R$ {i['subtotal']:.2f}", size=13, color=TEXT_MUTED),
                    ],
                )
                for i in pedido["itens"]
            ],
        )

        # linha de desconto
        desconto_row = []
        if pedido.get("desconto_valor", 0) > 0:
            desconto_row = [
                ft.Divider(height=1, color=ft.Colors.with_opacity(0.08, ft.Colors.WHITE)),
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text("Subtotal:", size=13, color=TEXT_MUTED),
                        ft.Text(f"R$ {pedido['subtotal']:.2f}", size=13, color=TEXT_MUTED),
                    ],
                ),
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text(f"Desconto ({pedido['desconto_pct']:.0f}%):", size=13, color=TEXT_MUTED),
                        ft.Text(f"- R$ {pedido['desconto_valor']:.2f}", size=13, color=ft.Colors.GREEN_400),
                    ],
                ),
            ]

        detalhe = ft.Column(
            ref=expandido_ref,
            visible=False,
            spacing=8,
            controls=[
                ft.Divider(height=1, color=ft.Colors.with_opacity(0.08, ft.Colors.WHITE)),
                itens_resumo,
                *desconto_row,
                ft.Divider(height=1, color=ft.Colors.with_opacity(0.08, ft.Colors.WHITE)),
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text("Total", size=13, weight=ft.FontWeight.BOLD),
                        ft.Text(f"R$ {pedido['total']:.2f}", size=13, weight=ft.FontWeight.BOLD),
                    ],
                ),
            ],
        )

        def toggle(e):
            expandido[0] = not expandido[0]
            expandido_ref.current.visible = expandido[0]
            btn_expandir_ref.current.icon = (
                ft.Icons.KEYBOARD_ARROW_UP_ROUNDED
                if expandido[0]
                else ft.Icons.KEYBOARD_ARROW_DOWN_ROUNDED
            )
            e.control.page.update()

        cartao = ft.Container(
            on_click=toggle,
            padding=ft.Padding.symmetric(vertical=16, horizontal=14),
            bgcolor=BG_CARD,
            border_radius=16,
            content=ft.Column(
                spacing=0,
                controls=[
                    # ── LINHA PRINCIPAL ──
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Row(
                                spacing=10,
                                controls=[
                                    ft.Container(
                                        width=36, height=36,
                                        border_radius=18,
                                        bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.WHITE),
                                        content=ft.Icon(ft.Icons.PERSON_OUTLINE, size=18, color=TEXT_MUTED),
                                    ),
                                    ft.Column(
                                        spacing=1,
                                        controls=[
                                            ft.Text(pedido["cliente"], weight=ft.FontWeight.BOLD, size=14),
                                            ft.Text(
                                                f"{pedido['hora']}  •  {total_itens} {'item' if total_itens == 1 else 'itens'}",
                                                size=12,
                                                color=TEXT_MUTED,
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                            ft.Row(
                                spacing=8,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    ft.Container(
                                        padding=ft.Padding.symmetric(vertical=5, horizontal=12),
                                        border_radius=20,
                                        bgcolor="#2E7D32",
                                        content=ft.Text(
                                            "Entregue",
                                            size=12,
                                            color=ft.Colors.WHITE,
                                            weight=ft.FontWeight.BOLD,
                                        ),
                                    ),
                                    ft.Text(
                                        f"R$ {pedido['total']:.2f}",
                                        size=14,
                                        weight=ft.FontWeight.BOLD,
                                    ),
                                    ft.IconButton(
                                        ref=btn_expandir_ref,
                                        icon=ft.Icons.KEYBOARD_ARROW_DOWN_ROUNDED,
                                        icon_color=TEXT_MUTED,
                                        icon_size=20,
                                        on_click=toggle,
                                    ),
                                ],
                            ),
                        ],
                    ),
                    # ── DETALHE EXPANSÍVEL ──
                    detalhe,
                ],
            ),
        )

        if ANDROID:  # libera espaço para a seta e o valor
            topo = cartao.content.controls[0]
            cliente, direita = topo.controls
            cliente.expand = True
            cliente.controls[1].expand = True
            direita.controls[0].visible = False
            for linha in itens_resumo.controls:
                linha.controls[0].expand = True
        return cartao

    def _grupo_data(self, data, pedidos):
        return ft.Column(
            spacing=8,
            controls=[
                # cabeçalho da data
                ft.Row(
                    spacing=8,
                    controls=[
                        ft.Icon(ft.Icons.CALENDAR_TODAY_OUTLINED, size=14, color=TEXT_MUTED),
                        ft.Text(data, size=13, color=TEXT_MUTED, weight=ft.FontWeight.BOLD),
                    ],
                ),
                *[self._card_historico(p) for p in pedidos],
            ],
        )

    def _empty_state(self):
        return ft.Container(
            expand=True,
            alignment=ft.Alignment(0, 0),
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(ft.Icons.HISTORY_OUTLINED, size=64, color=TEXT_MUTED),
                    ft.Container(height=12),
                    ft.Text("Nenhum pedido no histórico", size=16, color=TEXT_MUTED),
                ],
            ),
        )

    def render(self):
        self.controller = HistoricoController()
        grupos = self.controller.get_historico_agrupado()

        if grupos:
            conteudo = ft.Column(
                scroll=ft.ScrollMode.AUTO,
                expand=True,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.CENTER,
                        controls=[
                            ft.Container(
                                width=L(700),
                                content=ft.Column(
                                    spacing=20,
                                    controls=[
                                        self._grupo_data(data, pedidos)
                                        for data, pedidos in grupos.items()
                                    ],
                                ),
                            )
                        ],
                    )
                ],
            )
        else:
            conteudo = self._empty_state()

        return ft.Container(
            expand=True,
            bgcolor=BG_MAIN,
            padding=16,
            content=ft.Column(
                expand=True,
                controls=[
                    # ── HEADER ──
                    ft.Row(
                        controls=[
                            ft.IconButton(
                                icon=ft.Icons.ARROW_BACK_ROUNDED,
                                icon_color=TEXT_SECONDARY,
                                bgcolor=BG_CARD,
                                width=44, height=36,
                                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12)),
                                on_click=lambda e: self.app.show_view("HomeView"),
                            ),
                            ft.Container(width=12),
                            ft.Text("Histórico", style=font_header(), color=TEXT_PRIMARY),
                        ],
                    ),

                    ft.Container(height=12),

                    ft.Container(expand=True, content=conteudo),
                ],
            ),
        )