"""Ajusta as telas para celular (largura menor que 700)."""


def adaptar(ctrl, largura: float):
    if ctrl is None or largura >= 700:
        return ctrl
    w = getattr(ctrl, "width", None)
    if isinstance(w, (int, float)) and w > largura - 40:
        ctrl.width = largura - 40
    pad = getattr(ctrl, "padding", None)
    if isinstance(pad, (int, float)) and pad > 12:
        ctrl.padding = 12
    filhos = getattr(ctrl, "controls", None)
    eh_linha = type(ctrl).__name__ == "Row"
    # linhas quebram para baixo em vez de cortar na lateral
    if eh_linha and filhos and len(filhos) > 1 and not getattr(ctrl, "scroll", None):
        ctrl.wrap = True
        ctrl.run_spacing = 8
        for filho in filhos:
            if getattr(filho, "expand", None):
                filho.expand = None
                if getattr(filho, "width", None) is None and type(filho).__name__ != "Text":
                    filho.width = largura - 40
    for filho in list(filhos or []):
        adaptar(filho, largura)
    conteudo = getattr(ctrl, "content", None)
    if conteudo is not None and not isinstance(conteudo, str):
        adaptar(conteudo, largura)
    return ctrl
