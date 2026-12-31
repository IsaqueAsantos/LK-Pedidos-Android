import flet as ft

TAG_COLORS = {
    "souza cruz": ft.Colors.BLUE_900,
    "marlboro": ft.Colors.RED_900,
    "jti": ft.Colors.ORANGE_400,
    "bebida": ft.Colors.TEAL_400,
    "comida": ft.Colors.BROWN_600,
    "material": ft.Colors.GREEN_800,
    "outros": ft.Colors.GREY_700,
    "paraguai": ft.Colors.PINK_900,
}

def get_tag_color(categoria: str, default):
    if not categoria:
        return default

    key = categoria.strip().lower()
    return TAG_COLORS.get(key, default)
