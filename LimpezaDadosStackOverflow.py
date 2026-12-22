""" Módulo para integração de dados entre as quatro anos de pesquisa do StackOverflow. """

import pandas as pd
import numpy as np
import unicodedata
from itertools import combinations
from difflib import SequenceMatcher

pd.set_option('display.max_columns', None)

pasta = 'dados_brutos/dados_stackOverflow/so_enxuta_2023-2026'

# 1 - lendo o arquivo CSV com os dados do StackOverflow

# df = pd.read_csv(f'{pasta}/so_enxuta_2023-2026.csv', sep=',', encoding='utf-8', low_memory=False)

# 2 - verificando as colunas com dtypes

# print(df.dtypes)

# 3 - verificando os tipos de dados de cada coluna especificamente

# colunas = df.columns.tolist()
# for coluna in colunas:
#     print(df[coluna].map(type).value_counts())
#     print('\n')

# 4 - Correção de tipos de dados para evitar problemas de memória e garantir consistência
df = pd.read_csv(f'{pasta}/so_enxuta_2023-2026.csv', sep=',', encoding='utf-8', low_memory=False, dtype={'SurveyYear': str, 'ResponseId': str, 'WorkExp': str, 'JobSat': str})

# print(df.dtypes, '\n')

# 5 - Verificando valores nulos em cada coluna

# valores_nulos = df.isnull().sum()
# print("Valores nulos por coluna:")
# print(valores_nulos)

# 6 - A maior parte dos dados nulos é estrutural, ou seja, a pergunta não existia naquele ano. Dessa forma, será feita separação conceitual de dois tipos de nulos: nulos estruturais e nulos de preenchimento.
def definir_valor_nulo(df, ano):
    """ Define o valor nulo para cada coluna de acordo com o tipo de nulo (estrutural ou de preenchimento) para um determinado ano. Dentro de preenchimento, há ainda a distinção entre colunas numéricas e não numéricas. """
    df_ano = df[df['SurveyYear'] == ano].copy()
    colunas = classificar_anualmente_colunas_nulas(df, ano)
    coluna_estruturais, coluna_preenchimento = colunas
    
    colunas_numericas = [coluna for coluna in coluna_preenchimento if pd.api.types.is_numeric_dtype(df_ano[coluna])]
    
    colunas_texto = [coluna for coluna in coluna_preenchimento if coluna not in colunas_numericas]
    
    df_ano[coluna_estruturais] = df_ano[coluna_estruturais].fillna(np.nan)
    
    df_ano[colunas_texto] = df_ano[colunas_texto].fillna('Não informado')
    
    df_ano[colunas_numericas] = df_ano[colunas_numericas].fillna(np.nan)    
    
    return df_ano    

def classificar_anualmente_colunas_nulas(df, ano):
    """ Classifica as colunas nulas em estruturais e de preenchimento para um determinado ano. """
    
    df_ano = df[df['SurveyYear'] == ano]
    total_linhas = len(df_ano)
    nulos_por_coluna = df_ano.isnull().sum()
    
    colunas_estruturais = nulos_por_coluna[nulos_por_coluna == total_linhas].index.tolist()
    
    colunas_preenchimento = nulos_por_coluna[(nulos_por_coluna > 0) & (nulos_por_coluna < total_linhas)].index.tolist()
    
    return colunas_estruturais, colunas_preenchimento

# 7 - Aplicando a função para cada ano de pesquisa e concatenando os resultados em um único DataFrame
anos = df['SurveyYear'].unique()    
df_campos_nulos_definidos = pd.concat([definir_valor_nulo(df, ano) for ano in anos], ignore_index=True)

# 8 - Limpeza de caracteres invisíveis e agrupamento de categorias parecidas para inspeção
def auditar_caracteres_incomuns(df, coluna):
    """ Detecta caracteres invisíveis e 'suspeitos' varrendo os campos e armazenando
        os caracteres que não são padrão ASCII
    """
    unicos = df[coluna].dropna().astype(str).unique()
    suspeitos = {}

    for valor in unicos:
        for letra in valor:
            if ord(letra) > 127 or (ord(letra) < 32):
                chave = f"{repr(letra)} (U+{ord(letra):04X} - {unicodedata.name(letra, 'DESCONHECIDO')})"
                suspeitos.setdefault(chave, set()).add(valor)

    if not suspeitos:
        print(f"[{coluna}] Apenas caracteres ASCII padrão")

    for tipo, exemplos in suspeitos.items():
        print(f" {tipo}:  {len(exemplos)} valor(es) em {coluna}. Ex: {list(exemplos)[:2]}")


# 9 - Encontrar par parecidos usando a biblioteca difflib
def encontrar_pares_similares(df, coluna, limite=0.70):
    unicos = sorted(df[coluna].dropna().astype(str).unique())
    pares = []

    for item1, item2 in combinations(unicos, 2):
        if min(len(item1), len(item2))/max(len(item1), len(item2)) < 0.5:
            continue
        score = SequenceMatcher(None, item1.lower(), item2.lower()).ratio()
        if score >= limite:
            pares.append((score, item1, item2))

    if not pares:
        print(f"[{coluna}] Nenhum par com similaridade >= {limite}.")

    pares.sort(reverse=True)
    if not pares:
        print(f"[{coluna}] Nenhum par com similaridade >= {limite}.")
        return

    print(f"[{coluna}] Pares muito parecidos (top 20):")
    for score, item1, item2 in pares[:4]:
        print(f"  [{score:.2f}] {item1!r}  <-->  {item2!r}")

colunas_cat = df_campos_nulos_definidos.select_dtypes(include=["object", "string", "category"]).columns

# Colunas cujo o valor são textos muito grandes causando lentidão no SequenceMatcher, estarão sob análise posteriormente
colunas_ignoradas = ['AISelect', 'AIFrustration', 'AIWorkflowUseCurrently Using', 'AIWorkflowUseCurrently mostly AI', 'AIWorkflowUseCurrently partially AI',
                      'AIWorkflowUseCurrentlyUse', 'AIAgentChange', 'AIAgentImpactStrongly agree', 'AIAgentImpactSomewhat agree', 'AIAgentImpactNeutral',
                      'AIAgentImpactSomewhat disagree', 'AIAgentImpactStrongly disagree', 'AnswersTrust' ]

for col in colunas_cat[2:]:
    if col in colunas_ignoradas:
        continue
    print("=" * 60)
    auditar_caracteres_incomuns(df_campos_nulos_definidos, col)
    encontrar_pares_similares(df_campos_nulos_definidos, col, limite=0.70)



# print(df_limpo.head())

# #  - Eliminar valores duplicados, caso existam
# df_limpo = df_limpo.drop_duplicates()

# #  - Limpeza de espaços em branco nas colunas de texto
# df_limpo = df_limpo.apply(lambda x: x.str.strip() if x.dtype in ['object', 'string'] else x)

# #  - Salvando o DataFrame limpo em um novo arquivo parquet
# df_limpo.to_parquet(f'dados_tratados/so_enxuta_2023-2026_limpo.parquet', index=False)
