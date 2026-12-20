# Guia: análise descritiva dos dados do Stack Overflow

Arquivo analisado: `dados_tratados/so_enxuta_2023-2026_limpo.parquet`
(234.715 linhas, 55 colunas, 4 anos de pesquisa).

Este guia **não traz resultados**. Ele diz o que verificar, com quais funções, e o que observar.
As conclusões ficam por sua conta.

**Como usar**

1. Leia a **Parte A** primeiro. Ela lista problemas que existem hoje nos dados. Alguns talvez você queira corrigir na limpeza antes de analisar.
2. Use a **Parte B** para saber quais colunas existem em cada ano.
3. Siga o roteiro da **Parte C**, etapa por etapa.
4. Confira a **Parte D** antes de tirar conclusões.

---

## Parte A: alertas sobre o estado atual dos dados

Cada alerta indica onde costuma ser melhor resolver: **[Limpeza]** (volta ao `LimpezaDadosStackOverflow.py`) ou **[Análise]** (resolve no script de análise, sem mexer no parquet).

| # | Alerta | O que foi encontrado | Onde resolver |
|---|--------|----------------------|---------------|
| A1 | Quase tudo é texto | 53 das 55 colunas são `str`. Só `ConvertedCompYearly` e `AnnualCompensation` são numéricas. `JobSat` (notas de 0 a 10), `YearsCode`, `YearsCodePro` e `WorkExp` guardam números como texto, misturados com `'N/A'` e `'Não informado'`. `YearsCode` e `YearsCodePro` também têm `'Less than 1 year'` e `'More than 50 years'`. | Limpeza ou Análise |
| A2 | Os marcadores viram categoria | `'N/A'` e `'Não informado'` aparecem em `value_counts()` como se fossem respostas, e impedem converter colunas para número. | Limpeza ou Análise |
| A3 | `'Não informado'` tem dois sentidos | Pode ser "a pessoa não respondeu" ou "a pergunta não apareceu para essa pessoa". Os dados não permitem separar. A proporção muda muito de um ano para outro: `Country` vai de 1% (2023) a 31% (2026), e `AISelect` de 1% a 43%. | Análise |
| A4 | Mesma resposta escrita de formas diferentes | **`EducationLevel`:** `Bachelor’s` e `Master’s` com apóstrofo curvo (2023 a 2025) aparecem separados de `Bachelor's` e `Master's` com apóstrofo reto (2026). `Other (please specify):` e `Other, please specify` também aparecem como duas categorias. **`Currency`:** `USD<TAB>United States dollar` (2023 a 2025) é diferente de `USD United States dollar` (2026). A etapa 8 da limpeza usa só `.str.strip()`, que não pega espaço interno, tabulação nem apóstrofo. Isso cria falsas "mudanças" entre anos. | **Limpeza** |
| A5 | Perguntas mudam de formato por ano | **`AISelect`:** em 2023 e 2024 são respostas Sim/Não, em 2025 é frequência de uso, em 2026 é uma lista de ferramentas. **`AISentiment`:** a escala de 2026 usa palavras diferentes (`Somewhat favorable`, `Neutral`, `Not sure`). **`AITrust`:** o conjunto de respostas de 2026 é outro. **`CoderProfile`:** as categorias de 2026 são diferentes. A comparação direta entre anos fica inválida nessas colunas. | Análise (decidir se cria colunas harmonizadas) |
| A6 | Várias respostas na mesma célula | 15 colunas guardam várias respostas separadas por `;`: `AISelect`, `AIFrustration`, `AIWorkflowUseCurrently Using`, `AIWorkflowUseCurrently mostly AI`, `AIWorkflowUseCurrently partially AI`, `AIWorkflowUseCurrentlyUse`, `AIAgentImpact*` (5 colunas), `AIWorkNext`, `Answers`, `AnswersTrust`, `BuildToolAI`. Um `value_counts()` direto gera centenas ou milhares de combinações (`AIWorkflowUseCurrentlyUse` tem mais de 6 mil). | Análise |
| A7 | Nomes de colunas difíceis de interpretar | `AIAgentImpactStrongly agree`, `AIAgentImpactNeutral` etc. têm no nome um nível de concordância, mas os valores são frases. `AIWorkflowUseCurrently Using` tem espaço no nome. As baterias `AIFreq_1` a `_4`, `AISat_1` a `_7` e `JobDifficultyAI_1` a `_7` são itens numerados de uma mesma pergunta. Os cabeçalhos dos `results_20XX.txt` brutos também mudam de ano para ano (por exemplo, `EdLevel` em 2023 e `Education` em 2026). | Limpeza (renomear) ou consultar o questionário |
| A8 | Remuneração com valores extremos | **`ConvertedCompYearly`:** só 108.908 valores válidos (cerca de 46%), o resto é `NaN`. 2.459 estão abaixo de 1.000, 945 abaixo de 100, 173 acima de 1 milhão, e o máximo passa de 74 milhões. **`AnnualCompensation`:** está em moeda local (coluna `Currency`), então não é comparável entre países. 303 valores passam de 1 bilhão, o máximo é da ordem de 1e150, e 0,8% das linhas são 0 (esses zeros vêm do dado original, não do preenchimento). | Análise (preserve o dado original) |
| A9 | `ResponseId` não é único entre anos | Há 89.184 IDs únicos para 234.715 linhas. O ID só é único dentro do ano. A chave correta é `(SurveyYear, ResponseId)`. | Análise |
| A10 | A checagem de duplicatas não faz efeito | A etapa 7 (`drop_duplicates()`) não removeu nada, porque o `ResponseId` torna toda linha única. Ignorando o ID, há 24.520 linhas idênticas (3.858 em 2023, 5.125 em 2024, 9.104 em 2025, 6.433 em 2026). Muitas são pessoas que deixaram quase tudo em branco, então **não são necessariamente duplicatas reais**. | Limpeza (decidir com cuidado) |
| A11 | O tamanho da amostra cai a cada ano | 89.184 (2023), 65.437 (2024), 49.191 (2025) e 30.903 (2026). O número de países com resposta também varia (185, 185, 177 e 169). | Análise (use proporções e mostre o `n`) |

