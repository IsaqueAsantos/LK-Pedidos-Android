from utils import L
from utils import imagem_src
from utils import salvar_imagem_item
import flet as ft
from ui.theme import *
from controllers.itens_cadastrados_controller import ItensController

# ===== HELPERS =====
def Label(text):
    return ft.Text(text, style=font_label())

def Input(**kwargs):
    return ft.TextField(
        height=44,
        border_radius=14,
        bgcolor=BG_CARD_HOVER,
        border_color=BG_CARD_HOVER,
        color=TEXT_PRIMARY,
        hint_style=ft.TextStyle(color=TEXT_MUTED),
        **kwargs
    )

def DropdownField(options, value=None):
    return ft.Dropdown(
        height=44,
        border_radius=14,
        bgcolor=BG_CARD_HOVER,
        border_color=BG_CARD_HOVER,
        color=TEXT_PRIMARY,
        value=value,
        options=[ft.dropdown.Option(o) for o in options],
    )


class EditarItemView:
    def __init__(self, app, item):
        self.app = app
        self.item = item
        self.controller = ItensController()
        self._imagem_path = None  # nova imagem selecionada (ou None = mantém a atual)

        # ===== INPUTS =====
        self.nome = Input(hint_text="Ex: Rothmans Blue Maço", value=item["nome"])
        self.valor = Input(hint_text="R$ 0,00", value=str(item["valor"]))
        self.categoria = DropdownField(
            ["Marlboro", "Souza Cruz", "JTI", "Paraguai",
            "Comida", "Material", "Bebida", "Outros"],
            value=item.get("categoria"),
        )

        # ===== PREVIEW =====
        tem_imagem = bool(item.get("imagem"))

        self._preview_icon = ft.Icon(ft.Icons.IMAGE, color=TEXT_MUTED, visible=not tem_imagem)

        self._preview_img = ft.Image(
            src=imagem_src(item.get("imagem", "")),
            visible=tem_imagem,
            width=124,
            height=124,
            fit="cover",
        )

        self._preview_container = ft.Container(
            width=124,
            height=124,
            border_radius=16,
            bgcolor=BG_CARD_HOVER,
            alignment=ft.Alignment(0, 0),
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
            content=ft.Stack(
                controls=[
                    ft.Container(
                        width=124,
                        height=124,
                        alignment=ft.Alignment(0, 0),
                        content=self._preview_icon,
                    ),
                    self._preview_img,
                ]
            ),
        )

    # ===== SELETOR DE IMAGEM =====
    async def _pick_file(self, e):
        arquivos = await ft.FilePicker().pick_files(file_type=ft.FilePickerFileType.IMAGE)
        if not arquivos:
            return
        path = arquivos[0].path

        self._imagem_path = path
        self._preview_img.src = path
        self._preview_img.visible = True
        self._preview_icon.visible = False
        self.app.page.update()

    # ===== SALVAR =====
    def _salvar(self, e):
        valor_str = self.valor.value.replace("R$", "").replace(",", ".").strip()

        try:
            valor_float = float(valor_str)
        except ValueError:
            print("Valor inválido")
            return

        if self._imagem_path:
            imagem = salvar_imagem_item(self._imagem_path, self.item["id"])
        else:
            imagem = None

        self.controller.editar_item(
            item_id=self.item["id"],
            nome=self.nome.value,
            valor=valor_float,
            categoria=self.categoria.value,
            imagem=imagem,
        )

        self.app.show_view("ItensView")

    # ===== UI =====
    def render(self):
        return ft.Container(
            expand=True,
            bgcolor=BG_MAIN,
            alignment=ft.Alignment(0, 0),
            content=ft.Column(
                expand=True,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=24,
                controls=[
                    ft.Container(
                        alignment=ft.Alignment(0, 0),
                        padding=ft.padding.symmetric(horizontal=16),
                        content=ft.Column(
                            width=L(350),
                            spacing=24,
                            controls=[

                                # HEADER
                                ft.Row(
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                    controls=[
                                        ft.IconButton(
                                            icon=ft.Icons.ARROW_BACK,
                                            icon_color=TEXT_SECONDARY,
                                            bgcolor=BG_CARD,
                                            width=42,
                                            height=36,
                                            style=ft.ButtonStyle(
                                                shape=ft.RoundedRectangleBorder(radius=12)
                                            ),
                                            on_click=lambda e: self.app.show_view("ItensView"),
                                        ),
                                        ft.Container(width=16),
                                        ft.Text("Editar Item", style=font_header()),
                                    ],
                                ),

                                # CARD
                                ft.Container(
                                    alignment=ft.Alignment(0, 0),
                                    content=ft.Container(
                                        padding=24,
                                        border_radius=20,
                                        bgcolor=BG_CARD,
                                        content=ft.Column(
                                            spacing=30,
                                            controls=[

                                                Label("Atualizar a Imagem do Produto"),

                                                ft.Row(
                                                    spacing=12,
                                                    controls=[
                                                        self._preview_container,
                                                        ft.ElevatedButton(
                                                            height=124,
                                                            width=165,
                                                            bgcolor=BG_CARD_HOVER,
                                                            style=ft.ButtonStyle(
                                                                shape=ft.RoundedRectangleBorder(radius=16),
                                                            ),
                                                            on_click=self._pick_file,
                                                            content=ft.Row(
                                                                spacing=8,
                                                                controls=[
                                                                    ft.Icon(ft.Icons.UPLOAD, color=TEXT_MUTED, size=18),
                                                                    ft.Text("Mudar imagem", style=font_text()),
                                                                ],
                                                            ),
                                                        ),
                                                    ],
                                                ),

                                                Label("Atualizar o Nome *"),
                                                self.nome,

                                                ft.Row(
                                                    spacing=12,
                                                    controls=[
                                                        ft.Column(
                                                            spacing=6,
                                                            width=140,
                                                            controls=[
                                                                Label("Atualizar o Valor *"),
                                                                self.valor,
                                                            ],
                                                        ),
                                                        ft.Column(
                                                            expand=True,
                                                            spacing=6,
                                                            controls=[
                                                                Label("Mudar a Categoria *"),
                                                                self.categoria,
                                                            ],
                                                        ),
                                                    ],
                                                ),

                                                ft.ElevatedButton(
                                                    height=48,
                                                    width=L(300),
                                                    bgcolor=PRIMARY,
                                                    style=ft.ButtonStyle(
                                                        shape=ft.RoundedRectangleBorder(radius=18)
                                                    ),
                                                    on_click=self._salvar,
                                                    content=ft.Row(
                                                        alignment=ft.MainAxisAlignment.CENTER,
                                                        spacing=8,
                                                        controls=[
                                                            ft.Icon(ft.Icons.SAVE, color=ft.Colors.WHITE, size=18),
                                                            ft.Text("Atualizar Item", style=font_button()),
                                                        ],
                                                    ),
                                                ),
                                            ],
                                        ),
                                    ),
                                ),
                            ],
                        ),
                    ),
                ],
            ),
        )