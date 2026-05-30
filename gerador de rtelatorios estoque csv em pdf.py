import pandas as pd
import numpy as np
import re
from datetime import datetime
from google.colab import files
import io
from collections import defaultdict
import warnings
warnings.filterwarnings('ignore')

# ========== 1. UPLOAD DO ARQUIVO ==========
print("📤 FAÇA O UPLOAD DO ARQUIVO CSV")
print("=" * 60)
uploaded = files.upload()

if not uploaded:
    print("❌ Nenhum arquivo enviado!")
    exit()

arquivos = {}
for nome, conteudo in uploaded.items():
    arquivos[nome] = conteudo
    print(f"✅ {nome} ({len(conteudo):,} bytes)")

print("=" * 60)

# ========== 2. FUNÇÃO PARA LER O ARQUIVO ==========
def ler_arquivo(nome_arquivo, conteudo):
    """Lê o arquivo CSV"""
    try:
        csv_bytes = io.BytesIO(conteudo)

        # Tentar diferentes encodings
        encodings = ['utf-8', 'latin-1', 'ISO-8859-1', 'cp1252', 'utf-8-sig']
        for encoding in encodings:
            try:
                csv_bytes.seek(0)
                df = pd.read_csv(csv_bytes, encoding=encoding, sep=';')
                print(f"📊 Arquivo CSV lido com encoding: {encoding}")
                return df
            except Exception as e:
                continue

        return None
    except Exception as e:
        print(f"❌ Erro ao ler CSV: {e}")
        return None