### Decisões para considerar voltar à limpeza

- [ ] Normalizar apóstrofos, tabulações e espaços internos (A4).
- [ ] Decidir se `'N/A'` e `'Não informado'` ficam como texto ou voltam a `NaN` nas colunas que deveriam ser números (A1, A2, A3).
- [ ] Converter `JobSat`, `YearsCode`, `YearsCodePro` e `WorkExp` para número, decidindo o valor de `'Less than 1 year'` e de `'More than 50 years'` e **documentando a escolha** (A1).
- [ ] Renomear as colunas de nome confuso (A7).
- [ ] Rever a checagem de duplicatas (A10).

**Regra prática:** a limpeza corrige erros de forma e de escrita. Decisões de análise (outliers, imputação, agrupar categorias) ficam na análise, e o dado original é preservado.

---

## Parte B: quais colunas têm resposta em cada ano

"Com resposta" significa valor diferente de `'N/A'` e de `'Não informado'`.

| Anos com resposta | Colunas |
|-------------------|---------|
| 2023 a 2026 | `Country`, `EducationLevel`, `YearsCode`, `WorkExp`, `Currency`, `ConvertedCompYearly`, `AnnualCompensation`. Também `CoderProfile`, `AISelect`, `AITrust` e `AISentiment`, mas as categorias mudam entre anos (A5). |
| 2024 a 2026 | `JobSat`, `AIComplex` |
| 2023 e 2024 | `YearsCodePro`, `AIWorkflowUseCurrently Using`, `TimeSearching`, `TimeAnswering` |
| 2024 e 2025 | `AIThreat` |
| só 2025 | `AIFrustration`, `AIWorkflowUseCurrently mostly AI`, `AIWorkflowUseCurrently partially AI`, `AIAgentChange`, `AIAgentImpact*` (5 colunas) |
| só 2026 | `AIFreq_1` a `_4`, `AIWorkflowUseCurrentlyUse`, `AISat_1` a `_7`, `JobDifficulty`, `JobDifficultyAI_1` a `_7`, `AIAvoid`, `AIWorkNext`, `Answers`, `AnswersTrust`, `AITry`, `BuildToolAI` |

