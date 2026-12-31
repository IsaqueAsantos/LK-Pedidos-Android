import base64
import io
from utils import ANDROID
import flet as ft
import threading
from ui.theme import *
from services.impressora_service import montar_nota, imprimir_nota, PORTA_COM, LARGURA


class NfPreviewDialog(ft.Stack):

    def __init__(self, pedido: dict, on_close):
        super().__init__(
            expand=True,
            alignment=ft.Alignment(0, 0),  # ← centraliza todos os filhos do Stack
        )
        self.pedido   = pedido
        self.on_close = on_close

        self._status_ref = ft.Ref[ft.Text]()
        self._btn_ref    = ft.Ref[ft.ElevatedButton]()

        nota_texto = montar_nota(pedido)
        preview_width = LARGURA * 8  # ~288px

        overlay = ft.Container(
            expand=True,
            bgcolor=ft.Colors.with_opacity(0.6, ft.Colors.BLACK),
            on_click=lambda e: self._fechar(),
        )

        nota_texto = montar_nota(pedido)
        CHAR_W = 8.6
        preview_width = int(LARGURA * CHAR_W) 
        modal_width   = preview_width + 30  # padding preview + padding modal

        preview = ft.Container(
            width=preview_width + 10,
            padding=ft.padding.only(left=8, top=16, bottom=16),
            bgcolor=ft.Colors.WHITE,
            border_radius=4,
            content=ft.Text(
                nota_texto,
                font_family="Courier New",
                size=13,
                color=ft.Colors.BLACK,
                selectable=True,
            ),
        )

        modal = ft.Container(
            width=modal_width,
            padding=ft.padding.only(left=12, right=12, top=20, bottom=20),
            bgcolor=BG_CARD,
            border_radius=20,
            content=ft.Column(
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=14,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text("Imprimir NFe", size=18,
                                    weight=ft.FontWeight.BOLD),
                            ft.IconButton(
                                icon=ft.Icons.CLOSE,
                                icon_color=TEXT_MUTED,
                                on_click=lambda e: self._fechar(),
                            ),
                        ],
                    ),

                    ft.Container(
                        width=preview_width,
                        height=610,
                        border=ft.border.all(
                            1, ft.Colors.with_opacity(0.15, ft.Colors.BLACK)
                        ),
                        border_radius=4,
                        bgcolor=ft.Colors.WHITE,
                        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                        content=ft.Column(
                            scroll=ft.ScrollMode.AUTO,
                            controls=[preview],
                        ),
                    ),

                    ft.Text(
                        ref=self._status_ref,
                        value="",
                        size=12,
                        color=TEXT_MUTED,
                        text_align=ft.TextAlign.CENTER,
                    ),

                    ft.ElevatedButton(
                        ref=self._btn_ref,
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.CENTER,
                            spacing=8,
                            controls=[
                                ft.Icon(ft.Icons.PRINT_OUTLINED,
                                        color=ft.Colors.WHITE, size=18),
                                ft.Text("Imprimir Via Cliente",
                                        color=ft.Colors.WHITE,
                                        weight=ft.FontWeight.BOLD),
                            ],
                        ),
                        height=48,
                        width=preview_width,
                        style=ft.ButtonStyle(
                            bgcolor={
                                ft.ControlState.DEFAULT:  ft.Colors.GREEN_700,
                                ft.ControlState.HOVERED:  ft.Colors.GREEN_800,
                                ft.ControlState.DISABLED: ft.Colors.with_opacity(
                                    0.4, ft.Colors.GREEN_700),
                            },
                            shape=ft.RoundedRectangleBorder(radius=14),
                            elevation=0,
                        ),
                        on_click=self._imprimir,
                    ),
                ],
            ),
        )

        self.controls = [
            overlay,
            ft.Container(
                expand=True,
                alignment=ft.Alignment(0, 0),
                content=modal,
            ),
        ]

    def _fechar(self):
        if self.page and self in self.page.overlay:
            self.page.overlay.remove(self)
            self.page.update()
        self.on_close()

    async def _imprimir_celular(self):
        try:
            dados = io.BytesIO()
            imprimir_nota(self.pedido, destino=dados)
            url = "rawbt:base64," + base64.b64encode(dados.getvalue()).decode()
            await ft.UrlLauncher().launch_url(url)
            self._status_ref.current.value = "Enviado para o RawBT"
        except Exception as ex:
            self._status_ref.current.value = f"Instale o app RawBT. Erro: {ex}"
        self._btn_ref.current.disabled = False
        self.page.update()

    def _imprimir(self, e):
        self._btn_ref.current.disabled = True
        self._status_ref.current.value = "Conectando à impressora..."
        self._status_ref.current.color = TEXT_MUTED
        self.page.update()

        if ANDROID:
            self.page.run_task(self._imprimir_celular)
            return

        def _run():
            try:
                imprimir_nota(self.pedido, porta=PORTA_COM)
                self._status_ref.current.value = "✓ Impresso com sucesso!"
                self._status_ref.current.color = ft.Colors.GREEN_400
            except Exception as ex:
                self._status_ref.current.value = f"Erro: {ex}"
                self._status_ref.current.color = ft.Colors.RED_400
                self._btn_ref.current.disabled = False
            finally:
                self.page.update()

        threading.Thread(target=_run, daemon=True).start()