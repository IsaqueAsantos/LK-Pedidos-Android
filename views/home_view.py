from utils import ANDROID, TELA
from utils import L
import flet as ft
import asyncio
import json
from datetime import datetime
from pathlib import Path
from utils import resource_path

BG_PATH = resource_path("assets/bg.png")

BG_MAIN      = "#0A0F1E"
BG_CARD      = "#141D2E"
PRIMARY      = "#2563EB"
TEXT_PRIMARY = "#F1F5F9"
TEXT_MUTED   = "#64748B"


class HomeView:
    def __init__(self, app):
        self.app = app
        self.menu_open = False
        self._clock_task = None

        self.menu_items_data = [
            ("Pedidos",                ft.Icons.RECEIPT_LONG,                "PedidosView"),
            ("Itens Cadastrados",      ft.Icons.INVENTORY_2_OUTLINED,        "ItensView"),
            ("Cadastrar",              ft.Icons.ADD_CIRCLE_OUTLINE,          "CadastrarView"),
            ("Histórico",              ft.Icons.HISTORY,                     "HistoricoView"),
            ("Verificar Atualizações", ft.CupertinoIcons.ARROW_2_CIRCLEPATH, "AtualizacoesView"),
        ]

        self.menu_controls = []
        self._frase = self._load_frase()

        self._time_ref = ft.Ref[ft.Text]()
        self._date_ref = ft.Ref[ft.Text]()

        self.overlay = ft.Container(
            expand=True,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            opacity=0,
            visible=False,
            animate_opacity=ft.Animation(280, ft.AnimationCurve.EASE_OUT),
            on_click=lambda e: asyncio.create_task(self.close_menu()),
        )

        self.drawer = ft.Container(
            width=L(300),
            top=0, bottom=0, left=-300,
            padding=ft.Padding.only(left=20, right=20, top=10, bottom=20),
            bgcolor="#0E1625",
            shadow=ft.BoxShadow(
                blur_radius=24,
                color=ft.Colors.with_opacity(0.4, ft.Colors.BLACK),
                offset=ft.Offset(4, 0),
            ),
            animate_position=ft.Animation(300, ft.AnimationCurve.EASE_OUT),
            content=self._drawer_content(),
        )

    # ── frase ─────────────────────────────────────────────────────────────────

    def _load_frase(self) -> str:
        path = Path(resource_path("data/frases.json"))
        if not path.exists():
            return "404 - error"
        try:
            with path.open(encoding="utf-8") as f:
                raw = f.read().strip()
            if raw.endswith(","):
                raw = raw[:-1]
            if not raw.startswith("["):
                raw = "[" + raw + "]"
            frases = json.loads(raw)
            if isinstance(frases, list) and frases:
                day = datetime.now().timetuple().tm_yday
                return str(frases[(day - 1) % len(frases)]).strip()
        except Exception as ex:
            print(f"[HomeView] Erro ao ler frases: {ex}")
        return "404 - error"

    # ── menu helpers ──────────────────────────────────────────────────────────

    def _menu_item(self, text, icon, route):
        return ft.Container(
            height=72,
            padding=ft.Padding.symmetric(horizontal=16),
            border_radius=14,
            bgcolor=BG_CARD,
            ink=True,
            opacity=0,
            offset=ft.Offset(-0.8, 0),
            animate_offset=ft.Animation(350, ft.AnimationCurve.EASE_OUT),
            animate_opacity=ft.Animation(350, ft.AnimationCurve.EASE_OUT),
            on_click=lambda e, r=route: asyncio.create_task(self._go(r)),
            content=ft.Row(
                spacing=14,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(
                        width=40, height=40,
                        border_radius=10,
                        bgcolor=PRIMARY,
                        alignment=ft.Alignment(0, 0),
                        content=ft.Icon(icon, color=ft.Colors.WHITE, size=20),
                    ),
                    ft.Text(text, size=15, weight=ft.FontWeight.BOLD,
                            color=TEXT_PRIMARY, expand=True),
                    ft.Icon(ft.Icons.CHEVRON_RIGHT, color=TEXT_MUTED, size=20),
                ],
            ),
        )

    async def _go(self, route):
        await self.close_menu()
        self.app.show_view(route)

    def _drawer_content(self):
        self.menu_controls = [
            self._menu_item(text, icon, route)
            for text, icon, route in self.menu_items_data
        ]
        return ft.Column(
            expand=True,
            controls=[
                ft.Container(
                    padding=ft.Padding.only(bottom=20),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Column(
                                spacing=2,
                                controls=[
                                    ft.Text("Menu", size=26, weight=ft.FontWeight.BOLD,
                                            color=TEXT_PRIMARY),
                                    ft.Text("LK - Sistema de Pedidos",
                                            size=13, color=TEXT_MUTED),
                                ],
                            ),
                            ft.IconButton(
                                icon=ft.Icons.CLOSE,
                                icon_color=TEXT_PRIMARY,
                                bgcolor=BG_CARD,
                                on_click=lambda e: asyncio.create_task(self.close_menu()),
                            ),
                        ],
                    ),
                ),
                ft.Column(
                    expand=True,
                    spacing=12,
                    controls=self.menu_controls,
                ),
            ],
        )

    # ── animações ─────────────────────────────────────────────────────────────

    async def _animate_items_in(self):
        for item in self.menu_controls:
            item.opacity = 1
            item.offset = ft.Offset(0, 0)
            item.update()
            await asyncio.sleep(0.08)

    def _reset_items(self):
        for item in self.menu_controls:
            item.opacity = 0
            item.offset = ft.Offset(-0.8, 0)

    async def toggle_menu(self, e=None):
        if self.menu_open:
            await self.close_menu()
        else:
            await self.open_menu()

    async def open_menu(self):
        self.menu_open = True
        self._reset_items()
        self.overlay.visible = True
        self.overlay.opacity = 1
        self.drawer.left = 0
        self.overlay.update()
        self.drawer.update()
        await asyncio.sleep(0.05)
        await self._animate_items_in()

    async def close_menu(self):
        if not self.menu_open:
            return
        self.menu_open = False
        self.drawer.left = -300
        self.overlay.opacity = 0
        self.drawer.update()
        self.overlay.update()
        await asyncio.sleep(0.3)
        self.overlay.visible = False
        self.overlay.update()

    # ── relógio ───────────────────────────────────────────────────────────────

    async def _tick(self):
        DAYS_PT = ["Segunda-Feira", "Terça-Feira", "Quarta-Feira",
                   "Quinta-Feira", "Sexta-Feira", "Sábado", "Domingo"]
        MONTHS_PT = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
                     "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]
        try:
            while True:
                now = datetime.now()
                date_str = (
                    f"{DAYS_PT[now.weekday()].upper()}, "
                    f"{now.day:02d} DE {MONTHS_PT[now.month - 1].upper()}"
                )
                time_str = now.strftime("%H:%M:%S")
                try:
                    if self._date_ref.current:
                        self._date_ref.current.value = date_str
                        self._date_ref.current.update()
                    if self._time_ref.current:
                        self._time_ref.current.value = time_str
                        self._time_ref.current.update()
                except RuntimeError:
                    # Sessão destruída (view desmontada) — encerra o loop limpo
                    break
                await asyncio.sleep(1)
        except asyncio.CancelledError:
            pass

    def did_mount(self):
        self._clock_task = asyncio.create_task(self._tick())

    def will_unmount(self):
        if self._clock_task:
            self._clock_task.cancel()

    # ── cabeçalho responsivo ──────────────────────────────────────────────────

    def _build_header(self) -> ft.Control:
        DAYS_PT = ["Segunda-Feira", "Terça-Feira", "Quarta-Feira",
                   "Quinta-Feira", "Sexta-Feira", "Sábado", "Domingo"]
        MONTHS_PT = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
                     "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]
        now = datetime.now()
        date_str = (
            f"{DAYS_PT[now.weekday()].upper()}, "
            f"{now.day:02d} DE {MONTHS_PT[now.month - 1].upper()}"
        )
        time_str = now.strftime("%H:%M:%S")

        inner = ft.Container(
            width=L(560),
            padding=ft.Padding.only(left=28, right=28, top=24, bottom=20),
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.START,
                spacing=2,
                controls=[
                    ft.Text(
                        ref=self._date_ref,
                        value=date_str,
                        size=16,
                        weight=ft.FontWeight.W_600,
                        color=TEXT_MUTED,
                    ),
                    ft.Text(
                        "LK - Sistema de Pedidos",
                        size=36,
                        weight=ft.FontWeight.BOLD,
                        color=TEXT_PRIMARY,
                    ),
                    ft.Text(
                        ref=self._time_ref,
                        value=time_str,
                        size=19,
                        color=TEXT_MUTED,
                    ),
                ],
            ),
        )

        return ft.Container(
            padding=ft.Padding.only(top=48, bottom=12),
            alignment=ft.Alignment(0, 0),
            content=inner,
        )

    # ── card frase do dia ─────────────────────────────────────────────────────

    def _build_frase_card(self) -> ft.Control:
        inner = ft.Container(
            width=L(560),
            padding=ft.Padding.symmetric(horizontal=18, vertical=14),
            border_radius=16,
            bgcolor=ft.Colors.with_opacity(0.55, BG_CARD),
            border=ft.Border(
                top=ft.BorderSide(1, ft.Colors.with_opacity(0.15, ft.Colors.WHITE)),
                right=ft.BorderSide(1, ft.Colors.with_opacity(0.08, ft.Colors.WHITE)),
                bottom=ft.BorderSide(1, ft.Colors.with_opacity(0.08, ft.Colors.WHITE)),
                left=ft.BorderSide(3, PRIMARY),
            ),
            shadow=ft.BoxShadow(
                blur_radius=20,
                color=ft.Colors.with_opacity(0.8, ft.Colors.BLACK),
                offset=ft.Offset(0, 6),
            ),
            content=ft.Row(
                spacing=14,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(
                        width=36, height=36,
                        border_radius=9,
                        bgcolor=ft.Colors.with_opacity(0.18, PRIMARY),
                        alignment=ft.Alignment(0, 0),
                        content=ft.Icon(ft.Icons.FORMAT_QUOTE, color=PRIMARY, size=20),
                    ),
                    ft.Column(
                        expand=True,
                        spacing=4,
                        controls=[
                            ft.Text(
                                "FRASE DO DIA",
                                size=10,
                                weight=ft.FontWeight.W_700,
                                color=PRIMARY,
                            ),
                            ft.Text(
                                self._frase,
                                size=13,
                                color=TEXT_PRIMARY,
                                italic=True,
                                overflow=ft.TextOverflow.VISIBLE,
                                no_wrap=False,
                            ),
                        ],
                    ),
                ],
            ),
        )

        return ft.Container(
            alignment=ft.Alignment(0, 0),
            content=inner,
        )

    # ── fundo — cobre 100 % da tela sem borda ─────────────────────────────────

    def _build_bg(self):
        has_bg = Path(BG_PATH).exists()
        if has_bg and ANDROID:  # imagem inteira, sem cortar as laterais
            return ft.Container(
                top=0, left=0, right=0, bottom=0,
                alignment=ft.Alignment(0, 1),
                content=ft.Image(src=BG_PATH, fit="cover", width=TELA["largura"],
                                 height=TELA["largura"] * 1.2),
            )
        if has_bg:
            return ft.Container(
                # posicionamento absoluto: gruda em todas as bordas
                top=0, left=0, right=0, bottom=0,
                clip_behavior=ft.ClipBehavior.HARD_EDGE,
                content=ft.Image(
                    src=BG_PATH,
                    fit="cover",  # preenche sem borda/letterbox
                    expand=True,
                    width=float("inf"),
                    height=float("inf"),
                ),
            )
        return ft.Container(
            top=0, left=0, right=0, bottom=0,
            gradient=ft.LinearGradient(
                begin=ft.Alignment(-1, -1),
                end=ft.Alignment(1, 1),
                colors=["#0A0F1E", "#0E1625", "#1A2540"],
            ),
        )

    # ── render ────────────────────────────────────────────────────────────────

    def render(self):
        return ft.Stack(
            expand=True,
            controls=[
                # 1. fundo sólido de segurança
                ft.Container(
                    top=0, left=0, right=0, bottom=0,
                    bgcolor=BG_MAIN,
                ),

                # 2. imagem/gradiente de fundo — ocupa 100 % sem borda
                self._build_bg(),

                # 3. gradiente escuro no topo para legibilidade
                ft.Container(
                    height=280,
                    top=0, left=0, right=0,
                    gradient=ft.LinearGradient(
                        begin=ft.Alignment(0, -1),
                        end=ft.Alignment(0, 1),
                        colors=[
                            ft.Colors.with_opacity(0.97, BG_MAIN),
                            ft.Colors.with_opacity(0.80, BG_MAIN),
                            ft.Colors.with_opacity(0.0,  BG_MAIN),
                        ],
                    ),
                ),

                # 4. conteúdo principal: header + frase (responsivo, sem width fixa)
                ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    spacing=0,
                    controls=[
                        self._build_header(),
                        self._build_frase_card(),
                    ],
                ),

                # 5. botão menu — canto superior esquerdo
                ft.Container(
                    top=16, left=16,
                    content=ft.IconButton(
                        icon=ft.Icons.MENU,
                        icon_color=ft.Colors.WHITE,
                        bgcolor=ft.Colors.with_opacity(0.25, ft.Colors.WHITE),
                        on_click=lambda e: asyncio.create_task(self.toggle_menu()),
                    ),
                ),

                # 6. overlay escuro + drawer lateral
                self.overlay,
                self.drawer,
            ],
        )