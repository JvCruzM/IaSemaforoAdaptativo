# Base de dados

`dados_cruzamento.csv` contém 142 registros revisados da maquete: A=47, B=46 e E=49. Todos identificados como sessão `dia01`.

| Coluna | Significado |
|---|---|
| qtd_A | Contagem inteira não negativa de A |
| qtd_B | Contagem inteira não negativa de B |
| diferenca_qtd | qtd_A − qtd_B |
| classe | Rótulo A/B/E |
| sessao | Identificador da coleta |
| registro_em | Instante registrado como texto |
| imagem | Caminho da foto relativo à pasta dados |

```csv
qtd_A,qtd_B,diferenca_qtd,classe,sessao,registro_em,imagem
```

As três primeiras colunas entram no modelo. A rotulagem é A quando a diferença é ≥2, B quando ≤−2 e E nos demais casos. A equipe deve conferir quantidades e rótulos.

## Imagens

O repositório inclui as 142 imagens originais em [imagens/](imagens/) (aproximadamente 181,62 MiB), correspondentes aos caminhos da coluna `imagem`. Elas permitem comparar a cena com as contagens e os rótulos registrados no CSV.

Os 10 vídeos em [videos/](videos/) são material complementar para revisar a detecção, organizados nas pastas A, B e E. Podem ser abertos pela ferramenta `codigo/revisar_videos.py`. Não são entrada direta do treinamento da árvore, que usa os atributos numéricos do CSV. O coletor salva novas fotos quando usado. Os arquivos intermediários de revisão ficam fora do repositório.

## Limitações

Base pequena e de uma sessão. Separação por linhas pode misturar cenas semelhantes entre treino e teste. A avaliação da árvore não mede o erro da câmera. Próximas coletas devem variar sessões/condições, conferir contagens e separar avaliação por cena ou sessão.

