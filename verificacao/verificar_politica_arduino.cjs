const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const root = path.resolve(__dirname, "..");
const source = fs.readFileSync(
  path.join(root, "codigo/arduino/SemaforoIA/SemaforoIA.ino"),
  "utf8",
);
// Executa corpos das funcoes do sketch com entradas/saidas simuladas.
// Nao substitui compilacao C++ nem teste eletrico na placa.
function extract(name) {
  const pos = source.indexOf(` ${name}(`);
  assert.ok(pos >= 0, name);
  const start = source.indexOf("{", pos);
  let depth = 1,
    end = start + 1;
  while (depth && end < source.length) {
    if (source[end] === "{") depth++;
    if (source[end] === "}") depth--;
    end++;
  }
  assert.equal(depth, 0);
  return source
    .slice(start + 1, end - 1)
    .replace(/const (?:unsigned long|char|bool) /g, "const ")
    .replace(/\b(?:unsigned long|char|bool) /g, "let ");
}
const cfg = JSON.parse(
  fs.readFileSync(path.join(root, "codigo/config.json"), "utf8"),
);
assert.equal(cfg.intervalo_envio_s, 1);
function scenario(minimum = 5000) {
  const c = vm.createContext({
    agora: 10000,
    minimo: minimum,
    pins: {},
    historico: [],
    fila: [],
    recebeuIA: false,
    ultimaMensagemIA: 0,
    prioridadeIA: "E",
    ultimaViaAtendida: "B",
    proximaVia: "A",
    iniciouAtendimento: false,
    pedidoPedestre: false,
    travessiaBloqueada: false,
    fase: 0,
    faseDesde: 9200,
    faseDuracao: 800,
    HIGH: 1,
    LOW: 0,
    F: (x) => x,
    ultimoStatus: 0,
    extensaoInformada: false,
    iaEstavaValida: false,
    logs: [],
    linha: "",
  });
  const constants = source.matchAll(
    /const (?:unsigned long|byte) (\w+) = (\d+)(?:UL)?;/g,
  );
  for (const m of constants) c[m[1]] = Number(m[2]);
  const names = [
    "TODAS_VERMELHAS",
    "VIA_A_VERDE",
    "VIA_A_AMARELO",
    "VIA_B_VERDE",
    "VIA_B_AMARELO",
    "PEDESTRE_VERDE",
  ];
  names.forEach((n, i) => (c[n] = i));
  vm.runInContext(
    `
    function millis(){return agora;}
    function digitalWrite(pin,value){pins[pin]=value;}
    function calcularVerdeMs(){return minimo;}
    function lerSolicitacoesPedestre(){}
    const Serial={available:()=>fila.length,read:()=>fila.shift(),
      print:x=>{linha+=String(x);},println:x=>{logs.push(linha+String(x));linha='';}};
  `,
    c,
  );
  const functions = {
    iaRecente: "",
    todasVermelhas: "",
    iniciarVerde: "via",
    deveEncerrarVerde: "via",
    iniciarAmarelo: "via",
    iniciarIntervaloSeguro: "",
    iniciarTravessia: "",
    lerSerialIA: "",
    registrarPedidoPedestre: "",
    escolherProximaFase: "",
    informarStatus: "",
    informarFimVerde: "via",
    loop: "",
  };
  for (const [name, args] of Object.entries(functions)) {
    const record = [
      "iniciarVerde",
      "iniciarAmarelo",
      "iniciarTravessia",
      "iniciarIntervaloSeguro",
    ].includes(name)
      ? `historico.push({fase,tempo:agora,proximaVia});`
      : "";
    vm.runInContext(`function ${name}(${args}){${extract(name)} ${record}}`, c);
  }
  return c;
}
function tick(c, t, cmd) {
  c.agora = t;
  if (cmd) c.fila.push(...cmd);
  vm.runInContext("loop()", c);
  const p = c.pins;
  assert.ok(!(p[4] && p[7]), "duas vias verdes");
  assert.ok(!(p[9] && (p[4] || p[7] || p[3] || p[6])), "conflito com pedestre");
}
function request(c) {
  vm.runInContext("registrarPedidoPedestre()", c);
}
// Prioridade persistente: nunca repete a via; verde nao passa de 14 s.
for (const via of ["A", "B"])
  for (const minimum of [5000, 9000, 11500]) {
    const c = scenario(minimum);
    for (let t = 10000; t <= 190000; t += 100)
      tick(c, t, t % 1000 === 0 ? via + "\n" : undefined);
    const greens = c.historico.filter((x) => [1, 3].includes(x.fase));
    assert.equal(greens[0].fase, via === "A" ? 1 : 3);
    for (let i = 1; i < greens.length; i++)
      assert.notEqual(greens[i].fase, greens[i - 1].fase);
    for (let i = 0; i < c.historico.length - 1; i++) {
      const a = c.historico[i],
        b = c.historico[i + 1];
      if ([1, 3].includes(a.fase)) {
        assert.equal(b.fase, a.fase + 1);
        assert.equal(
          b.tempo - a.tempo,
          a.fase === (via === "A" ? 1 : 3) ? 14000 : minimum,
        );
      }
    }
  }