Atenção a duas colunas que existem em todos os anos, mas com muita falta de resposta: `WorkExp` tem mais de 50% de `'Não informado'` em 2023 e 2024, e `JobSat` tem cerca de 55% em 2024.

**Consequência:** só faz sentido falar de **tendência de 2023 a 2026** nas colunas que existem nos quatro anos **e** que mantêm as mesmas categorias. Nas demais, compare apenas os anos em que existem.

---

## Parte C: roteiro de análise

Em cada etapa: **objetivo**, **funções para explorar**, **o que observar** e **cuidado**.

### Etapa 0: preparação

- **Objetivo:** trabalhar sem alterar o parquet original.
- **Funções:** `pd.read_parquet`, `df.copy()`, `df.select_dtypes`, `df.replace([...], np.nan)`.
- **Faça:** carregue o parquet e trabalhe numa cópia. Separe as colunas em listas por tipo (numéricas, texto simples, multi-resposta com `;`). Crie uma cópia em que `'N/A'` e `'Não informado'` viram `NaN`, para as contas que ignoram ausentes.
- **Cuidado:** guarde a versão com os marcadores originais, porque às vezes você vai querer distinguir os dois.

### Etapa 1: visão geral

- **Objetivo:** conhecer o tamanho e a estrutura.
- **Funções:** `df.shape`, `df.info()`, `df.dtypes`, `df.head()`, `df.sample()`, `df.nunique()`, `df.isnull().sum()`, `df['SurveyYear'].value_counts()`.
- **Observar:** quantas linhas por ano; quais colunas têm poucos valores distintos (categóricas) e quais têm muitos (texto livre ou multi-resposta); onde há `NaN` de verdade.
- **Cuidado:** `isnull()` não enxerga `'N/A'` e `'Não informado'`, porque são texto (A2).

### Etapa 2: qualidade e consistência (confirme os alertas da Parte A)

- **Objetivo:** garantir que as categorias significam a mesma coisa em todos os anos.
- **Funções:** `df[col].unique()`, `df[col].value_counts()`, `df.groupby('SurveyYear')[col].value_counts()`, `str.contains`, `str.replace`, operações de conjunto (`set(a) - set(b)`) para comparar as categorias de dois anos, `df.duplicated(subset=...)`.
- **Observar:**
  - categorias que aparecem em um ano e não em outro, e se são só uma diferença de escrita (A4);
  - valores numéricos que estão como texto (A1);
  - colunas com `;` (A6).
- **Cuidado:** antes de comparar anos em qualquer coluna, compare as categorias de cada ano.

### Etapa 3: distribuição (como os valores se espalham)

**Variáveis numéricas** (`ConvertedCompYearly`, `YearsCode` e `WorkExp` depois de convertidas, `JobSat`):

- **Funções:** `describe(percentiles=[...])`, `mean()`, `median()`, `std()`, `quantile()`, `skew()`, `kurt()`, `min()`, `max()`, `value_counts(bins=...)`, `pd.cut`, `pd.qcut`.
- **Gráficos:** histograma, boxplot, curva de densidade (`hist`, `boxplot`, `kdeplot`).
- **Observar:**
  - diferença entre média e mediana (sinal de assimetria);
  - posição dos percentis e valores extremos;
  - se faz sentido usar escala logarítmica;
  - quantos valores estão fora da regra do IQR (`Q1 - 1.5*IQR` e `Q3 + 1.5*IQR`).
