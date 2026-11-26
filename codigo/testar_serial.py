"""Teste manual da comunicação serial; NÃO executa visão computacional."""
import argparse
import time
p=argparse.ArgumentParser();p.add_argument('--porta',default='loop://');p.add_argument('--duracao',type=int,default=6)
a=p.parse_args()
try:
    import serial
except ImportError:
    raise SystemExit('Instale o requirements.txt (módulo pyserial)')
print('Porta:',a.porta)
with serial.serial_for_url(a.porta,baudrate=9600,timeout=0.2,write_timeout=1) as s:
    if a.porta!='loop://': time.sleep(6) # Arduino V4 reinicia ao abrir porta
    for comando in ('A','B','E'):
        print('ENVIANDO',comando)
        fim=time.monotonic()+a.duracao
        while time.monotonic()<fim:
            s.write((comando+'\n').encode());s.flush();time.sleep(1)
print('FIM. Para Wokwi navegador, envie A/B/E no Monitor Serial manualmente.')
