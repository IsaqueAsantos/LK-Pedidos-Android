from utils import ANDROID
from utils import L
import flet as ft
import threading
from ui.theme import *
from controllers.pedido_controller import PedidoController

STATUS_COLORS = {
    "Aguardando Pagamento": "#A21F1F",
    "Pago":                 "#2E7D32",
}

class PedidosView:
    def __init__(self, app):
        self.app = app
        self.controller = PedidoController()
        self.lista = ft.Column(spacing=12, controls=[])

    def _status_color(self, status):
        return STATUS_COLORS.get(status, PRIMARY)

    def _rebuild_lista(self):
        pedidos = self.controller.get_pedidos()
        self.lista.controls = [
            self._card_pedido(p) for p in reversed(pedidos)
        ]

    def _empty_state(self):
        return ft.Container(
            expand=True,
            alignment=ft.Alignment(0, 0),
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text("Nenhum pedido ativo", style=font_text(), color=TEXT_MUTED),
                    ft.Container(height=24),
                    ft.Button(
                        content=ft.Text("+  Novo Pedido", color=TEXT_SECONDARY, weight=ft.FontWeight.BOLD),
                        width=L(290),
                        height=56,
                        on_click=lambda e: self.app.show_view("NovoPedidoView"),
                        style=ft.ButtonStyle(
                            bgcolor={
                                ft.ControlState.DEFAULT: BG_CARD,
                                ft.ControlState.HOVERED: BG_CARD_HOVER,
                            },
                            shape=ft.RoundedRectangleBorder(radius=22),
                        ),
                    ),
                ],
            ),
        )

    # ── método da CLASSE ──────────────────────────────────────────────────────
    def _confirmar_exclusao(self, pid: int):
        def excluir_confirmado(e):
            dialogo.open = False
            self.app.page.update()
            self.controller.excluir(pid)
            self.app.show_view("PedidosView")

        def cancelar(e):
            dialogo.open = False
            self.app.page.update()

        dialogo = ft.AlertDialog(
            modal=True,
            title=ft.Text("Cancelar Pedido"),
            content=ft.Text(
                "Tem certeza que deseja cancelar este pedido? Esta ação não pode ser desfeita."
            ),
            actions=[
                ft.TextButton("Voltar", on_click=cancelar),
                ft.TextButton(
                    "Cancelar Pedido",
                    style=ft.ButtonStyle(color=ft.Colors.RED_400),
                    on_click=excluir_confirmado,
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )

        self.app.page.overlay.append(dialogo)
        dialogo.open = True
        self.app.page.update()

    def _abrir_nf(self, pedido: dict):
        from views.nf_preview_view import NfPreviewDialog

        for ctrl in self.app.page.overlay:
            if isinstance(ctrl, NfPreviewDialog):
                return

        dialog = NfPreviewDialog(pedido=pedido, on_close=lambda: None)
        self.app.page.overlay.append(dialog)
        self.app.page.update()

    def _gerar_pdf(self, pedido: dict):
        if ANDROID:
            self.app.page.run_task(self._salvar_pdf_celular, pedido)
        else:
            self._gerar_pdf_pc(pedido)

    async def _salvar_pdf_celular(self, pedido: dict):
        from pathlib import Path
        from services.pdf_pedido_service import gerar_pdf_pedido

        path = Path(gerar_pdf_pedido(pedido))
        await ft.FilePicker().save_file(file_name=path.name, src_bytes=path.read_bytes())

    def _gerar_pdf_pc(self, pedido: dict):
        def _run():
            from services.pdf_pedido_service import gerar_pdf_pedido
            import subprocess
            from pathlib import Path

            path = gerar_pdf_pedido(pedido)
            pasta = str(Path(path).parent)

            # abre o Explorer na pasta do PDF
            subprocess.Popen(["explorer", pasta])

        threading.Thread(target=_run, daemon=True).start()

    def _card_pedido(self, pedido):
        cartao = self._montar_card(pedido)
        if ANDROID:
            partes = cartao.content.controls
            for n, linha in enumerate(partes):
                if (isinstance(linha, ft.Row) and linha.wrap
                        and isinstance(linha.controls[0], ft.Column)):
                    total, acoes = linha.controls
                    acoes.controls[-1].expand = True
                    partes[n] = ft.Column(
                        spacing=10, controls=[total, acoes],
                        horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        return cartao

    def _montar_card(self, pedido):
        status_ref = ft.Ref[ft.Container]()
        status_text_ref = ft.Ref[ft.Text]()
        btn_avancar_ref = ft.Ref[ft.Button]()
        btn_text_ref = ft.Ref[ft.Text]()

        proximos = PedidoController.STATUSES
        status_atual = pedido["status"]
        idx = proximos.index(status_atual) if status_atual in proximos else 0
        proximo_label = proximos[idx + 1] if idx < len(proximos) - 1 else None

        is_ultimo = status_atual == proximos[-1]
        label_botao = "Finalizar Pedido" if is_ultimo else proximo_label
        btn_bgcolor = ft.Colors.GREEN_700 if is_ultimo else ft.Colors.BLUE_700

        itens_resumo = "  |  ".join(f"{i['qtd']}x {i['nome']}" for i in pedido["itens"])

        def avancar(e, pid=pedido["id"]):
            status_atual_agora = status_text_ref.current.value
            novo = self.controller.avancar_status(pid, status_atual_agora)
            if novo == proximos[-1]:
                status_text_ref.current.value = novo
                status_ref.current.bgcolor = self._status_color(novo)
                btn_text_ref.current.value = "Finalizar Pedido"
                btn_avancar_ref.current.bgcolor = ft.Colors.GREEN_700
                self.lista.update()
                return
            status_text_ref.current.value = novo
            status_ref.current.bgcolor = self._status_color(novo)
            self.lista.update()

        def excluir(e, pid=pedido["id"]):
            self._confirmar_exclusao(pid)  # ← chama método da classe

        def finalizar_ou_avancar(e, pid=pedido["id"]):
            if status_text_ref.current.value == proximos[-1]:
                from services.historico_service import arquivar_pedido
                arquivar_pedido(pedido)
                self.controller.excluir(pid)
                self.app.show_view("PedidosView")
            else:
                avancar(e, pid)

        return ft.Container(
            padding=ft.Padding.symmetric(vertical=20, horizontal=16),
            bgcolor=BG_CARD,
            border_radius=18,
            content=ft.Column(
                spacing=10,
                controls=[
                    # ── CLIENTE + STATUS ──
                    ft.Row(wrap=True, run_spacing=10,
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Row(
                                spacing=10,
                                controls=[
                                    ft.Container(
                                        width=38, height=38,
                                        border_radius=19,
                                        bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.WHITE),
                                        content=ft.Icon(ft.Icons.PERSON_OUTLINE, size=20, color=TEXT_MUTED),
                                    ),
                                    ft.Column(
                                        spacing=1,
                                        controls=[
                                            ft.Text(pedido["cliente"], weight=ft.FontWeight.BOLD, size=14),
                                            ft.Text(
                                                f"{pedido['data']} - {pedido['hora']}",
                                                size=12,
                                                color=TEXT_MUTED
                                            ),        
                                        ],
                                    ),
                                ],
                            ),
                            ft.Container(
                                ref=status_ref,
                                padding=ft.Padding.symmetric(vertical=6, horizontal=14),
                                border_radius=20,
                                bgcolor=self._status_color(status_atual),
                                content=ft.Row(alignment=ft.MainAxisAlignment.CENTER, 
                                    spacing=4,
                                    controls=[
                                        ft.Icon(ft.Icons.CIRCLE, size=8, color=ft.Colors.WHITE),
                                        ft.Text(
                                            ref=status_text_ref,
                                            value=status_atual,
                                            size=12,
                                            color=ft.Colors.WHITE,
                                            weight=ft.FontWeight.BOLD,
                                        ),
                                    ],
                                ),
                            ),
                        ],
                    ),

                    ft.Divider(height=1, color=ft.Colors.with_opacity(0.08, ft.Colors.WHITE)),

                    # ── ITENS + SUBTOTAL ──
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text(itens_resumo, size=13, color=TEXT_MUTED, expand=True),
                            ft.Text(f"R$ {pedido['subtotal']:.2f}", size=13, color=TEXT_MUTED),
                        ],
                    ),

                    # ── DESCONTO (só se houver) ──
                    *(
                        [ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text("Desconto:", size=13, color=TEXT_MUTED),
                                ft.Text(f"{pedido['desconto_pct']:.0f}%", size=13, color=TEXT_MUTED),
                            ],
                        )]
                        if pedido.get("desconto_valor", 0) > 0 else []
                    ),

                    ft.Divider(height=1, color=ft.Colors.with_opacity(0.08, ft.Colors.WHITE)),

                    # ── TOTAL + AÇÕES ──
                    ft.Row(
                        wrap=True, run_spacing=10,
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Column(
                                spacing=2,
                                controls=[
                                    ft.Text("Total", size=12, color=TEXT_MUTED),
                                    ft.Text(f"R$ {pedido['total']:.2f}", size=18, weight=ft.FontWeight.BOLD),
                                ],
                            ),
                            ft.Row(
                                spacing=8,
                                controls=[
                                    ft.IconButton(
                                        icon=ft.Icons.CANCEL_OUTLINED,
                                        icon_color=ft.Colors.RED_400,
                                        bgcolor=ft.Colors.with_opacity(0.06, ft.Colors.WHITE),
                                        on_click=excluir,
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.MODE_EDIT_OUTLINED,
                                        icon_color=ft.Colors.BLUE_400,
                                        bgcolor=ft.Colors.with_opacity(0.06, ft.Colors.WHITE),
                                        on_click=lambda e, p=pedido: self.app.show_view("NovoPedidoView", pedido=p),
                                    ),
                                    *(
                                        [ft.Button(
                                            ref=btn_avancar_ref,
                                            bgcolor=btn_bgcolor,
                                            content=ft.Text(
                                                ref=btn_text_ref,
                                                value=label_botao,
                                                weight=ft.FontWeight.BOLD,
                                                color=ft.Colors.WHITE,
                                            ),
                                            height=40,
                                            style=ft.ButtonStyle(
                                                bgcolor={ft.ControlState.DEFAULT: btn_bgcolor},
                                                shape=ft.RoundedRectangleBorder(radius=14),
                                                elevation=0,
                                            ),
                                            on_click=finalizar_ou_avancar,
                                        )]
                                        if label_botao else []
                                    ),
                                ],
                            ),
                        ],
                    ),

                    ft.Divider(height=1, color=ft.Colors.with_opacity(0.08, ft.Colors.WHITE)),

                    # ── BOTÕES NFe / PDF ──
                    ft.Row(
                        spacing=10,
                        controls=[
                            ft.Button(
                                expand=True,
                                on_click=lambda e, p=pedido: self._abrir_nf(p),
                                content=ft.Row(
                                    alignment=ft.MainAxisAlignment.CENTER,
                                    spacing=8,
                                    controls=[
                                        ft.Icon(ft.Icons.PRINT_OUTLINED, size=16, color=TEXT_SECONDARY),
                                        ft.Text("Imprimir NFe", color=TEXT_SECONDARY,
                                                weight=ft.FontWeight.BOLD),
                                    ],
                                ),
                                height=40,
                                style=ft.ButtonStyle(
                                    bgcolor={
                                        ft.ControlState.DEFAULT: BG_MAIN,
                                        ft.ControlState.HOVERED: BG_CARD_HOVER,
                                    },
                                    shape=ft.RoundedRectangleBorder(radius=12),
                                    elevation=0,
                                ),
                            ),
                            ft.Button(
                                expand=True,
                                content=ft.Row(
                                    alignment=ft.MainAxisAlignment.CENTER,
                                    spacing=8,
                                    controls=[
                                        ft.Icon(ft.Icons.PICTURE_AS_PDF_OUTLINED, size=16, color=TEXT_SECONDARY),
                                        ft.Text("Extrair PDF", color=TEXT_SECONDARY, weight=ft.FontWeight.BOLD),
                                    ],
                                ),
                                height=40,
                                on_click=lambda e, p=pedido: self._gerar_pdf(p),
                                style=ft.ButtonStyle(
                                    bgcolor={
                                        ft.ControlState.DEFAULT: BG_MAIN,
                                        ft.ControlState.HOVERED: BG_CARD_HOVER,
                                    },
                                    shape=ft.RoundedRectangleBorder(radius=12),
                                    elevation=0,
                                ),
                            ),
                        ],
                    ),
                ],
            ),
        )

    def render(self):
        self.controller = PedidoController()
        pedidos = self.controller.get_pedidos()
        self._rebuild_lista()

        tem_pedidos = bool(pedidos)

        conteudo_lista = (
            ft.Column(
                scroll=ft.ScrollMode.AUTO,
                expand=True,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.CENTER,
                        controls=[
                            ft.Container(
                                width=L(700),
                                content=self.lista,
                            )
                        ],
                    )
                ],
            )
            if tem_pedidos
            else self._empty_state()
        )

        return ft.Container(
            expand=True,
            bgcolor=BG_MAIN,
            padding=16,
            content=ft.Column(
                expand=True,
                controls=[
                    ft.Row(wrap=True, run_spacing=10,
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Row(
                                controls=[
                                    ft.IconButton(
                                        icon=ft.Icons.ARROW_BACK_ROUNDED,
                                        icon_color=TEXT_SECONDARY,
                                        bgcolor=BG_CARD,
                                        width=44, height=36,
                                        style=ft.ButtonStyle(
                                            shape=ft.RoundedRectangleBorder(radius=12)
                                        ),
                                        on_click=lambda e: self.app.show_view("HomeView"),
                                    ),
                                    ft.Container(width=12),
                                    ft.Text("Pedidos Ativos", style=font_header(), color=TEXT_PRIMARY),
                                ],
                            ),
                            ft.Button(
                                visible=tem_pedidos,
                                content=ft.Row(alignment=ft.MainAxisAlignment.CENTER, 
                                    spacing=6,
                                    controls=[
                                        ft.Icon(ft.Icons.ADD, color=ft.Colors.WHITE, size=18),
                                        ft.Text("Novo Pedido", color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
                                    ],
                                ),
                                height=44,
                                style=ft.ButtonStyle(
                                    bgcolor={ft.ControlState.DEFAULT: PRIMARY},
                                    shape=ft.RoundedRectangleBorder(radius=20),
                                    elevation=0,
                                ),
                                on_click=lambda e: self.app.show_view("NovoPedidoView"),
                            ),
                        ],
                    ),

                    ft.Container(height=12),

                    ft.Container(
                        expand=True,
                        content=conteudo_lista,
                    ),
                ],
            ),
        )