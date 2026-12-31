from utils import ANDROID
from utils import L
import flet as ft
from ui.theme import *
from services.updater_service import get_current_version, check_update, apply_update, reiniciar
import threading


class AtualizacoesView:
    def __init__(self, app):
        self.app = app
        self._update_info = None

        self._status_icon  = ft.Ref[ft.Icon]()
        self._status_text  = ft.Ref[ft.Text]()
        self._btn_ref      = ft.Ref[ft.ElevatedButton]()
        self._btn_text_ref = ft.Ref[ft.Text]()
        self._btn_icon_ref = ft.Ref[ft.Icon]()
        self._progress_ref = ft.Ref[ft.ProgressBar]()
        self._detail_ref   = ft.Ref[ft.Text]()

    # ── helpers (thread-safe via run_task) ────────────────────────────────────

    def _ui(self, fn):
        """Despacha fn para o event loop do Flet — seguro chamar de qualquer thread."""
        async def _wrap():
            fn()
            self.app.page.update()
        self.app.page.run_task(_wrap)

    def _set_status(self, icon, color, text):
        def _apply():
            self._status_icon.current.icon  = icon
            self._status_icon.current.color = color
            self._status_text.current.value = text
        self._ui(_apply)

    def _set_btn(self, label, icon, disabled=False, on_click=None):
        def _apply():
            self._btn_text_ref.current.value = label
            self._btn_icon_ref.current.icon  = icon
            self._btn_ref.current.disabled   = disabled
            if on_click:
                self._btn_ref.current.on_click = on_click
        self._ui(_apply)

    def _set_progress(self, value: float | None, detail: str = ""):
        def _apply():
            bar = self._progress_ref.current
            lbl = self._detail_ref.current
            if value is None:
                bar.visible = False
                lbl.visible = False
            else:
                bar.visible = True
                bar.value   = value
                lbl.visible = True
                lbl.value   = detail
        self._ui(_apply)

    # ── ações ─────────────────────────────────────────────────────────────────

    def _check_updates(self, e):
        self._set_btn("Verificando...", ft.Icons.SYNC, disabled=True)
        self._set_status(ft.Icons.SYNC, PRIMARY, "Consultando repositório...")
        self._set_progress(None)

        def _check():
            try:
                result = check_update()
                if result is None:
                    self._set_status(
                        ft.Icons.CHECK_CIRCLE_OUTLINE,
                        ft.Colors.GREEN_400,
                        f"Você está na versão mais recente ({get_current_version()})",
                    )
                    self._set_btn("Verificar Novamente", ft.Icons.REFRESH,
                                  on_click=self._check_updates)
                else:
                    self._update_info = result
                    self._set_status(
                        ft.Icons.DOWNLOAD_OUTLINED,
                        ft.Colors.ORANGE_400,
                        f"Nova versão {result['version']} disponível",
                    )
                    self._set_btn(
                        "Atualizar Agora", ft.Icons.DOWNLOAD,
                        on_click=self._do_update,
                    )
            except Exception as ex:
                self._set_status(ft.Icons.ERROR_OUTLINE, ft.Colors.RED_400, str(ex))
                self._set_btn("Tentar Novamente", ft.Icons.REFRESH,
                              on_click=self._check_updates)

        threading.Thread(target=_check, daemon=True).start()

    def _do_update(self, *args):
        # no Android quem instala é o sistema: baixa o .apk pelo navegador
        if ANDROID:
            self.app.page.run_task(self._baixar_apk)
        else:
            self._atualizar_pc(*args)

    async def _baixar_apk(self):
        await ft.UrlLauncher().launch_url(self._update_info["download_url"])

    def _atualizar_pc(self, e):
        if not self._update_info:
            return

        self._set_btn("Atualizando...", ft.Icons.DOWNLOADING, disabled=True)
        self._set_progress(0, "Iniciando download...")

        def on_progress(atual, total, filename):
            pct = atual / total
            self._set_progress(pct, f"({atual}/{total})  {filename}")

        def on_done(total):
            self._set_progress(1.0, f"{total} arquivo(s) atualizado(s)")
            self._set_status(ft.Icons.CHECK_CIRCLE, ft.Colors.GREEN_400,
                             "Atualização instalada. Reiniciando...")
            threading.Timer(2, self._restart).start()

        def on_error(msg):
            self._set_progress(None)
            self._set_status(ft.Icons.ERROR_OUTLINE, ft.Colors.RED_400, f"Erro: {msg}")
            self._set_btn("Tentar Novamente", ft.Icons.REFRESH,
                          on_click=self._do_update)

        apply_update(self._update_info,
                     on_progress=on_progress,
                     on_done=on_done,
                     on_error=on_error)

    def _restart(self):
        import os
        reiniciar()
        self.app.page.run_task(self.app.page.window.close)
        threading.Timer(3, os._exit, (0,)).start()  # garante que o processo encerre

    # ── render ────────────────────────────────────────────────────────────────

    def render(self):
        return ft.Container(
            expand=True,
            bgcolor=BG_MAIN,
            alignment=ft.Alignment(0, -0.9),
            content=ft.Column(
                width=L(720),
                spacing=32,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    # HEADER
                    ft.Row(
                        controls=[
                            ft.IconButton(
                                icon=ft.Icons.ARROW_BACK_ROUNDED,
                                icon_color=TEXT_SECONDARY,
                                bgcolor=BG_CARD,
                                width=42, height=36,
                                style=ft.ButtonStyle(
                                    shape=ft.RoundedRectangleBorder(radius=12)
                                ),
                                on_click=lambda e: self.app.show_view("HomeView"),
                            ),
                            ft.Container(width=8),
                            ft.Text("Atualizações", size=22,
                                    weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
                        ],
                    ),

                    # CARD PRINCIPAL
                    ft.Container(
                        width=L(620),
                        padding=32,
                        border_radius=18,
                        bgcolor=BG_CARD,
                        content=ft.Column(
                            spacing=20,
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Container(
                                    width=64, height=64,
                                    border_radius=16,
                                    bgcolor=PRIMARY,
                                    alignment=ft.Alignment(0, 0),
                                    content=ft.Icon(ft.Icons.SYNC, size=30,
                                                    color=ft.Colors.WHITE),
                                ),
                                ft.Column(
                                    spacing=4,
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                    controls=[
                                        ft.Text(f"Versão {get_current_version()}",
                                                size=20, weight=ft.FontWeight.BOLD,
                                                color=TEXT_PRIMARY),
                                        ft.Text("LK - Sistema de Pedidos",
                                                size=14, color=TEXT_MUTED),
                                    ],
                                ),

                                # status
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.CENTER,
                                    spacing=8,
                                    controls=[
                                        ft.Icon(
                                            ft.Icons.INFO_OUTLINE,
                                            ref=self._status_icon,
                                            color=TEXT_MUTED,
                                            size=18,
                                        ),
                                        ft.Text(
                                            ref=self._status_text,
                                            value="Clique para verificar atualizações",
                                            size=13, color=TEXT_MUTED,
                                        ),
                                    ],
                                ),

                                # barra de progresso
                                ft.ProgressBar(
                                    ref=self._progress_ref,
                                    visible=False,
                                    width=L(400),
                                    color=PRIMARY,
                                    bgcolor=ft.Colors.with_opacity(0.1, PRIMARY),
                                ),
                                ft.Text(
                                    ref=self._detail_ref,
                                    value="",
                                    visible=False,
                                    size=11,
                                    color=TEXT_MUTED,
                                    text_align=ft.TextAlign.CENTER,
                                ),

                                # botão
                                ft.ElevatedButton(
                                    ref=self._btn_ref,
                                    height=48,
                                    width=L(380),
                                    style=ft.ButtonStyle(
                                        bgcolor={ft.ControlState.DEFAULT: PRIMARY},
                                        shape=ft.RoundedRectangleBorder(radius=14),
                                    ),
                                    on_click=self._check_updates,
                                    content=ft.Row(
                                        spacing=10,
                                        alignment=ft.MainAxisAlignment.CENTER,
                                        controls=[
                                            ft.Icon(
                                                ft.Icons.REFRESH,
                                                ref=self._btn_icon_ref,
                                                size=18, color=ft.Colors.WHITE,
                                            ),
                                            ft.Text(
                                                ref=self._btn_text_ref,
                                                value="Verificar Atualizações",
                                                size=15, weight=ft.FontWeight.BOLD,
                                                color=ft.Colors.WHITE,
                                            ),
                                        ],
                                    ),
                                ),
                            ],
                        ),
                    ),

                    # NOTAS DE VERSÃO
                    ft.Column(
                        width=L(620),
                        spacing=16,
                        controls=[
                            ft.Text("NOTAS DE VERSÃO", size=13,
                                    weight=ft.FontWeight.BOLD, color=TEXT_MUTED),
                            ft.Container(
                                padding=24,
                                border_radius=16,
                                bgcolor=BG_CARD,
                                content=ft.Column(
                                    spacing=18,
                                    controls=[
                                        ft.Row(
                                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                            controls=[
                                                ft.Text(f"Versão {get_current_version()}",
                                                        size=16, weight=ft.FontWeight.BOLD,
                                                        color=TEXT_PRIMARY),
                                                ft.Text("28/12/2026", size=13,
                                                        color=TEXT_MUTED),
                                            ],
                                        ),
                                        self._note_item(ft.Icons.ROCKET_LAUNCH,
                                                        "Lançamento inicial do sistema"),
                                        self._note_item(ft.Icons.SHIELD_OUTLINED,
                                                        "Gestão completa de pedidos"),
                                        self._note_item(ft.Icons.BOLT,
                                                        "Cadastro de itens com categorias"),
                                    ],
                                ),
                            ),
                        ],
                    ),
                ],
            ),
        )

    def _note_item(self, icon, text):
        return ft.Row(
            spacing=14,
            controls=[
                ft.Container(
                    width=36, height=36,
                    border_radius=10,
                    bgcolor=PRIMARY + "33",
                    alignment=ft.Alignment(0, 0),
                    content=ft.Icon(icon, size=18, color=PRIMARY),
                ),
                ft.Text(text, size=14, color=TEXT_PRIMARY, expand=True),
            ],
        )