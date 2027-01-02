from utils import TELA
from utils import L, ANDROID
import asyncio
import flet as ft
from ui.theme import *
from services.voz_service import (
    Gravador, transcrever, interpretar_pedido, ordenar_por_semelhanca, aprender,
)


class PedidoVozDialog(ft.Stack):
    """Grava a fala, mostra o que entendeu e adiciona ao carrinho após conferência."""

    def __init__(self, itens, on_adicionar, on_close):
        super().__init__(expand=True)
        self.itens = itens
        self.on_adicionar = on_adicionar
        self.on_close = on_close
        self.gravador = Gravador()
        self.fechado = False
        self.linhas = []  # (dropdown, campo_qtd, falado, sugerido)

        self.corpo = ft.Column(spacing=12, expand=True, scroll=ft.ScrollMode.AUTO)
        self.aviso = ft.Text("", size=12, color=ft.Colors.AMBER_300)
        self.botoes = ft.Row(alignment=ft.MainAxisAlignment.END)

        self.controls = [
            ft.Container(expand=True, bgcolor=ft.Colors.with_opacity(0.6, ft.Colors.BLACK)),
            ft.Container(
                expand=True,
                alignment=ft.Alignment(0, 0),
                content=ft.Container(
                    width=L(520),
                    height=580,
                    bgcolor=BG_CARD,
                    border_radius=20,
                    padding=20,
                    content=ft.Column(
                        spacing=12,
                        controls=[
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Text("Pedido por voz", size=20, weight=ft.FontWeight.BOLD),
                                    ft.IconButton(icon=ft.Icons.CLOSE, icon_color=TEXT_MUTED, on_click=self.fechar),
                                ],
                            ),
                            self.corpo,
                            self.aviso,
                            self.botoes,
                        ],
                    ),
                ),
            ),
        ]

    def fechar(self, e=None):
        self.fechado = True
        self.gravador.parar()
        self.on_close()

    # ========= GRAVAÇÃO =========
    def gravar(self):
        self.linhas = []
        self.aviso.value = ""
        if ANDROID:
            self._ditar()
            return
        try:
            self.gravador.iniciar()
        except Exception as ex:
            self._erro(f"Não consegui acessar o microfone: {ex}")
            return
        self.corpo.controls = [
            ft.Icon(ft.Icons.MIC, size=64, color=ft.Colors.RED_400),
            ft.Text("Ouvindo...", size=18, weight=ft.FontWeight.BOLD),
            ft.Text('Diga a quantidade antes de cada item. Ex.: "dois Marlboro Box, '
                    'três Coca 600 e um Dunhill maço"', color=TEXT_MUTED),
        ]
        self.botoes.controls = [ft.Button(content=ft.Text("Concluir"), on_click=self._concluir)]

    def _ditar(self):
        campo = ft.TextField(multiline=True, min_lines=3, autofocus=True,
                             label="Toque no microfone do teclado e fale")
        self.corpo.controls = [
            ft.Text('Ex.: "dois Marlboro Box e um Dunhill maço"', color=TEXT_MUTED), campo]

        def entender(e):
            self._mostrar(campo.value or "")
            self.update()

        self.botoes.controls = [ft.Button(content=ft.Text("Entender pedido"), on_click=entender)]

    async def _concluir(self, e):
        audio = self.gravador.parar()
        self.corpo.controls = [ft.ProgressRing(), ft.Text("Entendendo o pedido...")]
        self.botoes.controls = []
        self.update()
        try:
            texto = await asyncio.to_thread(transcrever, audio, self.itens)
        except Exception as ex:
            texto, falha = None, ex
        if self.fechado:
            return
        if texto is None:
            self._erro(f"Falha no reconhecimento (verifique a internet): {falha}")
        else:
            self._mostrar(texto)
        self.update()

    def _gravar_de_novo(self, e):
        self.gravar()
        self.update()

    def _erro(self, mensagem):
        self.corpo.controls = [ft.Text(mensagem)]
        self.botoes.controls = [ft.Button(content=ft.Text("Tentar de novo"), on_click=self._gravar_de_novo)]

    # ========= CONFERÊNCIA =========
    def _mostrar(self, texto):
        resultado = interpretar_pedido(texto, self.itens)
        if not resultado:
            self._erro("Não ouvi nenhum item.")
            return
        self.corpo.controls = [ft.Text(f'Ouvi: "{texto}"', size=12, color=TEXT_MUTED)]
        for r in resultado:
            self._add_linha(r)
        self.botoes.controls = [
            ft.TextButton(content=ft.Text("Gravar de novo"), on_click=self._gravar_de_novo),
            ft.Button(content=ft.Text("Adicionar ao carrinho"), on_click=self._confirmar),
        ]

    def _add_linha(self, r):
        # prováveis primeiro; o resto do catálogo vem depois, do mais parecido ao menos
        candidatos = r["candidatos"]
        ids = {i["id"] for i in candidatos}
        opcoes = candidatos + ordenar_por_semelhanca(
            r["falado"], [i for i in self.itens if i["id"] not in ids])
        # um único provável já vem marcado
        sugerido = str(candidatos[0]["id"]) if len(candidatos) == 1 else None
        dropdown = ft.Dropdown(
            width=L(350),
            value=sugerido,
            hint_text="Escolha o produto",
            menu_height=300,
            options=[
                ft.dropdown.Option(
                    key=str(i["id"]),
                    text=f'{i["nome"]} - R$ {i["valor"] - i.get("desconto", 0):.2f}',
                )
                for i in opcoes
            ],
        )
        qtd = ft.TextField(value=str(r["qtd"]), width=64, text_align=ft.TextAlign.CENTER,
                           keyboard_type=ft.KeyboardType.NUMBER)
        obs = "" if r["qtd_informada"] else " (quantidade não ouvida)"
        bloco = ft.Column(spacing=4)
        if sugerido and not r["certeza"]:
            obs += " - confira o produto"
        linha = (dropdown, qtd, r["falado"], sugerido if r["certeza"] else None)

        def remover(e):
            self.linhas.remove(linha)
            self.corpo.controls.remove(bloco)
            self.update()

        bloco.controls = [
            ft.Text(f'"{r["falado"]}"{obs}', size=12, color=TEXT_MUTED),
            ft.Row(controls=[
                dropdown, qtd,
                ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color=ft.Colors.RED_400, on_click=remover),
            ]),
        ]
        if ANDROID:
            dropdown.width = TELA["largura"] - 80
            rotulo, campos = bloco.controls
            _, _, apagar = campos.controls
            bloco.controls = [rotulo, dropdown,
                              ft.Row(controls=[ft.Text("Quantidade:"), qtd, apagar])]
        self.linhas.append(linha)
        self.corpo.controls.append(bloco)

    def _confirmar(self, e):
        pedido, escolhas = [], []
        for dropdown, campo, falado, certo in self.linhas:
            qtd = (campo.value or "").strip()
            if not dropdown.value or not qtd.isdigit() or int(qtd) == 0:
                self.aviso.value = "Escolha o produto e a quantidade de cada linha, ou remova a linha."
                self.update()
                return
            pedido.append((int(dropdown.value), int(qtd)))
            if dropdown.value != certo:  # você escolheu ou confirmou: guardar
                escolhas.append((falado, int(dropdown.value)))
        try:
            aprender(escolhas)
        except OSError as ex:
            print(f"[voz] não salvou apelidos: {ex}")
        self.fechado = True
        self.on_close()
        self.on_adicionar(pedido)