- **Cuidado:** em `ConvertedCompYearly`, os extremos distorcem média e gráficos (A8). Veja a distribuição com e sem os extremos, e registre o critério usado.

**Variáveis categóricas** (`Country`, `EducationLevel`, `CoderProfile`, `AISelect` etc.):

- **Funções:** `value_counts(normalize=True)`, `nunique()`, `mode()`, `head(n)` para os mais frequentes.
- **Gráficos:** barras horizontais ordenadas (`barh`).
- **Observar:** quais categorias dominam, quantas aparecem pouco e se vale agrupar em "Outros".
- **Cuidado:** decida se o percentual é calculado com ou sem `'Não informado'`, e **diga qual base usou** (A3).

**Variáveis ordinais** (`JobSat` de 0 a 10, escalas de concordância): olhe a distribuição inteira (`value_counts().sort_index()`) e a mediana, além da média.

### Etapa 4: tendência (mudança de 2023 a 2026)

- **Objetivo:** ver como cada característica muda ao longo dos anos.
- **Funções:** `groupby('SurveyYear')`, `.agg([...])`, `pd.crosstab(..., normalize='index')`, `pivot_table`, `pct_change()`, `diff()`.
- **Gráficos:** linhas (uma série por categoria) ou barras empilhadas em 100%.
- **Observar:** a variação entre anos consecutivos e se a mudança é grande o suficiente para importar considerando o `n` de cada ano.
- **Cuidado:**
  - use **proporção por ano**, não contagem, porque a amostra encolhe (A11);
  - só compare colunas que existem em mais de um ano e com as mesmas categorias (Parte B e A5);
  - se a taxa de `'Não informado'` muda muito entre anos (A3), parte da "tendência" pode ser só mudança na taxa de resposta.

### Etapa 5: padrões e relações

- **Objetivo:** procurar grupos que se comportam diferente e variáveis que andam juntas.
- **Funções:**
  - cruzamentos: `groupby([a, b])`, `pivot_table`, `pd.crosstab`;
  - correlação: `df.corr(numeric_only=True)`, `corr(method='spearman')` para escalas ordinais;
  - respostas múltiplas: `str.split(';')` seguido de `explode()` e depois `value_counts()`;
  - faixas: `pd.cut` ou `pd.qcut` para transformar `YearsCode` em faixas.
- **Gráficos:** mapa de calor (`seaborn.heatmap`), barras agrupadas, dispersão (`scatterplot`).
- **Observar:** diferenças entre grupos (país, escolaridade, tempo de experiência); relações entre uso de IA e outras características; se os valores ausentes seguem algum padrão por ano.
- **Cuidado:**
  - ao comparar países, exija um número mínimo de respostas por grupo;
  - correlação não prova causa;
  - nas colunas com `;`, uma pessoa conta em mais de uma categoria, então os percentuais não somam 100%.

### Etapa 6: registro

- Anote cada decisão tomada (por exemplo, "tratei `'Less than 1 year'` como 0,5").
- Salve os gráficos importantes (`plt.savefig`).
- Escreva, para cada conclusão, a coluna usada, o `n` e a base do percentual.

---

## Parte D: boas práticas

- **Comece pela pergunta.** Defina o que você quer entender antes de gerar gráficos.
- **Sempre mostre o `n`** de cada grupo e de cada ano.
- **Prefira a mediana** quando a distribuição for assimétrica (como remuneração).
- **Proporções, não contagens**, ao comparar anos.
- **Documente as decisões** (como tratou `<1`, `'Less than 1 year'`, outliers, ausentes).
- **Gráficos:** um propósito por gráfico, título claro, eixos nomeados, categorias em ordem lógica, escala adequada.
- **Reprodutibilidade:** mantenha tudo em script, não em passos manuais.

**Bibliotecas:** o `venv` do projeto tem só `pandas`, `numpy` e `pyarrow`. Para gráficos, instale:

```
pip install matplotlib seaborn
```

(Para trabalhar em notebook, instale também `ipykernel`.)
