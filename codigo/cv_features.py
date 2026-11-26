"""Extração de três características visuais das regiões A e B da maquete.
Apenas processamento de imagem: ainda NÃO há aprendizado de máquina aqui.
"""
import json
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / 'config.json'
FEATURES = ['qtd_A', 'qtd_B', 'diferenca_qtd']
COLUNAS_COLETA = FEATURES + ['classe', 'sessao', 'registro_em', 'imagem']
CHAVES_VISAO = ['largura','altura','roi_a','roi_b','hsv_min','hsv_max',
                'area_min','area_max','kernel']


def carregar_config(path=CONFIG_PATH):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def salvar_config(config, path=CONFIG_PATH):
    Path(path).write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding='utf-8')


def config_visao(config):
    return {k: config[k] for k in CHAVES_VISAO}


def redimensionar(quadro, config):
    return cv2.resize(quadro, (int(config['largura']), int(config['altura'])))


def _roi(imagem, valores):
    x, y, w, h = (int(n) for n in valores)
    altura, largura = imagem.shape[:2]
    if min(x, y) < 0 or w <= 0 or h <= 0 or x + w > largura or y + h > altura:
        raise ValueError(f'ROI inválida {valores}: ajuste em config.json/calibrar_camera.py')
    return imagem[y:y + h, x:x + w]


def _medir_roi(quadro, retangulo, cfg):
    roi = _roi(quadro, retangulo)
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    baixo = np.array(cfg['hsv_min'], dtype=np.uint8)
    alto = np.array(cfg['hsv_max'], dtype=np.uint8)
    mascara = cv2.inRange(hsv, baixo, alto)
    k = max(1, int(cfg['kernel']))
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    mascara = cv2.morphologyEx(mascara, cv2.MORPH_OPEN, kernel)
    mascara = cv2.morphologyEx(mascara, cv2.MORPH_CLOSE, kernel)
    contornos, _ = cv2.findContours(mascara, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    validos = [c for c in contornos if cfg['area_min'] <= cv2.contourArea(c) <= cfg['area_max']]
    return len(validos), validos, mascara


def extrair(quadro, cfg, desenhar=False):
    """Retorna (dict com as três features, imagem de depuração)."""
    quadro = redimensionar(quadro, cfg)
    visual = quadro.copy()
    dados = {}
    for via in ('A', 'B'):
        ret = cfg[f'roi_{via.lower()}']
        qtd, contornos, _ = _medir_roi(quadro, ret, cfg)
        dados[f'qtd_{via}'] = qtd
        if desenhar:
            x,y,w,h = [int(a) for a in ret]
            cv2.rectangle(visual, (x,y), (x+w,y+h), (255,255,255), 2)
            cv2.drawContours(visual[y:y+h, x:x+w], contornos, -1, (0,255,0), 2)
            cv2.putText(visual, f'{via}: {qtd} marcas',
                        (x, max(25,y-12)), cv2.FONT_HERSHEY_SIMPLEX, .53, (255,255,255), 2)
    dados['diferenca_qtd'] = dados['qtd_A'] - dados['qtd_B']
    return dados, visual


def classe_por_contagem_manual(qtd_a, qtd_b):
    """Regra de rotulagem MANUAL descrita na documentação técnica V2."""
    dif = qtd_a - qtd_b
    return 'A' if dif >= 2 else 'B' if dif <= -2 else 'E'
