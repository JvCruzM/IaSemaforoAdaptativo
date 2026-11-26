# Arduino e comunicação serial

Código atual: [SemaforoIA.ino](../codigo/arduino/SemaforoIA/SemaforoIA.ino), versão V7.1. A placa executa a máquina de estados; o computador processa a webcam e envia prioridades. A árvore não controla os pinos diretamente.

## Pinagem do sketch

| Componente | Pino |
|---|---|
| Via A: vermelho / amarelo / verde | D2 / D3 / D4 |
| Via B: vermelho / amarelo / verde | D5 / D6 / D7 |
| Pedestre: vermelho / verde | D8 / D9 |
| Ultrassônico A: TRIG / ECHO | D10 / D11 |
| Ultrassônico B: TRIG / ECHO | D12 / D13 |
| Potenciômetro | A0 |
| Botão de pedestre | A1, INPUT_PULLUP; pressionado = LOW |

Esta tabela descreve o software. Um esquema elétrico completo da montagem não acompanha esta versão; a equipe ainda deve acrescentar o desenho/foto de suas conexões, alimentação e resistores. A referência de placa usada nas instruções é Arduino Uno.

## Protocolo

9600 baud. O Python envia `A\n`, `B\n` ou `E\n`. O receptor aceita os caracteres A/B/E e ignora os demais, incluindo a quebra de linha. Cada comando válido renova a validade de 3 s. Letras minúsculas não são comandos válidos.

`intervalo_envio_s=1.0` controla o envio no Python, não a frequência de processamento dos quadros nem a troca das luzes. E significa ausência de preferência; não significa todas vermelhas nem travessia de pedestre. Apenas o botão solicita pedestres.

## Política de atendimento

1. Ao iniciar o primeiro atendimento, uma prioridade A/B recente pode escolher a primeira via. Sem ela, começa em A.
2. Ao iniciar um verde, reserva-se a outra via para o próximo atendimento de carros.
3. O mínimo é calculado uma vez: 5–9 s pelo potenciômetro, mais 2,5 s se o sensor detectar distância menor que 25 cm. Ausência de eco retorna 999 cm e não dá acréscimo.
4. Depois do mínimo, a IA recente pode manter o mesmo verde quando prioriza a via atual e não há pedido de pedestre.
5. O limite absoluto é 14 s desde o início do verde. Mensagens novas nunca reiniciam o relógio.
6. Limite atingido, pedestre pendente, IA expirada/ausente, E ou prioridade da outra via encerram o verde após o mínimo, com amarelo de 2 s e todas vermelhas por 0,8 s.
7. Sem pedestre liberado, atende-se a via reservada. Mensagens novas não desfazem uma transição já iniciada.

As temporizações são verificadas no laço do microcontrolador; a precisão física depende do processamento, medição do sensor e saída serial. Não são garantias de temporização de um controlador de trânsito real.

## Pedestres preservam a ordem

O botão registra um pedido pendente. Depois do mínimo e das transições, o pedestre recebe 5 s de verde, com os carros vermelhos. Há novo intervalo de todas vermelhas antes do retorno aos carros.

Exemplo: **A → amarelo → todas vermelhas → pedestre → todas vermelhas → B**. O pedido e a travessia não mudam a via reservada. Não há duas travessias consecutivas sem ao menos um verde de carros. Cliques durante uma travessia ou quando já existe pedido pendente são ignorados; um novo pedido após a travessia pode aguardar o verde seguinte.

## Diagnóstico

| Prefixo | Informação |
|---|---|
| `[FASE]` | Entrada em verde, amarelo, vermelho geral ou travessia |
| `[STATUS]` | A cada 2 s: fase, tempo em ms, IA, pedido e próxima via |
| `[EXTENSAO]` | Início da extensão, uma vez por atendimento |
| `[DECISAO]` | Motivo do encerramento do verde |
| `[IA]` | Mudança/retomada da prioridade ou expiração |
| `[BOTAO]` / `[PEDESTRE]` | Pedido e preservação da ordem |

Mensagens A/B/E repetidas renovam a validade, mas não repetem o evento de prioridade a cada envio. Com a IA funcionando, use `--monitor-arduino`: o Python lê as mensagens e acrescenta `[ARDUINO]` no terminal.

## Roteiro de teste físico

- Enviar A continuamente: A pode estender até 14 s, mas B deve ser atendida depois; repetir com B.
- Enviar E ou suspender os envios: confirmar alternância e respeito ao mínimo.
- Interromper a comunicação durante extensão: confirmar início do amarelo após expirar a prioridade.
- Pressionar o botão antes do mínimo e durante extensão: conferir espera e transições.
- Enviar A durante a travessia que sucedeu A: o próximo verde de carros ainda deve ser B.
- Solicitar novamente após travessia: um verde de carros deve ocorrer antes da nova travessia.
- Conferir que verdes de carros não coincidem entre si nem com verde de pedestre.

O teste individual de LEDs de aproximadamente 4,8 s na inicialização é uma rotina separada. Avalie as regras acima depois de seu término. A simulação local não substitui compilação/carga pela IDE nem esses testes físicos.
