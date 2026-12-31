from contextlib import nullcontext
import re
import time

PORTA_COM  = "COM5"
BAUDRATE   = 9600
LARGURA    = 32  # caracteres — papel 32 colunas

# ── Cabeçalho fixo ────────────────────────────────────────────────────────────
CABECALHO = [
    "Loja Larikinha Brinquedos",
    "&",
    "Tabacaria do Chicao",
    "",
    "Av. Liberdade 77",
    "Vila Francisco de Tulio",
    "Franco da Rocha - SP",
]

NUM_LINHAS_CABECALHO = len(CABECALHO) + 4  # cabecalho + separadores + nome comprador


def _limpar(texto: str) -> str:
    return re.sub(r'[\u200B\u200C\u200D\uFEFF]', '', texto)


def montar_nota(pedido: dict) -> str:
    """Monta o texto da nota fiscal e retorna como string."""
    L = LARGURA
    linhas = []

    sep = "-" * L

    # ── cabeçalho ─────────────────────────────────────────────────────────────
    linhas.append(sep)
    linhas.append("")
    for linha in CABECALHO:
        linhas.append(linha.center(L))
    linhas.append("")
    linhas.append(sep)

    # ── comprador ─────────────────────────────────────────────────────────────
    cliente = pedido.get("cliente", "Cliente")
    linhas.append(f"Nome do Comprador: {cliente}")
    linhas.append(sep)

    # ── cabeçalho da tabela ───────────────────────────────────────────────────
    linhas.append("")
    linhas.append(f"{'Produto':<7}{'Valor':>7}{'Quant.':>9}{'Total':>8}")
    linhas.append(sep)

    # ── itens ─────────────────────────────────────────────────────────────────
    for item in pedido.get("itens", []):
        nome     = item.get("nome", "")
        qtd      = item.get("qtd", 0)
        subtotal = item.get("subtotal", 0.0)
        unit     = subtotal / qtd if qtd else 0.0

        unit_str     = f"{unit:.2f}".replace('.', ',')
        qtd_str      = str(qtd)
        subtotal_str = f"{subtotal:.2f}".replace('.', ',')

        linha_val = f"{unit_str} x {qtd_str}   {subtotal_str}"

        linhas.append(nome[:L])
        linhas.append(linha_val.center(L))
        linhas.append("")
    # ── totais ────────────────────────────────────────────────────────────────
    linhas.append(sep)
    subtotal_geral = pedido.get("subtotal", 0.0)
    desconto_pct   = pedido.get("desconto_pct", 0.0)
    desconto_valor = pedido.get("desconto_valor", 0.0)
    total          = pedido.get("total", 0.0)

    if desconto_valor > 0:
        linhas.append(f"Subtotal: R$ {subtotal_geral:.2f}")
        linhas.append(f"Desconto ({desconto_pct:.0f}%): R$ {desconto_valor:.2f}")
        linhas.append("")

    linhas.append(f"Total Final: R$ {total:.2f}")
    linhas.append(sep)

    # ── data/hora ─────────────────────────────────────────────────────────────
    data_pedido = pedido.get("data", "")
    hora_pedido = pedido.get("hora", "")
    data_hora = f"{data_pedido} - {hora_pedido}"
    linhas.append("")
    linhas.append(data_hora.center(L))
    linhas.append("")

    return "\n".join(_limpar(l) for l in linhas)


def imprimir_nota(pedido: dict, porta: str = PORTA_COM, baudrate: int = BAUDRATE, destino=None):
    """Envia a nota para a impressora térmica via serial/Bluetooth."""
    if destino is None:
        import serial

    texto  = montar_nota(pedido)
    linhas = texto.splitlines()

    with (nullcontext(destino) if destino is not None
          else serial.Serial(porta, baudrate, timeout=1)) as imp:
        time.sleep(1)
        imp.write(b"\x1B\x40")  # reset
        imp.write(b"\n")

        for i, linha in enumerate(linhas):
            # primeiras linhas do cabeçalho centralizam
            if i < NUM_LINHAS_CABECALHO:
                imp.write(b"\x1B\x61\x01")
            else:
                imp.write(b"\x1B\x61\x00")
            imp.write((linha + "\n").encode("utf-8"))

        imp.write(b"\n\n\n\x1D\x56\x00")  # corte de papel