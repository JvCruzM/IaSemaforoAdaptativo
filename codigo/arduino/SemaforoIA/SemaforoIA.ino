  const byte LED_A_R = 2;
  const byte LED_A_Y = 3;
  const byte LED_A_G = 4;

  const byte LED_B_R = 5;
  const byte LED_B_Y = 6;
  const byte LED_B_G = 7;

  const byte LED_PED_R = 8;
  const byte LED_PED_G = 9;

  const byte POT_VERDE = A0;
  const byte BOTAO_PED = A1;

  // ==================================================
  // CONFIGURACOES DE TEMPO
  // ==================================================

  const unsigned long VERDE_MIN_MS = 5000UL;
  const unsigned long VERDE_BASE_MAX_MS = 9000UL;
  const unsigned long VERDE_MAX_MS = 14000UL;

  const unsigned long AMARELO_MS = 2000UL;
  const unsigned long VERMELHO_GERAL_MS = 800UL;
  const unsigned long PED_VERDE_MS = 5000UL;

  const unsigned long VALIDADE_IA_MS = 3000UL;
  const unsigned long STATUS_MS = 2000UL;
  const unsigned long DEBOUNCE_MS = 180UL;

  // ==================================================
  // ESTADOS DO SEMAFORO
  // ==================================================

  enum Fase {
    TODAS_VERMELHAS,
    VIA_A_VERDE,
    VIA_A_AMARELO,
    VIA_B_VERDE,
    VIA_B_AMARELO,
    PEDESTRE_VERDE
  };

  Fase fase = TODAS_VERMELHAS;

  // ==================================================
  // VARIAVEIS DE CONTROLE
  // ==================================================

  unsigned long faseDesde = 0;
  unsigned long faseDuracao = VERMELHO_GERAL_MS;

  unsigned long ultimaMensagemIA = 0;
  unsigned long ultimoEventoBotao = 0;
  unsigned long ultimoStatus = 0;

  char prioridadeIA = 'E';
  char proximaVia = 'A';

  bool recebeuIA = false;
  bool iniciouAtendimento = false;
  bool extensaoInformada = false;
  bool iaEstavaValida = false;

  bool pedidoPedestre = false;
  bool travessiaBloqueada = false;
  bool botaoAnterior = HIGH;

  // ==================================================
  // VALIDADE DA INFORMACAO DA IA
  // ==================================================

  bool iaRecente() {
    return recebeuIA &&
           (millis() - ultimaMensagemIA <= VALIDADE_IA_MS);
  }

  // ==================================================
  // COLOCA TODOS OS SEMAFOROS NO VERMELHO
  // ==================================================

  void todasVermelhas() {
    digitalWrite(LED_A_G, LOW);
    digitalWrite(LED_A_Y, LOW);

    digitalWrite(LED_B_G, LOW);
    digitalWrite(LED_B_Y, LOW);

    digitalWrite(LED_PED_G, LOW);

    digitalWrite(LED_A_R, HIGH);
    digitalWrite(LED_B_R, HIGH);
    digitalWrite(LED_PED_R, HIGH);
  }

  // ==================================================
  // CALCULA O TEMPO BASE DE VERDE
  // ==================================================

  unsigned long calcularVerdeMs() {
    // O potenciometro define o tempo minimo de verde.
    // Nao existe mais dependencia dos ultrassonicos.

    return (unsigned long)map(
      analogRead(POT_VERDE),
      0,
      1023,
      VERDE_MIN_MS,
      VERDE_BASE_MAX_MS
    );
  }

  // ==================================================
  // INICIA O VERDE DE UMA VIA
  // ==================================================

  void iniciarVerde(char via) {
    const unsigned long minimo = calcularVerdeMs();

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

    // Garante alternancia obrigatoria entre as vias.
    proximaVia = (via == 'A') ? 'B' : 'A';

    iniciouAtendimento = true;

    // Permite uma nova travessia de pedestres.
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

  // ==================================================
  // DECIDE QUANDO ENCERRAR O VERDE
  // ==================================================

  bool deveEncerrarVerde(char via) {
    const unsigned long decorrido = millis() - faseDesde;

    // Nunca ultrapassa o limite maximo de verde.
    if (decorrido >= VERDE_MAX_MS) {
      return true;
    }

    // Garante o tempo minimo definido pelo potenciometro.
    if (decorrido < faseDuracao) {
      return false;
    }

    // Apos o minimo, encerra o verde quando:
    // - Existe pedido de pedestre;
    // - A IA esta desconectada ou expirada;
    // - A IA nao prioriza a via atual.

    return pedidoPedestre ||
           !iaRecente() ||
           prioridadeIA != via;
  }

  // ==================================================
  // DIAGNOSTICO DO FIM DO VERDE
  // ==================================================

  void informarFimVerde(char via) {
    Serial.print(F("[DECISAO] Fim do verde "));
    Serial.print(via);
    Serial.print(F(" | motivo: "));

    if (millis() - faseDesde >= VERDE_MAX_MS) {
      Serial.print(F("limite de 14 s"));
    } else if (pedidoPedestre) {
      Serial.print(F("pedido de pedestre"));
    } else if (!iaRecente()) {
      Serial.print(F("IA ausente/expirada"));
    } else if (prioridadeIA == 'E') {
      Serial.print(F("equilibrio"));
    } else {
      Serial.print(F("IA prioriza outra via"));
    }

    Serial.print(F(" | proxima via: "));
    Serial.println(proximaVia);
  }

  // ==================================================
  // INICIA O AMARELO
  // ==================================================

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

  // ==================================================
  // INTERVALO DE SEGURANCA
  // ==================================================

  void iniciarIntervaloSeguro() {
    todasVermelhas();

    fase = TODAS_VERMELHAS;
    faseDesde = millis();
    faseDuracao = VERMELHO_GERAL_MS;

    Serial.println(F("[FASE] TODAS VERMELHAS"));
  }

  // ==================================================
  // TRAVESSIA DE PEDESTRES
  // ==================================================

  void iniciarTravessia() {
    todasVermelhas();

    digitalWrite(LED_PED_R, LOW);
    digitalWrite(LED_PED_G, HIGH);

    fase = PEDESTRE_VERDE;

    // Impede duas travessias consecutivas.
    travessiaBloqueada = true;

    faseDesde = millis();
    faseDuracao = PED_VERDE_MS;

    Serial.println(
      F("[FASE] PEDESTRE VERDE - travessia liberada")
    );

    Serial.print(
      F("[PEDESTRE] Ordem preservada; depois atende via ")
    );

    Serial.println(proximaVia);
  }

  // ==================================================
  // COMUNICACAO SERIAL COM A IA
  // ==================================================

  void lerSerialIA() {
    while (Serial.available() > 0) {
      const char comando = Serial.read();

      if (comando == 'A' ||
          comando == 'B' ||
          comando == 'E') {

        const bool mudou =
          !iaRecente() || prioridadeIA != comando;

        prioridadeIA = comando;
        ultimaMensagemIA = millis();
        recebeuIA = true;

        if (mudou) {
          Serial.print(
            F("[IA] Prioridade recebida/retomada: ")
          );

          Serial.println(comando);
        }
      }
    }
  }

  // ==================================================
  // REGISTRA PEDIDO DE PEDESTRE
  // ==================================================

  void registrarPedidoPedestre() {
    // Ignora novos pedidos durante uma travessia
    // ou quando ja existe um pedido pendente.

    if (pedidoPedestre || fase == PEDESTRE_VERDE) {
      return;
    }

    pedidoPedestre = true;

    Serial.println(
      F("[BOTAO] Pedido registrado; aguardando fase segura")
    );
  }

  // ==================================================
  // LEITURA DO BOTAO
  // ==================================================

  void lerSolicitacoesPedestre() {
    const bool botaoAgora = digitalRead(BOTAO_PED);

    if (botaoAnterior == HIGH &&
        botaoAgora == LOW &&
        millis() - ultimoEventoBotao >= DEBOUNCE_MS) {

      ultimoEventoBotao = millis();

      registrarPedidoPedestre();
    }

    botaoAnterior = botaoAgora;
  }

  // ==================================================
  // ESCOLHE A PROXIMA FASE
  // ==================================================

  void escolherProximaFase() {
    // Pedestres possuem prioridade em uma fase segura.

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

    // A IA pode escolher a primeira via atendida.
    // Depois disso, a alternancia e obrigatoria.

    if (!iniciouAtendimento &&
        iaRecente() &&
        (prioridadeIA == 'A' || prioridadeIA == 'B')) {

      proximaVia = prioridadeIA;
    }

    iniciarVerde(proximaVia);
  }

  // ==================================================
  // DIAGNOSTICO PERIODICO
  // ==================================================

  void informarStatus() {
    const bool valida = iaRecente();

    if (iaEstavaValida && !valida) {
      Serial.println(
        F("[IA] Expirou: sem renovacao ha mais de 3 s")
      );
    }

    iaEstavaValida = valida;

    if (millis() - ultimoStatus < STATUS_MS) {
      return;
    }

    ultimoStatus = millis();

    Serial.print(F("[STATUS] "));

    switch (fase) {
      case TODAS_VERMELHAS:
        Serial.print(F("VERMELHO GERAL"));
        break;

      case VIA_A_VERDE:
        Serial.print(F("A VERDE"));
        break;

      case VIA_B_VERDE:
        Serial.print(F("B VERDE"));
        break;

      case VIA_A_AMARELO:
        Serial.print(F("A AMARELO"));
        break;

      case VIA_B_AMARELO:
        Serial.print(F("B AMARELO"));
        break;

      case PEDESTRE_VERDE:
        Serial.print(F("PEDESTRE"));
        break;
    }

    Serial.print(F(" | decorrido_ms="));
    Serial.print(millis() - faseDesde);

    Serial.print(F(" | IA="));

    if (valida) {
      Serial.print(prioridadeIA);
    } else {
      Serial.print(F("SEM SINAL"));
    }

    Serial.print(F(" | ped="));

    Serial.print(
      pedidoPedestre ? F("PENDENTE") : F("NAO")
    );

    Serial.print(F(" | proxima="));
    Serial.println(proximaVia);
  }

  // ==================================================
  // TESTE INICIAL DOS LEDS
  // ==================================================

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

  // ==================================================
  // CONFIGURACAO INICIAL
  // ==================================================

  void setup() {
    pinMode(LED_A_R, OUTPUT);
    pinMode(LED_A_Y, OUTPUT);
    pinMode(LED_A_G, OUTPUT);

    pinMode(LED_B_R, OUTPUT);
    pinMode(LED_B_Y, OUTPUT);
    pinMode(LED_B_G, OUTPUT);

    pinMode(LED_PED_R, OUTPUT);
    pinMode(LED_PED_G, OUTPUT);

    pinMode(POT_VERDE, INPUT);
    pinMode(BOTAO_PED, INPUT_PULLUP);

    Serial.begin(9600);

    Serial.println(
      F("[INICIO] Semaforo Adaptativo IA V8.0")
    );

    Serial.println(
      F("[INICIO] Aguardando comandos A, B ou E")
    );

    testeInicialDosLeds();

    fase = TODAS_VERMELHAS;
    faseDesde = millis();
    faseDuracao = VERMELHO_GERAL_MS;
  }

  // ==================================================
  // LOOP PRINCIPAL
  // ==================================================

  void loop() {
    lerSerialIA();
    lerSolicitacoesPedestre();
    informarStatus();

    // Tratamento especial das fases verdes.
    if (fase == VIA_A_VERDE || fase == VIA_B_VERDE) {
      const char via =
        (fase == VIA_A_VERDE) ? 'A' : 'B';

      if (deveEncerrarVerde(via)) {
        informarFimVerde(via);
        iniciarAmarelo(via);

      } else if (!extensaoInformada &&
                 millis() - faseDesde >= faseDuracao) {

        extensaoInformada = true;

        Serial.print(F("[EXTENSAO] Via "));
        Serial.print(via);

        Serial.println(
          F(" segue verde por prioridade da IA; limite total 14 s")
        );
      }

      return;
    }

    // Aguarda o tempo das demais fases.
    if (millis() - faseDesde < faseDuracao) {
      return;
    }

    switch (fase) {
      case TODAS_VERMELHAS:
        escolherProximaFase();
        break;

      case VIA_A_AMARELO:
      case VIA_B_AMARELO:
      case PEDESTRE_VERDE:
        iniciarIntervaloSeguro();
        break;

      default:
        iniciarIntervaloSeguro();
        break;
    }
  }
