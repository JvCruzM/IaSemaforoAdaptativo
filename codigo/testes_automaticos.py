"""Testes sem webcam, Arduino ou porta COM; execute unittest."""
import unittest
import csv
import tempfile
from pathlib import Path
import numpy as np
import cv2
from cv_features import COLUNAS_COLETA, carregar_config, extrair, classe_por_contagem_manual
from csv_utils import precisa_cabecalho

class TesteVisao(unittest.TestCase):
    def setUp(self):
        self.cfg=carregar_config()
        self.cfg.update({'roi_a':[0,0,200,200],'roi_b':[200,0,200,200],
                         'largura':400,'altura':200,'area_min':35,'area_max':5000,
                         'hsv_min':[80,70,60],'hsv_max':[105,255,255]})

    def test_fundo_sem_marcas(self):
        frame=np.zeros((200,400,3),dtype=np.uint8)
        medidas,_=extrair(frame,self.cfg)
        self.assertEqual((medidas['qtd_A'],medidas['qtd_B']),(0,0))

    def test_duas_marcas_na_via_a(self):
        frame=np.zeros((200,400,3),dtype=np.uint8)
        cv2.circle(frame,(50,100),12,(255,255,0),-1)
        cv2.circle(frame,(100,100),12,(255,255,0),-1)
        medidas,_=extrair(frame,self.cfg)
        self.assertEqual((medidas['qtd_A'],medidas['qtd_B']),(2,0))
        self.assertEqual(medidas,{'qtd_A':2,'qtd_B':0,'diferenca_qtd':2})

    def test_regra_de_rotulagem(self):
        self.assertEqual(classe_por_contagem_manual(4,1),'A')
        self.assertEqual(classe_por_contagem_manual(1,4),'B')
        self.assertEqual(classe_por_contagem_manual(2,1),'E')
        self.assertEqual(classe_por_contagem_manual(0,0),'E')

    def test_marcas_na_via_b_com_desenho(self):
        frame=np.zeros((200,400,3),dtype=np.uint8)
        cv2.circle(frame,(250,100),12,(255,255,0),-1)
        cv2.circle(frame,(300,100),12,(255,255,0),-1)
        medidas,visual=extrair(frame,self.cfg,desenhar=True)
        self.assertEqual(medidas,{'qtd_A':0,'qtd_B':2,'diferenca_qtd':-2})
        self.assertEqual(visual.shape,frame.shape)


class TesteCSV(unittest.TestCase):
    def test_coleta_no_formato_de_sete_colunas(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho=Path(pasta)/'coleta.csv'
            self.assertTrue(precisa_cabecalho(caminho,COLUNAS_COLETA))
            caminho.touch()
            self.assertTrue(precisa_cabecalho(caminho,COLUNAS_COLETA))
            medidas,_=extrair(np.zeros((480,640,3),dtype=np.uint8),carregar_config())
            with caminho.open('w',newline='',encoding='utf-8') as arq:
                writer=csv.DictWriter(arq,fieldnames=COLUNAS_COLETA)
                writer.writeheader()
                writer.writerow({**medidas,'classe':'E','sessao':'teste',
                                 'registro_em':'20261124_120000','imagem':'imagens/teste.png'})
            self.assertFalse(precisa_cabecalho(caminho,COLUNAS_COLETA))
            with caminho.open(newline='',encoding='utf-8') as arq:
                reader=csv.DictReader(arq)
                self.assertEqual(reader.fieldnames,
                    ['qtd_A','qtd_B','diferenca_qtd','classe','sessao','registro_em','imagem'])
                self.assertEqual(next(reader)['diferenca_qtd'],'0')

    def test_rejeita_cabecalho_antigo_sem_alterar_arquivo(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho=Path(pasta)/'coleta.csv'
            original='qtd_A,qtd_B,coluna_antiga,classe\n0,0,0,E\n'
            caminho.write_text(original,encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'CSV incompatível'):
                precisa_cabecalho(caminho,COLUNAS_COLETA)
            self.assertEqual(caminho.read_text(encoding='utf-8'),original)

if __name__=='__main__': unittest.main()
