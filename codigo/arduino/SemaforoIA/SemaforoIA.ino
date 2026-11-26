const byte LED_A_R = 2;
const byte LED_A_Y = 3;
const byte LED_A_G = 4;

const byte LED_B_R = 5;
const byte LED_B_Y = 6;
const byte LED_B_G = 7;

const byte LED_PED_R = 8;
const byte LED_PED_G = 9;

const byte TRIG_A = 10;
const byte ECHO_A = 11;
const byte TRIG_B = 12;
const byte ECHO_B = 13;

const byte POT_VERDE = A0;
const byte BOTAO_PED = A1;

// Configuracoes de tempo
const unsigned long AMARELO_MS = 2000;
const unsigned long VERMELHO_GERAL_MS = 800;
const unsigned long PED_VERDE_MS = 5000;
// Python envia a cada 1 s. A prioridade expira apos 3 s sem mensagem valida.
const unsigned long VALIDADE_IA_MS = 3000UL;
const unsigned long VERDE_MAX_MS = 14000UL;
const unsigned long STATUS_MS = 2000UL;

const float DISTANCIA_PRIORIDADE_CM = 25.0;

// Estados do semaforo
enum Fase {
  TODAS_VERMELHAS,
  VIA_A_VERDE,
  VIA_A_AMARELO,
  VIA_B_VERDE,
  VIA_B_AMARELO,
  PEDESTRE_VERDE
};

Fase fase = TODAS_VERMELHAS;

unsigned long faseDesde = 0;
unsigned long faseDuracao = VERMELHO_GERAL_MS;
unsigned long ultimaMensagemIA = 0;
unsigned long ultimoEventoBotao = 0;
unsigned long ultimoStatus = 0;
bool extensaoInformada = false;
bool iaEstavaValida = false;

char prioridadeIA = 'E';
char ultimaViaAtendida = 'B';
char proximaVia = 'A';
bool iniciouAtendimento = false;

bool recebeuIA = false;
bool pedidoPedestre = false;
bool travessiaBloqueada = false;
bool botaoAnterior = HIGH;


// Verifica se a informacao da IA ainda e valida
bool iaRecente() {
  return recebeuIA &&
         (millis() - ultimaMensagemIA <= VALIDADE_IA_MS);
}


// Mede a distancia utilizando o sensor ultrassonico
float medirDistanciaCm(byte trig, byte echo) {
  digitalWrite(trig, LOW);
  delayMicroseconds(2);

  digitalWrite(trig, HIGH);
  delayMicroseconds(10);

  digitalWrite(trig, LOW);

  const unsigned long duracao = pulseIn(echo, HIGH, 25000UL);

  if (duracao == 0) return 999.0;

  return duracao / 58.0;
}


// Coloca todos os semaforos no vermelho
void todasVermelhas() {
  digitalWrite(LED_A_R, HIGH);
  digitalWrite(LED_A_Y, LOW);
  digitalWrite(LED_A_G, LOW);

  digitalWrite(LED_B_R, HIGH);
  digitalWrite(LED_B_Y, LOW);
  digitalWrite(LED_B_G, LOW);

  digitalWrite(LED_PED_R, HIGH);
  digitalWrite(LED_PED_G, LOW);
}


// Calcula o atendimento minimo: potenciometro + sensor, fixado no inicio.
unsigned long calcularVerdeMs(char via) {
  long tempo = map(
    analogRead(POT_VERDE),
    0, 1023,
    5000, 9000
  );

  const float distancia = (via == 'A')
    ? medirDistanciaCm(TRIG_A, ECHO_A)
    : medirDistanciaCm(TRIG_B, ECHO_B);

  // Acrescimo por deteccao de veiculo
  if (distancia < DISTANCIA_PRIORIDADE_CM) {
    tempo += 2500;
  }

  if (tempo > (long)VERDE_MAX_MS) {
    tempo = VERDE_MAX_MS;
  }

  return (unsigned long)tempo;
}


// Inicia o verde de uma via
void iniciarVerde(char via) {
  // Mede o sensor ainda com todas as vias vermelhas.
  const unsigned long minimo = calcularVerdeMs(via);
  todasVermelhas();

  if (via == 'A') {
    digitalWrite(LED_A_R, LOW);
    digitalWrite(LED_A_G, HIGH);

    fase = VIA_A_VERDE;
  } else {
    digitalWrite(LED_B_R, LOW);
    digitalWrite(LED_B_G, HIGH);

    fase = VIA_B_VERDE;
  }

  ultimaViaAtendida = via;
  // Reserva a outra via. Mensagens e pedestres nao mudam essa reserva.
  proximaVia = via == 'A' ? 'B' : 'A';
  iniciouAtendimento = true;

  // Libera uma nova travessia apos o verde dos carros
  travessiaBloqueada = false;

  faseDesde = millis();
  faseDuracao = minimo;
  extensaoInformada = false;

  Serial.print(F("[FASE] VIA "));
  Serial.print(via);
  Serial.print(F(" VERDE - minimo: "));
  Serial.print(faseDuracao);
  Serial.println(F(" ms; limite total: 14000 ms"));
}