// Pedestre durante o minimo nao reinicia relogio e nao antecipa amarelo.
const c = scenario();
tick(c, 10000, "A");
request(c);
tick(c, 12000, "A");
assert.equal(c.fase, 1);
assert.equal(c.faseDesde, 10000);
tick(c, 14999, "A");
assert.equal(c.fase, 1);
tick(c, 15000, "A");
assert.equal(c.fase, 2);
// Mudancas na IA durante amarelo/vermelho/travessia nao mudam a via reservada.
tick(c, 16000, "A");
assert.equal(c.fase, 2);
tick(c, 17000, "A");
assert.equal(c.fase, 0);
tick(c, 17800, "A");
assert.equal(c.fase, 5);
assert.equal(c.proximaVia, "B");
request(c);
assert.equal(c.pedidoPedestre, false);
tick(c, 22800, "A");
assert.equal(c.fase, 0);
request(c);
tick(c, 23600, "A");
assert.equal(c.fase, 3);
assert.equal(c.pedidoPedestre, true);
tick(c, 28600, "A");
assert.equal(c.fase, 4);
tick(c, 30600, "A");
tick(c, 31400, "A");
assert.equal(c.fase, 5);
assert.equal(c.proximaVia, "A");
tick(c, 36400, "B");
tick(c, 37200, "B");
assert.equal(c.fase, 1);
// Pedido durante extensao inicia amarelo sem reiniciar atendimento.
const d = scenario();
tick(d, 10000, "A");
tick(d, 15000, "A");
assert.equal(d.fase, 1);
request(d);
tick(d, 16000, "A");
assert.equal(d.fase, 2);
// E, outra prioridade ou expiracao encerram extensao; minimo e preservado.
for (const cmd of ["E", "B"]) {
  const e = scenario();
  tick(e, 10000, "A");
  tick(e, 12000, cmd);
  assert.equal(e.fase, 1);
  tick(e, 15000, cmd);
  assert.equal(e.fase, 2);
}
const e = scenario();
tick(e, 10000, "A");
tick(e, 15000, "A");
tick(e, 18000);
assert.equal(e.fase, 1);
tick(e, 18001, "x\n");
assert.equal(e.fase, 2); // lixo nao renova validade
// Sem IA, inicia em A e alterna.
const f = scenario();
tick(f, 10000);
tick(f, 15000);
tick(f, 17000);
tick(f, 17800);
assert.equal(f.fase, 3);
const g = scenario();
for (let t = 10000; t <= 24000; t += 100)
  tick(g, t, t % 1000 === 0 ? "A" : undefined);
assert.equal(g.logs.filter((x) => x.startsWith("[EXTENSAO]")).length, 1);
assert.equal(g.logs.filter((x) => x.startsWith("[IA] Prioridade")).length, 1);
assert.equal(g.logs.filter((x) => x.startsWith("[STATUS]")).length, 8);
assert.ok(g.logs.some((x) => x.includes("motivo: limite de 14 s")));
assert.ok(d.logs.some((x) => x.includes("motivo: pedido de pedestre")));
assert.ok(e.logs.some((x) => x.includes("[IA] Expirou")));
assert.ok(
  c.logs.some((x) => x.includes("Ordem preservada; depois atende via B")),
);
console.log(
  "OK: politica V7 preservada; logs de extensao, limite, expiracao, pedestre e status sem repeticao excessiva.",
);