# ========== 3. FUNÇÃO PARA PROCESSAR OS DADOS ==========
def processar_dados(df):
    """Processa os dados do arquivo conforme os requisitos"""

    print(f"\n📊 Total de registros no arquivo: {len(df)}")

    # Verificar colunas
    print(f"📋 Colunas disponíveis: {df.columns.tolist()}")

    # Limpar dados
    df_clean = df.copy()

    # Verificar se há valores nulos
    print(f"\n🔍 Verificando dados nulos:")
    print(df.isnull().sum())

    # Padronizar nomes das colunas (remover espaços e caracteres especiais)
    df_clean.columns = [col.strip().replace(' ', '_').replace('ã', 'a').replace('ç', 'c') for col in df_clean.columns]

    # Exibir primeiras linhas
    print(f"\n📄 Primeiras linhas do arquivo:")
    print(df_clean.head())

    # ========== ANÁLISE 1: SOMA POR DESCRIÇÃO ==========
    print("\n" + "="*60)
    print("📊 ANÁLISE 1: QUANTIDADE POR DESCRIÇÃO DO PRODUTO")
    print("="*60)

    # Cada linha representa 1 unidade, então contamos as ocorrências
    df_clean['Quantidade'] = 1

    # Agrupar por descrição do produto
    descricao_stats = df_clean.groupby('Descricao').agg({
        'Quantidade': 'count',
        'Tamanho': lambda x: ', '.join(sorted(set(x.astype(str).str.strip()))),
        'Cor': lambda x: ', '.join(sorted(set(x.astype(str).str.strip()))),
        'Grupo': 'first',
        'Situacao': lambda x: ', '.join(set(x.astype(str).str.strip()))
    }).reset_index()

    descricao_stats = descricao_stats.rename(columns={'Quantidade': 'Total_Unidades'})
    descricao_stats = descricao_stats.sort_values('Total_Unidades', ascending=False)

    print(f"\n📦 Total de produtos diferentes: {len(descricao_stats)}")
    print(f"🏷️ Top 10 produtos por quantidade:")
    print(descricao_stats.head(10)[['Descricao', 'Total_Unidades', 'Grupo', 'Situacao']])

    # ========== ANÁLISE 2: SEPARAÇÃO POR GRUPO E SITUAÇÃO ==========
    print("\n" + "="*60)
    print("📊 ANÁLISE 2: DISTRIBUIÇÃO POR GRUPO E SITUAÇÃO")
    print("="*60)

    # Agrupar por Grupo e Situação
    grupo_situacao = df_clean.groupby(['Grupo', 'Situacao']).agg({
        'Quantidade': 'count',
        'Descricao': 'nunique'
    }).reset_index()

    grupo_situacao = grupo_situacao.rename(columns={
        'Quantidade': 'Total_Unidades',
        'Descricao': 'Quantidade_Produtos_Diferentes'
    })

    print(grupo_situacao)

    # Resumo por situação
    situacao_summary = df_clean.groupby('Situacao').agg({
        'Quantidade': 'count',
        'Descricao': 'nunique'
    }).reset_index()

    situacao_summary = situacao_summary.rename(columns={
        'Quantidade': 'Total_Unidades',
        'Descricao': 'Quantidade_Produtos_Diferentes'
    })

    print(f"\n📈 Resumo por situação:")
    print(situacao_summary)

    # ========== ANÁLISE 3: RESUMO POR TAMANHO ==========
    print("\n" + "="*60)
    print("📊 ANÁLISE 3: DISTRIBUIÇÃO POR TAMANHO")
    print("="*60)

    # Agrupar por tamanho
    tamanho_stats = df_clean.groupby('Tamanho').agg({
        'Quantidade': 'count',
        'Descricao': lambda x: ', '.join(sorted(set(x.astype(str).str.strip()))[:3]),  # Primeiros 3 produtos
        'Grupo': lambda x: ', '.join(sorted(set(x.astype(str).str.strip()))),
        'Cor': lambda x: len(set(x.astype(str).str.strip()))
    }).reset_index()

    tamanho_stats = tamanho_stats.rename(columns={
        'Quantidade': 'Total_Unidades',
        'Descricao': 'Exemplos_Produtos',
        'Cor': 'Quantidade_Cores_Diferentes'
    })

    tamanho_stats = tamanho_stats.sort_values('Total_Unidades', ascending=False)
    print(tamanho_stats.head(20))

    # ========== ANÁLISE 4: RESUMO POR COR ==========
    print("\n" + "="*60)
    print("📊 ANÁLISE 4: DISTRIBUIÇÃO POR COR")
    print("="*60)

    # Extrair código e nome da cor
    def separar_cor(cor_str):
        if pd.isna(cor_str):
            return "SEM CODIGO", "SEM COR"
        parts = str(cor_str).split(' - ')
        if len(parts) >= 2:
            return parts[0].strip(), parts[1].strip()
        else:
            return "SEM CODIGO", str(cor_str).strip()

    df_clean[['Codigo_Cor', 'Nome_Cor']] = df_clean['Cor'].apply(
        lambda x: pd.Series(separar_cor(x))
    )

    # Agrupar por cor
    cor_stats = df_clean.groupby(['Codigo_Cor', 'Nome_Cor']).agg({
        'Quantidade': 'count',
        'Descricao': lambda x: ', '.join(sorted(set(x.astype(str).str.strip()))[:3]),
        'Tamanho': lambda x: ', '.join(sorted(set(x.astype(str).str.strip()))),
        'Grupo': lambda x: ', '.join(sorted(set(x.astype(str).str.strip())))
    }).reset_index()

    cor_stats = cor_stats.rename(columns={
        'Quantidade': 'Total_Unidades',
        'Descricao': 'Exemplos_Produtos',
        'Tamanho': 'Tamanhos_Disponiveis'
    })

    cor_stats = cor_stats.sort_values('Total_Unidades', ascending=False)
    print(cor_stats.head(20))

    # ========== ANÁLISE 5: GRADE COMPLETA (TAMANHO x COR x DESCRIÇÃO) ==========
    print("\n" + "="*60)
    print("📊 ANÁLISE 5: GRADE COMPLETA POR PRODUTO (TAMANHO x COR)")
    print("="*60)

    # Criar grade para cada produto
    produtos_grade = {}

    for produto in df_clean['Descricao'].unique():
        produto_df = df_clean[df_clean['Descricao'] == produto]

        # Criar tabela pivô (tamanho x cor)
        pivot_table = produto_df.pivot_table(
            index='Nome_Cor',
            columns='Tamanho',
            values='Quantidade',
            aggfunc='count',
            fill_value=0
        )

        # Adicionar totais
        pivot_table['Total_Cor'] = pivot_table.sum(axis=1)
        pivot_table.loc['Total_Tamanho'] = pivot_table.sum(axis=0)

        produtos_grade[produto] = {
            'pivot_table': pivot_table,
            'total_unidades': pivot_table.iloc[:-1, :-1].sum().sum(),
            'tamanhos': list(pivot_table.columns[:-1]),
            'cores': list(pivot_table.index[:-1]),
            'grupo': produto_df['Grupo'].iloc[0] if len(produto_df) > 0 else 'DESCONHECIDO',
            'situacao': ', '.join(set(produto_df['Situacao'].astype(str)))
        }

    print(f"📋 Total de produtos com grade: {len(produtos_grade)}")

    # Mostrar exemplo da grade de um produto
    if len(produtos_grade) > 0:
        produto_exemplo = list(produtos_grade.keys())[0]
        print(f"\n📐 Exemplo da grade para: {produto_exemplo}")
        print(produtos_grade[produto_exemplo]['pivot_table'])

    # ========== ANÁLISE 6: RESUMO GERAL ==========
    print("\n" + "="*60)
    print("📊 ANÁLISE 6: RESUMO GERAL")
    print("="*60)

    resumo_geral = {
        'Total_Registros': len(df_clean),
        'Produtos_Diferentes': df_clean['Descricao'].nunique(),
        'Cores_Diferentes': df_clean['Nome_Cor'].nunique(),
        'Tamanhos_Diferentes': df_clean['Tamanho'].nunique(),
        'Grupos_Diferentes': df_clean['Grupo'].nunique(),
        'Em_Andamento': len(df_clean[df_clean['Situacao'] == 'Em Andamento']),
        'Atendido': len(df_clean[df_clean['Situacao'] == 'Atendido']),
        'Tamanho_Mais_Comum': tamanho_stats.iloc[0]['Tamanho'] if len(tamanho_stats) > 0 else 'N/A',
        'Cor_Mais_Comum': cor_stats.iloc[0]['Nome_Cor'] if len(cor_stats) > 0 else 'N/A',
        'Produto_Mais_Comum': descricao_stats.iloc[0]['Descricao'] if len(descricao_stats) > 0 else 'N/A'
    }

    for chave, valor in resumo_geral.items():
        print(f"{chave.replace('_', ' ')}: {valor}")

    return {
        'df_clean': df_clean,
        'descricao_stats': descricao_stats,
        'grupo_situacao': grupo_situacao,
        'tamanho_stats': tamanho_stats,
        'cor_stats': cor_stats,
        'produtos_grade': produtos_grade,
        'resumo_geral': resumo_geral,
        'situacao_summary': situacao_summary
    }

