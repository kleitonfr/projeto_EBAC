""" Módulo para limpeza dos dados do Google Trends sobre buscas por "ChatGPT" no Brasil (2022-2026). """

import numpy as np
import pandas as pd

pd.set_option('display.max_columns', None)

pasta = 'dados_brutos/dados_googleTrends'

# O Google Trends usa "<1" quando o interesse é maior que zero, mas menor que 1.
# Não é o mesmo que 0 (poucas buscas para medir), então usamos o ponto médio.
VALOR_ABAIXO_DE_1 = 0.5


# 1 - Funções auxiliares, comuns aos dois arquivos

def ler_arquivo_trends(caminho, nomes_colunas):
    """ Lê um CSV exportado do Google Trends.

    O arquivo começa com duas linhas que não são dados ("Categoria: ..." e uma linha em branco),
    por isso o skiprows=2. O cabeçalho original (que traz o período da busca) é trocado por nomes
    fixos. Tudo entra como texto: os tipos são definidos de forma explícita depois. """
    
    return pd.read_csv(caminho, skiprows=2, header=0, names=nomes_colunas, dtype=str, encoding='utf-8')


def limpar_espacos(df):
    """ Remove espaços extras (início, fim e repetidos) das colunas de texto e converte vazios em nulos. """
    for coluna in df.columns:
        df[coluna] = df[coluna].str.strip().str.replace(r'\s+', ' ', regex=True).replace('', np.nan)
    return df


def converter_interesse(serie):
    """ Converte o índice de interesse (escala de 0 a 100) de texto para número. """
    return pd.to_numeric(serie.replace('<1', str(VALOR_ABAIXO_DE_1)))


# 2 - Busca por "ChatGPT" ao longo do tempo (uma linha por semana)

df_chatgpt = ler_arquivo_trends(f'{pasta}/dados_googleTrends_buscaPorChatGPT.csv', ['semana', 'interesse_busca'])

df_chatgpt = limpar_espacos(df_chatgpt)

# Série temporal não tem "nulo estrutural": uma semana sem valor não deve ser preenchida com 0,
# porque 0 também é um valor real do Trends. Se aparecer algum nulo, é melhor parar e investigar.
assert df_chatgpt.isnull().sum().sum() == 0, 'Há valores nulos na série semanal. Investigar antes de preencher.'

df_chatgpt['semana'] = pd.to_datetime(df_chatgpt['semana'], format='%Y-%m-%d')
df_chatgpt['interesse_busca'] = converter_interesse(df_chatgpt['interesse_busca'])

df_chatgpt = df_chatgpt.drop_duplicates().sort_values('semana').reset_index(drop=True)

# Conferências da série: uma linha por semana, sem buracos, na escala de 0 a 100
assert df_chatgpt['semana'].is_unique, 'Há semanas repetidas com valores diferentes.'
assert (df_chatgpt['semana'].diff().dropna() == pd.Timedelta(days=7)).all(), 'Há semanas faltando na série.'
assert df_chatgpt['interesse_busca'].between(0, 100).all(), 'Há valores fora da escala de 0 a 100.'

# A última semana do arquivo ainda estava em andamento no momento da exportação (13/12/2026,
# data final do período que aparece no arquivo por região). Ela é mantida, mas sinalizada,
# porque o valor parcial não é comparável com as semanas completas.
df_chatgpt['semana_incompleta'] = False
df_chatgpt.loc[df_chatgpt.index[-1], 'semana_incompleta'] = True

print(df_chatgpt.dtypes, '\n')
print(df_chatgpt.head(), '\n')
print(df_chatgpt.tail(), '\n')


# 3 - Busca por "ChatGPT" por estado (uma linha por estado)

# A coluna se chama "Região" no arquivo original, mas contém os estados (UFs) e o Distrito Federal.
df_regiao = ler_arquivo_trends(f'{pasta}/dados_googleTrends_buscaPorRegiao.csv', ['estado', 'interesse_busca'])

df_regiao = limpar_espacos(df_regiao)

assert df_regiao.isnull().sum().sum() == 0, 'Há valores nulos na tabela por estado. Investigar antes de preencher.'

df_regiao['estado'] = df_regiao['estado'].astype('string')
df_regiao['interesse_busca'] = converter_interesse(df_regiao['interesse_busca'])

df_regiao = df_regiao.drop_duplicates().sort_values('interesse_busca', ascending=False).reset_index(drop=True)

# Conferências da tabela: 26 estados + Distrito Federal, cada um uma vez, na escala de 0 a 100
assert df_regiao['estado'].is_unique, 'Há estados repetidos.'
assert len(df_regiao) == 27, f'Esperados 27 estados, encontrados {len(df_regiao)}.'
assert df_regiao['interesse_busca'].between(0, 100).all(), 'Há valores fora da escala de 0 a 100.'

print(df_regiao.dtypes, '\n')
print(df_regiao.head(), '\n')


# 4 - Salvando os DataFrames limpos em arquivos parquet
df_chatgpt.to_parquet('dados_tratados/googleTrends_buscaPorChatGPT_limpo.parquet', index=False)

df_regiao.to_parquet('dados_tratados/googleTrends_buscaPorRegiao_limpo.parquet', index=False)
