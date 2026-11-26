# Semáforo adaptativo com Inteligência Artificial

Protótipo acadêmico que usa uma webcam para contar marcações coloridas nos carrinhos de uma maquete, uma árvore de decisão para recomendar prioridade e um Arduino para controlar semáforos e pedestres.

**Disciplina:** Inteligência Artificial Aplicada

**Equipe:**

- João Vitor Cruz de Menezes
- Elidiane Moniky Vitoria Nunes da Silva
- Jamilly Vitória dos Santos Silva

## Objetivo

Demonstrar construção da base, extração de atributos, treinamento, avaliação e integração da IA com um dispositivo físico. Não foram medidos ganhos de tempo de espera ou de fluxo de trânsito. O projeto é uma maquete didática, não um sistema para trânsito real.

## Funcionamento

```mermaid
flowchart LR
    C[Webcam] --> V[OpenCV: segmentação e contagem]
    V --> X[qtd_A, qtd_B, diferenca_qtd]
    X --> M[Árvore de decisão]
    M --> P[Classe A/B/E e confiança]
    P --> S[Filtro de confiança e serial]
    S --> A[Arduino: fases e pedestres]
```

A árvore recebe **três números**, não fotografias. No treino eles vêm do CSV; em execução, dos quadros da webcam. A maior probabilidade retornada pelo modelo define a classe prevista e a confiança.

| Comando | Significado |
|---|---|
| A | Prioridade para a via A |
| B | Prioridade para a via B |
| E | Equilíbrio / sem preferência |

A/B só são enviados com confiança ≥0,65; caso contrário, envia-se E. O Python envia a cada **1 segundo**, a **9600 baud**. O Arduino considera a mensagem válida por **3 segundos**, alterna as vias e pode prolongar o verde atual até **14 segundos totais**. O pedestre preserva a próxima via reservada.

## Tecnologias

| Tecnologia | Papel |
|---|---|
| Python | Aplicação de visão, treinamento e comunicação |
| OpenCV | Captura, HSV, contornos e visualização |
| NumPy | Matrizes e máscaras |
| pandas | CSV e atributos |
| scikit-learn | Divisão da base, árvore e métricas |
| Matplotlib | Gráficos da árvore e matriz de confusão |
| Joblib | Salvar/carregar modelo e configuração visual |
| pySerial | Comunicação com Arduino |
| Arduino / C++ | Sensores, botão e estados dos semáforos |
| Node.js | Simulação opcional da política do Arduino |

## Início rápido

Ambiente local conferido: **Windows e Python 3.13.17**. Necessários: webcam; para integração física, Arduino com USB e IDE do Arduino. Node.js é usado apenas na simulação opcional.

Depois de baixar ou clonar o repositório, abra o PowerShell na raiz:

```powershell
cd codigo
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest -v testes_automaticos.py teste_monitor_arduino.py
.\.venv\Scripts\python.exe executar_ia.py --sem-serial
```

Os comandos usam diretamente o Python do ambiente virtual; não é necessário ativá-lo. O modelo fornecido corresponde à calibração incluída. Outra câmera/montagem exige calibração e revisão da base; não espere contagens corretas sem esses ajustes.

Para calibrar, coletar e treinar, dentro de `codigo`:

```powershell
.\.venv\Scripts\python.exe calibrar_camera.py --camera 1
.\.venv\Scripts\python.exe coletar_dados.py --sessao dia02
.\.venv\Scripts\python.exe treinar_modelo.py
```

A coleta **acrescenta linhas** ao CSV. Faça uma cópia antes de iniciar uma base nova. O treino sobrescreve o modelo e os gráficos. Pressione **Q** na janela para encerrar coleta/inferência.

Para controlar a placa, carregue [SemaforoIA.ino](codigo/arduino/SemaforoIA/SemaforoIA.ino) pela IDE, feche o Monitor Serial e execute:

```powershell
.\.venv\Scripts\python.exe executar_ia.py --porta COM3 --monitor-arduino
```

Ajuste COM3 para sua placa. O terminal mostra as previsões e os eventos `[ARDUINO]`. Não abra a mesma porta simultaneamente no Python e na IDE.

## Base e resultados

**142 registros revisados**, todos identificados como sessão `dia01`: A=47, B=46, E=49. Divisão estratificada por linhas, com semente 42:

| Conjunto | Amostras | Resultado |
|---|---:|---|
| Treino | 99 | Ajuste do modelo |
| Validação | 21 | 21 acertos |
| Teste | 22 | 22 acertos; acurácia 100%; F1 macro 1,00 |

![Matriz de confusão](resultados/matriz_confusao.png)

**O resultado mede a classificação dos atributos do CSV**, não a precisão da câmera ou do sistema físico completo. A base é pequena, de uma sessão; cenas semelhantes entre subconjuntos podem tornar a avaliação otimista. A árvore reproduziu a regra dos rótulos, que também poderia ser implementada diretamente. O objetivo acadêmico é compreender e implementar o processo completo.

## Organização e documentação

```text
codigo/          Python, configuração, dependências e Arduino
dados/           CSV revisado, imagens, vídeos e descrição da base
modelo/          modelo treinado e instruções
resultados/      árvore e matriz de confusão
verificacao/     simulação da política do Arduino
docs/            execução, método, controle, avaliação e publicação
```

- [Instalação e diagnóstico](docs/EXECUCAO.md)
- [Construção da base e pipeline](docs/PIPELINE.md)
- [Pinagem, fases e protocolo Arduino](docs/ARDUINO.md)
- [Resultados e reprodução](docs/RESULTADOS.md)
- [Descrição da base](dados/README.md)
- [Uso do modelo incluído](modelo/README.md)

## Verificação e demonstração

Os testes Python cobrem imagens sintéticas, formato CSV e leitura serial. Na raiz, execute a simulação opcional:

```powershell
node verificacao/verificar_politica_arduino.cjs
```

Ela executa corpos de funções extraídos do sketch com entradas/saídas simuladas; não compila C++ nem verifica a eletrônica. A equipe relatou funcionamento da maquete durante o desenvolvimento. As 142 [imagens da coleta](dados/imagens/) e os 10 [vídeos de revisão da detecção](dados/videos/) acompanham o repositório. Cada imagem está referenciada na coluna `imagem` do CSV. Esses materiais permitem conferir a extração das contagens; um vídeo demonstrando o funcionamento completo dos semáforos e do pedestre ainda deve ser acrescentado.
