# Guia: análise descritiva dos dados do Stack Overflow (2023 a 2025)

Arquivo analisado: `dados_tratados/so_enxuta_2023-2025_limpo.parquet`
(203.812 linhas, 35 colunas, 3 anos de pesquisa).

Este guia **não traz resultados**. Ele diz o que verificar, com quais funções, e o que observar.
As conclusões ficam por sua conta.

**Como usar**

1. Leia a **Parte A** primeiro. Ela lista problemas que ainda existem nos dados. Alguns talvez você queira corrigir na limpeza antes de analisar.
2. Use a **Parte B** para saber quais colunas existem em cada ano.
3. Siga o roteiro da **Parte C**, etapa por etapa.
4. Confira a **Parte D** antes de tirar conclusões.

**Mudança de escopo:** o ano de 2026 saiu da análise. Isso eliminou vários problemas (escalas e textos diferentes só em 2026) e fez desaparecer 26 colunas. Veja o resumo no fim da Parte A.

---

## Como os ausentes estão representados hoje

Existem **dois tipos** de ausente, e isso muda a forma de contar:

| Representação | Onde aparece | Significado |
|---------------|--------------|-------------|
| `NaN` | colunas de texto e numéricas | nulo estrutural (a pergunta não existia naquele ano) ou, nas duas colunas numéricas, resposta ausente |
| `'Não informado'` | só colunas de texto | a pergunta existia, mas não há resposta |

O marcador `'N/A'` **não existe mais**. Por isso:

- `df.isnull()` enxerga os estruturais, mas **não** enxerga os `'Não informado'`.
- `value_counts()` ignora `NaN` por padrão (use `dropna=False` para ver), mas conta `'Não informado'` como se fosse uma resposta.

---

## Parte A: alertas sobre o estado atual dos dados

Cada alerta indica onde costuma ser melhor resolver: **[Limpeza]** (volta ao `LimpezaDadosStackOverflow.py`) ou **[Análise]** (resolve no script de análise, sem mexer no parquet).

| # | Alerta | O que foi encontrado | Onde resolver |
|---|--------|----------------------|---------------|
| A1 | Números guardados como texto | 33 das 35 colunas são `str`. Só `ConvertedCompYearly` e `AnnualCompensation` são numéricas. `JobSat` (notas de 0 a 10), `YearsCode`, `YearsCodePro` e `WorkExp` guardam números como texto, misturados com `'Não informado'`. `YearsCode` tem `'Less than 1 year'` (1.537 linhas) e `'More than 50 years'` (607). `YearsCodePro` tem os mesmos dois textos (4.692 e 133). | Limpeza ou Análise |
| A2 | `'Não informado'` vira categoria | Ele aparece em `value_counts()` como se fosse uma resposta e impede converter colunas para número (veja a tabela acima). | Limpeza ou Análise |
| A3 | `'Não informado'` tem dois sentidos | Pode ser "a pessoa não respondeu" ou "a pergunta não apareceu para essa pessoa". Os dados não permitem separar. A proporção muda muito de um ano para outro: `Country` vai de 1% (2023) a 10% (2024) e 28% (2025); `AISelect` de 1% a 7% e 31%; `WorkExp` é 51%, 55% e 13%. | Análise |
| A4 | Categorias com texto diferente entre anos | **`EducationLevel`:** a opção "outro" aparece como `Other (please specify):` em alguns anos e como `Something else` em outros, e as duas parecem a mesma coisa. **`CoderProfile`:** `None of these` e `I work with developers or my work supports developers but am not a developer by profession` existem só em alguns anos. | Análise (decidir se agrupa) |
| A5 | Uma pergunta muda de formato | **`AISelect`:** em 2023 e 2024 as respostas são `Yes` e `No...`; em 2025 viram frequência de uso (`Yes, I use AI tools daily`, `weekly`, `monthly or infrequently`). A comparação direta entre 2023-2024 e 2025 fica inválida. `AISentiment` e `AITrust` têm as **mesmas categorias nos três anos**, então são comparáveis. | Análise (decidir se cria uma coluna harmonizada, como "usa IA: sim/não") |
| A6 | Várias respostas na mesma célula | 13 colunas guardam várias respostas separadas por `;`: `AIFrustration`, `AIWorkflowUseCurrently Using`, `AIWorkflowUseCurrently mostly AI`, `AIWorkflowUseCurrently partially AI`, `AIAgentImpact*` (5 colunas), `Employment_2023_2024`, `LearnCode`, `LearnCode_2025` e `AIHuman`. Um `value_counts()` direto gera centenas ou milhares de combinações (`AIWorkflowUseCurrently partially AI` tem 3.747; `LearnCode_2025` tem 2.768). | Análise |
| A7 | Mesma pergunta em colunas separadas por ano | `LearnCode` existe em 2023 e 2024, e `LearnCode_2025` só em 2025. `Employment_2023_2024` existe em 2023 e 2024, e `Employment` nos três anos, com valores mais agregados. Parecem a mesma pergunta em versões diferentes. Também há nomes difíceis: `AIAgentImpactStrongly agree`, `AIAgentImpactNeutral` etc. têm no nome um nível de concordância, mas os valores são frases, e `AIWorkflowUseCurrently Using` tem espaço no nome. | Limpeza (unificar ou renomear) ou consultar o questionário |
| A8 | Remuneração com valores extremos | **`ConvertedCompYearly`:** 95.401 valores válidos (cerca de 47%), o resto é `NaN`. 1.953 estão abaixo de 1.000, 720 abaixo de 100, 147 acima de 1 milhão, e o máximo passa de 74 milhões. **`AnnualCompensation`:** está em moeda local (coluna `Currency`), então não é comparável entre países. 106.831 valores válidos, 268 acima de 1 bilhão, máximo da ordem de 1e150, e 1.008 zeros que vêm do dado original. | Análise (preserve o dado original) |
| A9 | `ResponseId` não é único entre anos | Há 89.184 IDs únicos para 203.812 linhas. O ID só é único dentro do ano. A chave correta é `(SurveyYear, ResponseId)`. | Análise |
| A10 | Linhas iguais exceto pelo ID | A limpeza remove duplicatas pela chave `(SurveyYear, ResponseId)` e não encontrou nenhuma. Ignorando o ID, há 7.172 linhas idênticas (1.316 em 2023, 2.802 em 2024, 3.054 em 2025). Muitas são pessoas que deixaram quase tudo em branco, então **não são necessariamente duplicatas reais**. | Análise (decida com cuidado) |
| A11 | O tamanho da amostra cai a cada ano | 89.184 (2023), 65.437 (2024) e 49.191 (2025). O número de países com resposta também varia (185, 185 e 177). | Análise (use proporções e mostre o `n`) |