# ========== 4. FUNÇÃO PARA CRIAR RELATÓRIO EXCEL ==========
def criar_relatorio_excel(resultados, nome_arquivo_original):
    """Cria um relatório Excel com todas as análises"""

    excel_filename = f"Relatorio_Completo_{nome_arquivo_original.split('.')[0]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"

    with pd.ExcelWriter(excel_filename, engine='openpyxl') as writer:
        # 1. Dados originais limpos
        resultados['df_clean'].to_excel(writer, sheet_name='Dados_Originais', index=False)

        # 2. Resumo por Descrição
        resultados['descricao_stats'].to_excel(writer, sheet_name='Resumo_Descricao', index=False)

        # 3. Grupo x Situação
        resultados['grupo_situacao'].to_excel(writer, sheet_name='Grupo_Situacao', index=False)

        # 4. Resumo por Tamanho
        resultados['tamanho_stats'].to_excel(writer, sheet_name='Resumo_Tamanho', index=False)

        # 5. Resumo por Cor
        resultados['cor_stats'].to_excel(writer, sheet_name='Resumo_Cor', index=False)

        # 6. Resumo por Situação
        resultados['situacao_summary'].to_excel(writer, sheet_name='Resumo_Situacao', index=False)

        # 7. Resumo Geral
        resumo_df = pd.DataFrame([resultados['resumo_geral']])
        resumo_df.to_excel(writer, sheet_name='Resumo_Geral', index=False)

        # 8. Grades por produto (apenas os 50 primeiros para não ficar muito grande)
        produtos_grade = resultados['produtos_grade']
        produtos_selecionados = list(produtos_grade.keys())[:50]

        for i, produto in enumerate(produtos_selecionados):
            sheet_name = f"Grade_{i+1:02d}"
            if len(sheet_name) > 31:  # Limite do Excel para nome da aba
                sheet_name = sheet_name[:31]

            grade_df = produtos_grade[produto]['pivot_table']

            # Adicionar informações do produto como cabeçalho
            info_produto = pd.DataFrame({
                'Produto': [produto],
                'Grupo': [produtos_grade[produto]['grupo']],
                'Situacao': [produtos_grade[produto]['situacao']],
                'Total_Unidades': [produtos_grade[produto]['total_unidades']]
            })

            # Escrever no Excel
            info_produto.to_excel(writer, sheet_name=sheet_name, index=False, startrow=0)
            grade_df.to_excel(writer, sheet_name=sheet_name, index=True, startrow=5)

    print(f"✅ Excel gerado: {excel_filename}")
    return excel_filename

