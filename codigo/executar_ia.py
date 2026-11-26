"""Aplicação: webcam -> OpenCV -> árvore treinada -> A/B/E via serial.
Não altera LEDs diretamente. Com câmera indisponível tenta enviar 'E'.
"""
import argparse
import csv
from datetime import datetime
from pathlib import Path
import time
import cv2
import joblib
import pandas as pd
from cv_features import FEATURES, carregar_config, config_visao, extrair
from csv_utils import precisa_cabecalho
from monitor_arduino import MonitorArduino

root=Path(__file__).resolve().parent.parent
p=argparse.ArgumentParser()
p.add_argument('--porta',default=None,help='COM3, /dev/ttyACM0 ou rfc2217://localhost:4000')
p.add_argument('--sem-serial',action='store_true',help='Só mostrar a previsão na tela')
p.add_argument('--camera',type=int,default=None)
p.add_argument('--monitor-arduino',action='store_true',help='Mostrar o diagnostico do Arduino neste terminal')
args=p.parse_args()
cfg=carregar_config()
pacote=joblib.load(root/'modelo'/'modelo_arvore.joblib')
if pacote['features']!=FEATURES:raise SystemExit('Modelo incompatível: execute python treinar_modelo.py para usar as três características atuais.')
if pacote['config_visao']!=config_visao(cfg):
    raise SystemExit('A configuração visual mudou desde o treinamento. Refaça a coleta/treino ou recupere config.json usado no modelo.')
modelo=pacote['modelo']
pasta=root/'resultados';pasta.mkdir(exist_ok=True)
caminho=pasta/'historico_ia.csv'
colunas_historico=['data_hora',*FEATURES,'classe_prevista','confianca','enviado']
try:
    novo=precisa_cabecalho(caminho,colunas_historico)
except ValueError as exc:
    raise SystemExit(str(exc)) from exc
porta=args.porta or cfg['porta_serial']
ser=None
if not args.sem_serial:
    try:
        import serial
        ser=serial.serial_for_url(porta,baudrate=cfg['baudrate'],timeout=0.1,write_timeout=1)
        print('Conectado à serial:',porta,'@',cfg['baudrate'])
        time.sleep(6) # O teste inicial de LEDs da V4 bloqueia o sketch por ~4,8 s
    except Exception as e: raise SystemExit(f'Serial indisponível: {e}. Use --sem-serial para observar a IA sem Arduino.')

def enviar(cmd):
    if ser:
        ser.write((cmd+'\n').encode('ascii'))
        ser.flush()

cap=cv2.VideoCapture(cfg['camera_index'] if args.camera is None else args.camera)
if not cap.isOpened():
    try: enviar('E')
    finally:
        if ser:ser.close()
    raise SystemExit('Webcam não abriu; comando E enviado se a serial estava disponível.')
ultima=0
falhas=0
monitor=MonitorArduino()
try:
    with caminho.open('a',newline='',encoding='utf-8') as arquivo:
        writer=csv.writer(arquivo)
        if novo:writer.writerow(colunas_historico)
        print('Pressione Q na janela para encerrar.')
        while True:
            if ser:
                for mensagem in monitor.ler(ser):
                    if args.monitor_arduino:
                        print('[ARDUINO]',mensagem)
            ok,frame=cap.read()
            if not ok:
                falhas+=1
                enviar('E')
                if falhas>=5:
                    print('Câmera falhou cinco vezes consecutivas: encerrando com E.');break
                time.sleep(.15);continue
            falhas=0
            medidas,vis=extrair(frame,cfg,desenhar=True)
            X=pd.DataFrame([[medidas[c] for c in FEATURES]],columns=FEATURES)
            proba=modelo.predict_proba(X)[0]
            idx=int(proba.argmax())
            classe=str(modelo.classes_[idx])
            confianca=float(proba[idx])
            comando=classe if classe in ('A','B') and confianca>=cfg['limiar_confianca'] else 'E'
            cv2.putText(vis,f'IA: {classe} | conf: {confianca:.2f} | serial: {comando}',
                        (12,440),cv2.FONT_HERSHEY_SIMPLEX,.57,(255,255,255),2)
            cv2.imshow('IA - Semaforo Adaptativo V4',vis)
            agora=time.monotonic()
            if agora-ultima>=cfg['intervalo_envio_s']:
                enviar(comando)
                print(f"{comando} | estimativa A={medidas['qtd_A']} B={medidas['qtd_B']} | modelo={classe} p={confianca:.2f}")
                writer.writerow([datetime.now().isoformat(timespec='seconds'),
                                 *[medidas[c] for c in FEATURES],classe,round(confianca,3),comando])
                arquivo.flush(); ultima=agora
            if cv2.waitKey(1)&255 in (ord('q'),27):break
finally:
    try: enviar('E')
    except Exception:pass
    if ser:ser.close()
    cap.release();cv2.destroyAllWindows()
