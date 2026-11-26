import unittest
from monitor_arduino import MonitorArduino


class SerialSimulada:
    def __init__(self):
        self.dados = bytearray()

    @property
    def in_waiting(self):
        return len(self.dados)

    def read(self, quantidade):
        if not self.dados:
            raise AssertionError('Nao deve ler quando nao ha bytes')
        bloco = bytes(self.dados[:quantidade])
        del self.dados[:quantidade]
        return bloco


class TesteMonitor(unittest.TestCase):
    def test_linhas_fragmentadas_e_multiplas(self):
        serial = SerialSimulada()
        monitor = MonitorArduino()
        self.assertEqual(monitor.ler(serial), [])
        serial.dados.extend(b'[EXTEN')
        self.assertEqual(monitor.ler(serial), [])
        serial.dados.extend(b'SAO] A\r\n[STATUS] B\nresto')
        self.assertEqual(monitor.ler(serial), ['[EXTENSAO] A', '[STATUS] B'])
        serial.dados.extend(b'\n')
        self.assertEqual(monitor.ler(serial), ['resto'])

    def test_limite_de_memoria_e_recuperacao(self):
        serial = SerialSimulada()
        monitor = MonitorArduino()
        serial.dados.extend(b'x' * 10240)
        for _ in range(5):
            self.assertEqual(monitor.ler(serial), [])
        self.assertEqual(len(monitor.pendente), 0)
        serial.dados.extend(b'OK\r\n')
        self.assertEqual(monitor.ler(serial), ['OK'])


if __name__ == '__main__':
    unittest.main()