// Mensagens renovam a prioridade, nunca o relogio do verde.
bool deveEncerrarVerde(char via) {
  const unsigned long decorrido = millis() - faseDesde;
  if (decorrido >= VERDE_MAX_MS) return true;
  if (decorrido < faseDuracao) return false;
  // Pedestre encerra a extensao assim que o atendimento minimo termina.
  return pedidoPedestre || !iaRecente() || prioridadeIA != via;
}


// Uma mensagem por evento; nao altera a decisao nem os temporizadores.
void informarFimVerde(char via) {
  Serial.print(F("[DECISAO] Fim do verde "));
  Serial.print(via);
  Serial.print(F(" | motivo: "));
  if (millis() - faseDesde >= VERDE_MAX_MS) Serial.print(F("limite de 14 s"));
  else if (pedidoPedestre) Serial.print(F("pedido de pedestre"));
  else if (!iaRecente()) Serial.print(F("IA ausente/expirada"));
  else if (prioridadeIA == 'E') Serial.print(F("equilibrio"));
  else Serial.print(F("IA prioriza outra via"));
  Serial.print(F(" | proxima via: "));
  Serial.println(proximaVia);
}


void informarStatus() {
  const bool valida = iaRecente();
  if (iaEstavaValida && !valida) {
    Serial.println(F("[IA] Expirou: sem renovacao ha mais de 3 s"));
  }
  iaEstavaValida = valida;
  if (millis() - ultimoStatus < STATUS_MS) return;
  ultimoStatus = millis();
  Serial.print(F("[STATUS] "));
  switch (fase) {
    case TODAS_VERMELHAS: Serial.print(F("VERMELHO GERAL")); break;
    case VIA_A_VERDE: Serial.print(F("A VERDE")); break;
    case VIA_B_VERDE: Serial.print(F("B VERDE")); break;
    case VIA_A_AMARELO: Serial.print(F("A AMARELO")); break;
    case VIA_B_AMARELO: Serial.print(F("B AMARELO")); break;
    case PEDESTRE_VERDE: Serial.print(F("PEDESTRE")); break;
  }
  Serial.print(F(" | decorrido_ms="));
  Serial.print(millis() - faseDesde);
  Serial.print(F(" | IA="));
  if (valida) Serial.print(prioridadeIA);
  else Serial.print(F("SEM SINAL"));
  Serial.print(F(" | ped="));
  Serial.print(pedidoPedestre ? F("PENDENTE") : F("NAO"));
  Serial.print(F(" | proxima="));
  Serial.println(proximaVia);
}


// Inicia o amarelo de uma via
void iniciarAmarelo(char via) {
  todasVermelhas();

  if (via == 'A') {
    digitalWrite(LED_A_R, LOW);
    digitalWrite(LED_A_Y, HIGH);

    fase = VIA_A_AMARELO;
  } else {
    digitalWrite(LED_B_R, LOW);
    digitalWrite(LED_B_Y, HIGH);

    fase = VIA_B_AMARELO;
  }

  faseDesde = millis();
  faseDuracao = AMARELO_MS;

  Serial.print(F("[FASE] VIA "));
  Serial.print(via);
  Serial.println(F(" AMARELO"));
}


// Intervalo de seguranca entre as fases
void iniciarIntervaloSeguro() {
  todasVermelhas();

  fase = TODAS_VERMELHAS;
  faseDesde = millis();
  faseDuracao = VERMELHO_GERAL_MS;

  Serial.println(F("[FASE] TODAS VERMELHAS"));
}


// Libera a travessia de pedestres
void iniciarTravessia() {
  todasVermelhas();

  digitalWrite(LED_PED_R, LOW);
  digitalWrite(LED_PED_G, HIGH);

  fase = PEDESTRE_VERDE;

  // Impede duas travessias consecutivas
  travessiaBloqueada = true;

  faseDesde = millis();
  faseDuracao = PED_VERDE_MS;

  Serial.println(
    F("[FASE] PEDESTRE VERDE - travessia liberada")
  );
  Serial.print(F("[PEDESTRE] Ordem preservada; depois atende via "));
  Serial.println(proximaVia);
}


// Recebe os comandos enviados pela IA
void lerSerialIA() {
  while (Serial.available() > 0) {
    const char comando = Serial.read();

    if (comando == 'A' ||
        comando == 'B' ||
        comando == 'E') {

      const bool mudou = !iaRecente() || prioridadeIA != comando;
      prioridadeIA = comando;
      ultimaMensagemIA = millis();
      recebeuIA = true;

      if (mudou) {
        Serial.print(F("[IA] Prioridade recebida/retomada: "));
        Serial.println(comando);
      }
    }
  }
}


