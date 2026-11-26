"""Verificação do formato antes de acrescentar registros a um CSV."""
import csv
from pathlib import Path


def precisa_cabecalho(caminho, colunas):
    """Retorna True para arquivo novo/vazio; rejeita cabeçalhos incompatíveis."""
    caminho = Path(caminho)
    if not caminho.exists() or caminho.stat().st_size == 0:
        return True
    with caminho.open(newline='', encoding='utf-8-sig') as arquivo:
        cabecalho = next(csv.reader(arquivo), None)
    if cabecalho != list(colunas):
        raise ValueError(
            f'CSV incompatível: {caminho}. Esperado: {",".join(colunas)}. '
            'Converta a base para o novo formato ou escolha outro arquivo antes de continuar.'
        )
    return False
