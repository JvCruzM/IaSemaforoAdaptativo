# Execução e configuração

## Instalação

Na raiz, em PowerShell:

```powershell
cd codigo
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

O ambiente conferido utiliza Python 3.13.17. `requirements.txt` define faixas de versões; para instalar as versões registradas dos principais pacotes, use `-r requirements-validado.txt`. Este último não é um lock completo das dependências transitivas.

Em Linux/macOS, use `python3 -m venv .venv` e `.venv/bin/python`. Ajuste o acesso à webcam e à porta serial. Esses sistemas não foram validados fisicamente nesta entrega.

## Configuração

`codigo/config.json` é carregado ao iniciar. Reinicie a aplicação depois de alterá-lo.

| Campo | Valor incluído / função |
|---|---|
| camera_index | 1; índice da webcam |
| largura, altura | 640 × 480 |
| roi_a, roi_b | Recortes [x, y, largura, altura] |
| hsv_min, hsv_max | Intervalo de cor das marcas |
| area_min, area_max, kernel | Filtro e limpeza da máscara |
| porta_serial | COM3; ajustar à placa |
| baudrate | 9600; igual ao Arduino |
| limiar_confianca | 0,65 |
| intervalo_envio_s | 1,0; intervalo de envio, não de troca das luzes |

Os recortes e parâmetros visuais são específicos da montagem. `--camera` e `--porta` permitem selecionar dispositivos pela linha de comando.

## Preparar a base

Dentro de `codigo`, use o Python do ambiente virtual:

```powershell
.\.venv\Scripts\python.exe calibrar_camera.py --camera 1
.\.venv\Scripts\python.exe coletar_dados.py --sessao dia02
```

Na calibração, capture a cena, selecione as regiões A/B e ajuste HSV/áreas seguindo a janela. Na coleta, A/B/E salvam a classe conferida manualmente; Q encerra. Cada registro inclui imagem local.

O CSV fornecido já contém dados. O coletor acrescenta linhas; faça uma cópia antes de iniciar/revisar uma base. Varie o arranjo físico, evitando registrar repetidamente a mesma cena. `revisar_videos.py` é uma ferramenta opcional para vídeos locais, não uma etapa obrigatória; os 10 vídeos de revisão estão incluídos em `dados/videos/`.

## Treinar e executar

```powershell
.\.venv\Scripts\python.exe treinar_modelo.py
.\.venv\Scripts\python.exe executar_ia.py --sem-serial
.\.venv\Scripts\python.exe executar_ia.py --porta COM3 --monitor-arduino
```

Treinar sobrescreve o pacote Joblib e os gráficos. Alterar resolução, ROIs, HSV, áreas ou kernel exige rever/recoletar dados e retreinar; o programa compara a configuração visual atual com a salva. Trocar apenas porta, intervalo ou limiar não exige retreinamento.

Carregue o sketch na placa pela IDE antes da integração. Feche o Monitor Serial antes de abrir a porta pelo Python. Q encerra e o programa tenta enviar E ao sair.

## Diagnóstico

| Sintoma | Verificação |
|---|---|
| Webcam não abre | Índice, conexão e uso por outro aplicativo |
| Contagem errada | Recortes, cor, iluminação, áreas e marcas encostadas |
| Modelo ausente | Treinar com o CSV revisado |
| Configuração incompatível | Rever dados/calibração e retreinar |
| Cabeçalho incompatível | Conferir as sete colunas; preservar cópia antes de converter |
| Porta ocupada | Fechar Monitor Serial/plotter ou outra instância do Python |
| Sem diagnóstico da placa | Usar --monitor-arduino, conferir 9600 baud e sketch |
| Prioridade muda sem trocar LEDs | Verde mínimo e transições são preservados |

Com Python fechado, use o Monitor Serial a 9600 baud. Com Python funcionando, use seu terminal com `--monitor-arduino`. O histórico de inferência fica em `resultados/historico_ia.csv` e é ignorado na publicação.

## Verificação

Dentro de `codigo`:

```powershell
.\.venv\Scripts\python.exe -m unittest -v testes_automaticos.py teste_monitor_arduino.py
```

Na raiz:

```powershell
node verificacao/verificar_politica_arduino.cjs
```

Para envio manual de A/B/E, sem executar a IA, use `testar_serial.py --porta COM3 --duracao 20` com o Python do ambiente virtual. Cada comando fica sendo enviado uma vez por segundo durante 20 s. Não execute junto com a inferência.

