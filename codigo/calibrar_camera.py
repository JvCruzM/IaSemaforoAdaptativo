"""Seleção das ROIs e ajuste HSV com uma webcam física e GUI OpenCV."""
import argparse
import cv2
from cv_features import carregar_config, salvar_config, redimensionar, extrair

p = argparse.ArgumentParser()
p.add_argument('--camera', type=int, default=None)
args = p.parse_args()
cfg = carregar_config()
idx = cfg['camera_index'] if args.camera is None else args.camera
cap = cv2.VideoCapture(idx)
if not cap.isOpened():
    raise SystemExit(f'Webcam {idx} não abriu. Feche Teams/Zoom e verifique o índice.')

print('Congele a maquete na posição definitiva. Pressione ESPAÇO para capturar uma imagem.')
base = None
while True:
    ok, frame = cap.read()
    if not ok:
        raise SystemExit('Webcam não entregou imagem.')
    frame = redimensionar(frame, cfg)
    cv2.putText(frame,'ESPACO: selecionar ROIs | Q: sair', (12,28),
                cv2.FONT_HERSHEY_SIMPLEX,.55,(255,255,255),2)
    cv2.imshow('Calibracao',frame)
    key = cv2.waitKey(1)&255
    if key == ord('q'):
        cap.release(); cv2.destroyAllWindows(); raise SystemExit(0)
    if key == 32:
        base = redimensionar(cap.read()[1], cfg)
        break
cv2.destroyWindow('Calibracao')
for via in ('A','B'):
    print(f'Selecione APENAS a fila da VIA {via}, ENTER para confirmar.')
    roi = cv2.selectROI(f'Recorte VIA {via} / ENTER confirma',base,False,False)
    cv2.destroyWindow(f'Recorte VIA {via} / ENTER confirma')
    if roi[2]==0 or roi[3]==0:
        raise SystemExit('Seleção cancelada, config.json preservado.')
    cfg[f'roi_{via.lower()}'] = [int(v) for v in roi]

nome='Ajuste de cor HSV: T e Z saem salvando'
cv2.namedWindow(nome,cv2.WINDOW_NORMAL)
for chave,valor,maxi in [
    ('H min',cfg['hsv_min'][0],179),('S min',cfg['hsv_min'][1],255),
    ('V min',cfg['hsv_min'][2],255),('H max',cfg['hsv_max'][0],179),
    ('S max',cfg['hsv_max'][1],255),('V max',cfg['hsv_max'][2],255),
    ('Area min',cfg['area_min'],500),('Area max',cfg['area_max'],10000)]:
    cv2.createTrackbar(chave,nome,int(valor),maxi,lambda _:None)
print('Mova os controles HSV até cada adesivo aparecer como um único contorno verde.')
while True:
    nomes=['H min','S min','V min','H max','S max','V max']
    vals=[cv2.getTrackbarPos(n,nome) for n in nomes]
    cfg['hsv_min'],cfg['hsv_max']=vals[:3],vals[3:]
    cfg['area_min']=max(1,cv2.getTrackbarPos('Area min',nome))
    cfg['area_max']=max(cfg['area_min'],cv2.getTrackbarPos('Area max',nome))
    ok,imagem=cap.read()
    if not ok: break
    try:
        medidas,visual=extrair(imagem,cfg,desenhar=True)
        cv2.imshow(nome,visual)
    except Exception as e:
        print('Parâmetro inválido:',e)
        break
    if cv2.waitKey(30)&255 in (ord('t'),ord('z'),27):
        salvar_config(cfg)
        print('Configuração salva em config.json:',medidas)
        break
cap.release();cv2.destroyAllWindows()
