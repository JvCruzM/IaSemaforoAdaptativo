"""Coleta uma linha CSV por arranjo físico novo, rotulado manualmente A/B/E."""
import argparse
import csv
from datetime import datetime
from pathlib import Path
import cv2
from cv_features import COLUNAS_COLETA, carregar_config, extrair
from csv_utils import precisa_cabecalho

p=argparse.ArgumentParser()
p.add_argument('--sessao',default='sessao_01',help='Identificador da sessão de coleta')
p.add_argument('--camera',type=int,default=None)
args=p.parse_args()
cfg=carregar_config()
pasta=Path(__file__).resolve().parent.parent/'dados'
pasta.mkdir(exist_ok=True)
csv_path=pasta/'dados_cruzamento.csv'
colunas=COLUNAS_COLETA
try:
    novo=precisa_cabecalho(csv_path,colunas)
except ValueError as exc:
    raise SystemExit(str(exc)) from exc
cap=cv2.VideoCapture(cfg['camera_index'] if args.camera is None else args.camera)
if not cap.isOpened(): raise SystemExit('Câmera não abriu; confira o índice e as permissões.')
with csv_path.open('a',newline='',encoding='utf-8') as arq:
    gravador=csv.DictWriter(arq,fieldnames=colunas)
    if novo:gravador.writeheader()
    print('Troque FISICAMENTE os carrinhos após cada registro. Rotule pela CONTAGEM MANUAL.')
    print('Teclas A/B/E para salvar; Q para encerrar. Regra: diferença >= 2 favorece a via.')
    while True:
        ok,frame=cap.read()
        if not ok: print('Falha ao ler câmera');break
        medidas,visual=extrair(frame,cfg,desenhar=True)
        cv2.putText(visual,'A / B / E: salvar | Q: sair | CONFERIR A CENA',
                    (10,455),cv2.FONT_HERSHEY_SIMPLEX,.5,(255,255,255),2)
        cv2.imshow('Coleta da base propria',visual)
        tecla=cv2.waitKey(30)&255
        if tecla in (ord('q'),27): break
        if tecla in [ord('a'),ord('b'),ord('e')]:
            rotulo=chr(tecla).upper()
            momento=datetime.now().strftime('%Y%m%d_%H%M%S_%f')
            nome=f'{args.sessao}_{momento}.png'
            caminho=pasta/'imagens'/nome
            caminho.parent.mkdir(exist_ok=True)
            cv2.imwrite(str(caminho),frame)
            linha={**medidas,'classe':rotulo,'sessao':args.sessao,
                   'registro_em':momento,'imagem':f'imagens/{nome}'}
            gravador.writerow(linha); arq.flush()
            print('SALVO',rotulo,medidas,'| ATENÇÃO: mude a disposição antes do próximo.')
cap.release();cv2.destroyAllWindows()
print('CSV:',csv_path)
