from utils import ANDROID, TELA
from utils import imagem_src
import asyncio
import flet as ft
from ui.paginacao import controles_paginacao
from ui.theme import *
from ui.tag_colors import get_tag_color
from controllers.itens_cadastrados_controller import ItensController

CARD_WIDTH = 190
CARD_HEIGHT = 300


class ItensView:
    def __init__(self, app):
        self.app = app
        self.controller = ItensController()  # criado UMA vez
        self.grid = ft.Row(wrap=True, spacing=20, run_spacing=20, controls=[])
        self.paginacao = ft.Row(alignment=ft.MainAxisAlignment.CENTER)
        self._busca_seq = 0
        self.texto_busca = ""
        self._restaurado = False

    def restaurar(self, pagina, texto):
        self.texto_busca = texto
        self.controller.set_query(texto)
        self.controller.pagina = pagina
        self._restaurado = True

    # ================= GRID =================
    def _rebuild_grid(self, reset=True):
        if reset:
            self.controller.reset_pagina()

        itens_filtrados = self.controller.get_itens_filtrados()
        itens_pagina, total = self.controller.get_pagina(itens_filtrados)

        self.grid.controls = [self.card_item(item) for item in itens_pagina]
        self.paginacao.controls = controles_paginacao(self.controller.pagina, total, self._ir_para)

    def _ir_para(self, pagina):
        self.controller.pagina = pagina
        self._rebuild_grid(reset=False)
        self.app.page.update()

    # ================= BUSCA =================
    async def _on_busca_change(self, e):
        # espera o usuário parar de digitar antes de filtrar
        self._busca_seq += 1
        seq = self._busca_seq
        await asyncio.sleep(0.3)
        if seq != self._busca_seq:
            return
        self.texto_busca = e.control.value
        self.controller.set_query(e.control.value)
        self._rebuild_grid()
        self.app.page.update()

    # ================= EXCLUSÃO =================
    def _confirmar_exclusao(self, item):
        def excluir(e):
            self.controller.excluir_item(item["id"])
            # remove da lista em memória sem reler o disco
            self.controller._itens = [
                i for i in self.controller._itens if i["id"] != item["id"]
            ]
            dialogo.open = False
            self._rebuild_grid(reset=False)
            self.app.page.update()

        def cancelar(e):
            dialogo.open = False
            self.app.page.update()

        dialogo = ft.AlertDialog(
            modal=True,
            title=ft.Text("Confirmar exclusão"),
            content=ft.Text(f'Deseja excluir "{item["nome"]}"?'),
            actions=[
                ft.TextButton("Cancelar", on_click=cancelar),
                ft.TextButton(
                    "Excluir",
                    style=ft.ButtonStyle(color=ft.Colors.RED_400),
                    on_click=excluir,
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )

        self.app.page.overlay.append(dialogo)
        dialogo.open = True
        self.app.page.update()

    # ================= CARD =================
    def card_item(self, item):
        valor_final = item["valor"] - item.get("desconto", 0)
        tag_color = get_tag_color(item.get("categoria"), PRIMARY)

        # no celular, um cartão por linha ocupando a tela
        largura = TELA["largura"] - 40 if ANDROID else CARD_WIDTH

        return ft.Container(
            width=largura,
            height=CARD_HEIGHT,
            padding=14,
            bgcolor=BG_CARD,
            border_radius=18,
            content=ft.Column(
                spacing=0,
                controls=[
                    # ===== IMAGEM =====
                    ft.Container(
                        height=150,
                        border_radius=14,
                        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                        content=ft.Image(
                            src=imagem_src(item.get("imagem", "")),  # ← sem os.path.abspath
                            fit="contain",
                            width=largura,
                            error_content=ft.Container(
                                bgcolor=BG_CARD,
                                content=ft.Icon(
                                    ft.Icons.IMAGE_NOT_SUPPORTED_OUTLINED,
                                    color=TEXT_MUTED,
                                ),
                            ),
                        ),
                    ),

                    ft.Container(height=12),

                    # ===== NOME =====
                    ft.Container(
                        height=40,
                        content=ft.Text(
                            item["nome"],
                            style=font_text(),
                            weight=ft.FontWeight.BOLD,
                            max_lines=2,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ),

                    # ===== TAG =====
                    ft.Container(
                        alignment=ft.Alignment(-1, 0),
                        content=ft.Container(
                            padding=ft.Padding.symmetric(vertical=4, horizontal=8),
                            bgcolor=tag_color,
                            border_radius=20,
                            content=ft.Text(
                                item.get("categoria", ""),
                                size=11,
                                color=TEXT_PRIMARY,
                                max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                        ),
                    ),

                    ft.Container(height=4),

                    # ===== ID =====
                    ft.Text(f"ID: {item['id']}", size=12, color=TEXT_MUTED),

                    # ===== ESPAÇO FLEXÍVEL =====
                    ft.Container(expand=True),

                    # ===== PREÇO + AÇÕES =====
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text(
                                f"R$ {valor_final:.2f}",
                                size=15,
                                weight=ft.FontWeight.BOLD,
                            ),
                            ft.Row(
                                spacing=0,
                                controls=[
                                    ft.IconButton(
                                        icon=ft.Icons.MODE_EDIT_OUTLINED,
                                        icon_color=ft.Colors.BLUE_400,
                                        icon_size=18,
                                        padding=4,
                                        on_click=lambda e, i=item: self.app.show_view("EditarItemView", item=i),
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.DELETE_OUTLINED,
                                        icon_color=ft.Colors.RED_400,
                                        icon_size=18,
                                        padding=4,
                                        on_click=lambda e, i=item: self._confirmar_exclusao(i),
                                    ),
                                ],
                            ),
                        ],
                    ),
                ],
            ),
        )

    # ================= VIEW =================
    def render(self):
        # recarrega dados do disco sem recriar o controller inteiro
        self.controller._itens = self.controller._load()
        self._rebuild_grid(reset=not self._restaurado)

        return ft.Container(
            expand=True,
            padding=20,
            bgcolor=BG_MAIN,
            content=ft.Column(
                scroll=ft.ScrollMode.AUTO,
                controls=[
                    # ===== HEADER =====
                    ft.Row(
                        controls=[
                            ft.IconButton(
                                icon=ft.Icons.ARROW_BACK_ROUNDED,
                                icon_color=TEXT_SECONDARY,
                                bgcolor=BG_CARD,
                                width=42,
                                height=36,
                                style=ft.ButtonStyle(
                                    shape=ft.RoundedRectangleBorder(radius=12)
                                ),
                                on_click=lambda e: self.app.show_view("HomeView"),
                            ),
                            ft.Text("Itens Cadastrados", style=font_header()),
                        ],
                    ),

                    ft.Container(height=16),

                    # ===== BUSCA =====
                    ft.TextField(
                        hint_text="Buscar itens...",
                        value=self.texto_busca,
                        prefix_icon=ft.Icons.SEARCH_OUTLINED,
                        bgcolor=BG_CARD,
                        border_radius=20,
                        border_color=BG_CARD,
                        on_change=self._on_busca_change,
                    ),

                    ft.Container(height=20),

                    # ===== GRID =====
                    self.grid,
                    self.paginacao,
                ],
            ),
        )