### O que já foi resolvido na limpeza

- Espaços nas pontas e espaços repetidos foram removidos, inclusive a tabulação que separava o código da moeda (`USD<TAB>United States dollar` agora é igual a `USD United States dollar`).
- Duplicatas são verificadas pela chave `(SurveyYear, ResponseId)`.
- Os nulos estruturais ficam como `NaN`, e os de preenchimento em texto viram `'Não informado'`.
- A saída de 2026 eliminou as diferenças de apóstrofo em `EducationLevel`, as escalas diferentes de `AISentiment` e `AITrust` e as 26 colunas exclusivas daquele ano.

### Decisões para considerar voltar à limpeza

- [ ] Decidir se `'Não informado'` continua como texto ou volta a `NaN` nas colunas de texto (A2, A3).
- [ ] Converter `JobSat`, `YearsCode`, `YearsCodePro` e `WorkExp` para número, decidindo o valor de `'Less than 1 year'` e de `'More than 50 years'` e **documentando a escolha** (A1).
- [ ] Unificar ou renomear as colunas que são a mesma pergunta em versões por ano e as de nome confuso (A7).
- [ ] Agrupar as variantes da opção "outro" em `EducationLevel` (A4).

**Regra prática:** a limpeza corrige erros de forma e de escrita. Decisões de análise (outliers, imputação, agrupar categorias) ficam na análise, e o dado original é preservado.

---

## Parte B: quais colunas têm resposta em cada ano

"Com resposta" significa valor diferente de `NaN` e de `'Não informado'`.

| Anos com resposta | Colunas |
|-------------------|---------|
| 2023 a 2025 | `Country`, `YearsCode`, `WorkExp`, `Currency`, `Age`, `Employment`, `AITrust`, `AISentiment`, `ConvertedCompYearly`, `AnnualCompensation`. Também `CoderProfile`, `EducationLevel` e `AISelect`, mas com categorias diferentes entre anos (A4 e A5). |
| 2024 e 2025 | `JobSat`, `AIComplex`, `AIThreat` |
| 2023 e 2024 | `YearsCodePro`, `AIWorkflowUseCurrently Using`, `TimeSearching`, `TimeAnswering`, `Employment_2023_2024`, `LearnCode` |
| só 2025 | `AIFrustration`, `AIWorkflowUseCurrently mostly AI`, `AIWorkflowUseCurrently partially AI`, `AIAgentChange`, `AIAgentImpact*` (5 colunas), `LearnCode_2025`, `AIHuman` |

