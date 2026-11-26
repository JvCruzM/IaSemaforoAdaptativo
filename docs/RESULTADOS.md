# Resultados e reprodução

Conferência realizada em 26/11/2026, usando o CSV revisado e o modelo já salvo, **sem retreiná-lo**. Os índices de validação/teste foram reproduzidos com as mesmas duas divisões estratificadas de `treinar_modelo.py`, usando semente 42.

## Base e divisão

142 linhas válidas; A=47, B=46, E=49; uma sessão, `dia01`. Treino=99, validação=21, teste=22. A configuração visual do pacote salvo corresponde ao `config.json` verificado.

## Teste do classificador

| Métrica | Resultado |
|---|---:|
| Acurácia na validação | 100% (21/21) |
| Acurácia no teste | 100% (22/22) |
| F1 macro no teste | 1,00 |

| Classe real / prevista | A | B | E |
|---|---:|---:|---:|
| A | 7 | 0 | 0 |
| B | 0 | 7 | 0 |
| E | 0 | 0 | 8 |

Precisão, recall e F1 de cada classe são 1,00 nesse conjunto. Acurácia é a fração total de acertos; precisão mede acertos entre as previsões de uma classe; recall mede quantos exemplos reais dessa classe foram encontrados; F1 combina precisão e recall.

![Árvore de decisão salva](../resultados/arvore_decisao.png)

## Interpretação

A árvore aprendeu a separação definida pelos rótulos, com base na diferença das contagens. Os 22 casos não representam uma avaliação ampla de condições reais. Como a base tem uma sessão e a divisão é por linhas, cenas semelhantes podem aparecer em conjuntos diferentes. Portanto, 100% não comprova generalização, precisão da câmera ou eficiência do semáforo.

Próximas avaliações: coletar outras sessões e iluminações, separar por cena/sessão, comparar contagens com conferência manual e medir a resposta física e o tempo de espera. Nenhuma redução percentual de espera foi demonstrada nesta versão.

## Reproduzir

Instale as dependências e execute `treinar_modelo.py` dentro de `codigo`, usando o ambiente virtual. A execução imprime relatórios, treina um novo modelo e sobrescreve o pacote/gráficos. Preserve os arquivos existentes antes de experimentar outras bases ou parâmetros. Use o registro de versões em `codigo/requirements-validado.txt` para aproximar o ambiente conferido.

Identificação dos arquivos avaliados (SHA-256):

```text
dados/dados_cruzamento.csv
bf4a52635cb182aaf0e63136cae76bfb2ea7e465d574cea6bc5fb45722b63acb

modelo/modelo_arvore.joblib
9b843300b25fd3d2858150c2d7db92197fd0eb31d5dca71bbdc23323c7ef9b68
```

Alterar o CSV/modelo exige atualizar esta página e os gráficos para não apresentar resultados antigos como atuais.

## Verificação do software

Oito testes Python verificam contagem em imagens sintéticas, rótulos, formato CSV, rejeição de cabeçalho incompatível e leitura serial com fragmentação/limite de memória. A simulação Node.js verifica alternância, verde mínimo/máximo, prioridades persistentes, E, expiração, pedidos de pedestre e mensagens de diagnóstico.

A simulação traduz um subconjunto dos corpos de funções do sketch para um ambiente com relógio/pinos/serial simulados. Não é compilação C++, emulação completa da placa ou comprovação de precisão temporal. A equipe relatou funcionamento físico durante o desenvolvimento; faltam mídias e um relatório de teste físico formal nesta versão de publicação.