# ========== 5. FUNÇÃO PARA CRIAR RELATÓRIO CSV DETALHADO ==========
def criar_csv_detalhado(resultados, nome_arquivo_original):
    """Cria um CSV com grade detalhada por produto"""

    csv_filename = f"Grade_Detalhada_{nome_arquivo_original.split('.')[0]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

    dados_detalhados = []

    for produto, info in resultados['produtos_grade'].items():
        pivot_table = info['pivot_table']

        for cor_idx, cor in enumerate(pivot_table.index):
            if cor == 'Total_Tamanho':
                continue

            for tamanho in pivot_table.columns:
                if tamanho == 'Total_Cor':
                    continue

                quantidade = pivot_table.at[cor, tamanho]

                if quantidade > 0:
                    dados_detalhados.append({
                        'Produto': produto,
                        'Grupo': info['grupo'],
                        'Situacao': info['situacao'],
                        'Cor': cor,
                        'Tamanho': tamanho,
                        'Quantidade': quantidade
                    })

    df_detalhado = pd.DataFrame(dados_detalhados)
    df_detalhado.to_csv(csv_filename, index=False, encoding='utf-8-sig')

    print(f"✅ CSV detalhado gerado: {csv_filename}")
    return csv_filename

# ========== 6. PROCESSAMENTO PRINCIPAL ==========
print("\n" + "="*60)
print("🚀 PROCESSANDO ARQUIVOS...")
print("="*60)

for nome_arquivo, conteudo in arquivos.items():
    print(f"\n📄 PROCESSANDO: {nome_arquivo}")

    # 1. Ler arquivo
    df = ler_arquivo(nome_arquivo, conteudo)

    if df is None:
        print(f"   ❌ Não foi possível ler o arquivo {nome_arquivo}")
        continue

    print(f"   ✅ Dados carregados: {df.shape[0]} linhas, {df.shape[1]} colunas")

    # 2. Processar dados
    print("\n   🔍 PROCESSANDO DADOS...")
    resultados = processar_dados(df)

    if resultados is None:
        print(f"   ❌ Não foi possível processar os dados")
        continue

    print(f"\n   ✅ Dados processados com sucesso!")

    # 3. Criar relatório Excel
    print("\n   📊 GERANDO RELATÓRIO EXCEL...")
    excel_filename = criar_relatorio_excel(resultados, nome_arquivo)

    # 4. Criar CSV detalhado
    print("\n   📄 GERANDO CSV DETALHADO...")
    csv_filename = criar_csv_detalhado(resultados, nome_arquivo)

    # 5. Fazer download dos arquivos
    print("\n   📥 FAZENDO DOWNLOAD DOS ARQUIVOS...")
    files.download(excel_filename)
    files.download(csv_filename)

    print(f"\n   🎉 PROCESSAMENTO CONCLUÍDO PARA {nome_arquivo}!")
    print(f"      📊 Relatório Excel: {excel_filename}")
    print(f"      📄 CSV detalhado: {csv_filename}")

print("\n" + "="*60)
print("🎯 TODOS OS ARQUIVOS PROCESSADOS COM SUCESSO!")
print("="*60)
print("\n📋 RESUMO DA EXECUÇÃO:")
print(f"   • Arquivos processados: {len(arquivos)}")
print(f"   • Análises realizadas: 6 tipos diferentes")
print(f"   • Saídas geradas: Excel + CSV detalhado")
print("\n📁 VERIFIQUE OS DOWNLOADS PARA OS ARQUIVOS GERADOS!")