Atenção a colunas que existem em mais de um ano, mas com muita falta de resposta: `WorkExp` tem mais de 50% de `'Não informado'` em 2023 e 2024, `JobSat` tem 55% em 2024 e 46% em 2025, e `TimeSearching` e `TimeAnswering` passam de 50% em 2023 e 2024.

**Consequência:** só faz sentido falar de **tendência de 2023 a 2025** nas colunas que existem nos três anos **e** que mantêm as mesmas categorias. Nas demais, compare apenas os anos em que existem. Com apenas três anos, descreva a direção da mudança sem exagerar na interpretação.

---

## Parte C: roteiro de análise

Em cada etapa: **objetivo**, **funções para explorar**, **o que observar** e **cuidado**.

### Etapa 0: preparação

- **Objetivo:** trabalhar sem alterar o parquet original.
- **Funções:** `pd.read_parquet`, `df.copy()`, `df.select_dtypes`, `df.replace('Não informado', np.nan)`.
- **Faça:** carregue o parquet e trabalhe numa cópia. Separe as colunas em listas por tipo (numéricas, texto simples, multi-resposta com `;`). Crie uma cópia em que `'Não informado'` vira `NaN`, para as contas que ignoram ausentes.
- **Cuidado:** guarde a versão com `'Não informado'`, porque às vezes você vai querer distinguir os dois tipos de ausente.

### Etapa 1: visão geral

- **Objetivo:** conhecer o tamanho e a estrutura.
- **Funções:** `df.shape`, `df.info()`, `df.dtypes`, `df.head()`, `df.sample()`, `df.nunique()`, `df.isnull().sum()`, `df['SurveyYear'].value_counts()`.
- **Observar:** quantas linhas por ano; quais colunas têm poucos valores distintos (categóricas) e quais têm muitos (texto livre ou multi-resposta); onde há `NaN`.
- **Cuidado:** `isnull()` não enxerga `'Não informado'` (veja o início do guia).

### Etapa 2: qualidade e consistência (confirme os alertas da Parte A)

- **Objetivo:** garantir que as categorias significam a mesma coisa em todos os anos.
- **Funções:** `df[col].unique()`, `df[col].value_counts(dropna=False)`, `df.groupby('SurveyYear')[col].value_counts()`, `str.contains`, `str.replace`, operações de conjunto (`set(a) - set(b)`) para comparar as categorias de dois anos, `df.duplicated(subset=...)`.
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

### Etapa 4: tendência (mudança de 2023 a 2025)

- **Objetivo:** ver como cada característica muda ao longo dos anos.
- **Funções:** `groupby('SurveyYear')`, `.agg([...])`, `pd.crosstab(..., normalize='index')`, `pivot_table`, `pct_change()`, `diff()`.
- **Gráficos:** linhas (uma série por categoria) ou barras empilhadas em 100%.
- **Observar:** a variação entre anos consecutivos e se a mudança é grande o suficiente para importar considerando o `n` de cada ano.
- **Cuidado:**
  - use **proporção por ano**, não contagem, porque a amostra encolhe (A11);
  - só compare colunas que existem em mais de um ano e com as mesmas categorias (Parte B, A4 e A5);
  - se a taxa de `'Não informado'` muda muito entre anos (A3), parte da "tendência" pode ser só mudança na taxa de resposta;
  - com três pontos, evite falar em "tendência estável" ou "aceleração".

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
- **Documente as decisões** (como tratou `'Less than 1 year'`, outliers, ausentes).
- **Gráficos:** um propósito por gráfico, título claro, eixos nomeados, categorias em ordem lógica, escala adequada.
- **Reprodutibilidade:** mantenha tudo em script, não em passos manuais.

### Se for cruzar com o Google Trends

- Recorte a série semanal para o mesmo período (2023-01-01 a 2025-12-28), em `dados_tratados/googleTrends_buscaPorChatGPT_limpo.parquet`. Nesse recorte o índice continua na escala de 0 a 100, porque o pico (2025-03-30) está dentro da janela.
- O arquivo por estado (`googleTrends_buscaPorRegiao_limpo.parquet`) resume 01/01/2022 a 13/12/2026 e **não pode ser recortado** para 2023-2025.
- Compare em nível anual e só como contexto: busca e uso declarado medem coisas diferentes, e três pontos não sustentam uma correlação.

**Bibliotecas:** o `venv` do projeto tem só `pandas`, `numpy` e `pyarrow`. Para gráficos, instale:

```
pip install matplotlib seaborn
```

(Para trabalhar em notebook, instale também `ipykernel`.)
