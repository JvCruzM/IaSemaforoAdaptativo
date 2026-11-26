# Pipeline de IA

## Captura e atributos

`cv_features.py` redimensiona o quadro para 640 × 480, recorta as vias A/B, converte para HSV, segmenta a cor e aplica abertura/fechamento morfológicos. Contornos externos são filtrados por área; a quantidade válida estima as marcas dos carrinhos.

Entradas: `qtd_A`, `qtd_B`, `diferenca_qtd = qtd_A - qtd_B`. Marcas encostadas podem se unir; reflexos e objetos da mesma cor podem gerar detecções incorretas. Não há detector pré-treinado de carros.

## Coleta e rótulos

A pessoa responsável confere a cena e pressiona A/B/E. O coletor salva contagens, classe e metadados. A tecla escolhida não é corrigida automaticamente: a revisão humana do CSV é necessária.

| Diferença | Classe |
|---|---|
| ≥2 | A |
| ≤−2 | B |
| −1, 0 ou 1 | E |

Exemplo didático: A=4, B=1, diferença=3, classe=A. Sessão, instante e imagem permitem rastrear registros, mas não entram no classificador.

## Preparação e divisão

`treinar_modelo.py` exige atributos e classe, remove linhas com valores ausentes nesses campos e mantém A/B/E. Exige pelo menos 12 exemplos por classe como mínimo didático; isso não substitui a revisão completa dos dados.

Duas divisões estratificadas usam `random_state=42`: 70% treino e 30% temporários; depois os temporários são divididos igualmente. Na base atual resultam 99/21/22 registros. A divisão é por linhas, não por sessão/cena.

## Aprendizado

`DecisionTreeClassifier`: profundidade máxima 4, mínimo de 3 amostras por folha, pesos de classe balanceados e semente 42. O ajuste usa apenas o treino. O script relata validação e teste, sem busca automática de hiperparâmetros. Não há evidência de uma busca usando a validação nesta versão.

A árvore salva usa apenas a diferença: até −1,5 prevê B; acima disso e até 1,5 prevê E; acima de 1,5 prevê A. Para contagens inteiras, isso reproduz a regra dos rótulos. Uma regra direta também resolveria esse caso simples; a finalidade acadêmica é demonstrar aprendizado supervisionado e integração.

## Avaliação e persistência

São produzidos acurácia, precisão, recall, F1 e dois gráficos. O pacote Joblib guarda estimador, atributos e configuração visual. O teste deve ser reservado à estimativa final; não ajuste parâmetros repetidamente para melhorar seu resultado.

## Inferência e comando

A aplicação verifica atributos/configuração, calcula os três números e chama `predict_proba`. A maior probabilidade define previsão e confiança. Confiança não significa garantia de acerto em novas condições.

Envia A/B se a confiança atingir 0,65; caso contrário E. A visão é atualizada por quadro e os envios ocorrem a cada 1 s. Cada envio é registrado no histórico local.

Se a câmera falhar, o Python tenta enviar E e encerra após cinco falhas consecutivas. Ao sair também tenta enviar E. Se o processo travar ou a conexão cair, o Arduino deixa de considerar a prioridade após 3 s, preservando o verde mínimo e as transições.

