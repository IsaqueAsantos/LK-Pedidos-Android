import flet as ft


def controles_paginacao(pagina: int, total: int, ir_para):
    return [
        ft.IconButton(icon=ft.Icons.CHEVRON_LEFT, disabled=pagina == 0,
                      on_click=lambda e: ir_para(pagina - 1)),
        ft.Text(f"Página {pagina + 1} de {total}"),
        ft.IconButton(icon=ft.Icons.CHEVRON_RIGHT, disabled=pagina >= total - 1,
                      on_click=lambda e: ir_para(pagina + 1)),
    ]