// Registra uma solicitacao feita pelo botao
void registrarPedidoPedestre() {
  // Ignora cliques enquanto existe um pedido pendente
  // ou uma travessia esta acontecendo
  if (pedidoPedestre || fase == PEDESTRE_VERDE) {
    return;
  }

  pedidoPedestre = true;

  Serial.println(
    F("[BOTAO] Pedido registrado; aguardando fase segura")
  );
}


// Verifica exclusivamente o botao de pedestres
void lerSolicitacoesPedestre() {
  const bool botaoAgora = digitalRead(BOTAO_PED);

  // Detecta o momento em que o botao e pressionado
  // com protecao contra cliques repetidos
  if (botaoAnterior == HIGH &&
      botaoAgora == LOW &&
      millis() - ultimoEventoBotao >= 180) {

    ultimoEventoBotao = millis();

    registrarPedidoPedestre();
  }

  botaoAnterior = botaoAgora;
}


// Decide qual sera a proxima fase
void escolherProximaFase() {
  // Pedestre tem prioridade quando a travessia esta liberada
  if (pedidoPedestre && !travessiaBloqueada) {
    pedidoPedestre = false;

    iniciarTravessia();
    return;
  }

  if (pedidoPedestre) {
    Serial.println(
      F("[PEDESTRE] Pedido mantido; antes passa um verde de carros")
    );
  }

  // A IA escolhe a primeira via; depois a ordem alterna obrigatoriamente.
  // Sua prioridade passa a atuar na extensao do verde, nao repetindo fases.
  if (!iniciouAtendimento && iaRecente() &&
      (prioridadeIA == 'A' || prioridadeIA == 'B')) {
    proximaVia = prioridadeIA;
  }
  iniciarVerde(proximaVia);
}


// Teste inicial dos oito LEDs
void testeInicialDosLeds() {
  Serial.println(
    F("[TESTE] 3 vermelhos acesos por 2 segundos")
  );

  todasVermelhas();
  delay(2000);

  const byte leds[] = {
    LED_A_R,
    LED_A_Y,
    LED_A_G,
    LED_B_R,
    LED_B_Y,
    LED_B_G,
    LED_PED_R,
    LED_PED_G
  };

  Serial.println(
    F("[TESTE] Acendendo os 8 LEDs, um por vez")
  );

  for (byte i = 0; i < 8; i++) {

    for (byte j = 0; j < 8; j++) {
      digitalWrite(leds[j], LOW);
    }

    digitalWrite(leds[i], HIGH);

    Serial.print(F("[TESTE] LED no pino D"));
    Serial.println(leds[i]);

    delay(350);
  }

  todasVermelhas();

  Serial.println(
    F("[TESTE] Fim. Iniciando semaforo.")
  );
}


// Configuracao inicial do Arduino
void setup() {
  pinMode(LED_A_R, OUTPUT);
  pinMode(LED_A_Y, OUTPUT);
  pinMode(LED_A_G, OUTPUT);

  pinMode(LED_B_R, OUTPUT);
  pinMode(LED_B_Y, OUTPUT);
  pinMode(LED_B_G, OUTPUT);

  pinMode(LED_PED_R, OUTPUT);
  pinMode(LED_PED_G, OUTPUT);

  pinMode(TRIG_A, OUTPUT);
  pinMode(ECHO_A, INPUT);

  pinMode(TRIG_B, OUTPUT);
  pinMode(ECHO_B, INPUT);

  pinMode(BOTAO_PED, INPUT_PULLUP);

  Serial.begin(9600);

  Serial.println(
    F("[INICIO] Semaforo IA V7.1 - diagnostico serial a 9600 baud")
  );

  testeInicialDosLeds();

  fase = TODAS_VERMELHAS;
  faseDesde = millis();
  faseDuracao = VERMELHO_GERAL_MS;
}


// Loop principal
void loop() {
  lerSerialIA();
  lerSolicitacoesPedestre();
  informarStatus();

  // Verde tem minimo e extensao; amarelo e travessia nao sao interrompidos.
  if (fase == VIA_A_VERDE || fase == VIA_B_VERDE) {
    const char via = fase == VIA_A_VERDE ? 'A' : 'B';
    if (deveEncerrarVerde(via)) {
      informarFimVerde(via);
      iniciarAmarelo(via);
    } else if (!extensaoInformada && millis() - faseDesde >= faseDuracao) {
      extensaoInformada = true;
      Serial.print(F("[EXTENSAO] Via "));
      Serial.print(via);
      Serial.println(F(" segue verde por prioridade da IA; limite total 14 s"));
    }
    return;
  }

  if (millis() - faseDesde < faseDuracao) {
    return;
  }

  switch (fase) {

    case TODAS_VERMELHAS:
      escolherProximaFase();
      break;

    case VIA_A_AMARELO:
      iniciarIntervaloSeguro();
      break;

    case VIA_B_AMARELO:
      iniciarIntervaloSeguro();
      break;

    case PEDESTRE_VERDE:
      iniciarIntervaloSeguro();
      break;
  }
}
