"""Leitura nao bloqueante do diagnostico serial, preservando linhas parciais."""


class MonitorArduino:
    def __init__(self):
        self.pendente = bytearray()

    def ler(self, serial):
        quantidade = min(serial.in_waiting, 2048)
        if not quantidade:
            return []
        self.pendente.extend(serial.read(quantidade))
        partes = self.pendente.split(b'\n')
        self.pendente = bytearray(partes.pop())
        # Limita memoria mesmo se uma origem defeituosa nunca terminar a linha.
        if len(self.pendente) > 8192:
            self.pendente.clear()
        return [parte.decode('utf-8', errors='replace').rstrip('\r')
                for parte in partes if parte.rstrip(b'\r')]
