import streamlit as st
from supabase import create_client, Client
import pandas as pd
import io

# Configurações do Supabase usando Secrets (SEGURO)
SUPABASE_URL = st.secrets["SUPABASE_URL"]
SUPABASE_KEY = st.secrets["SUPABASE_KEY"]

# Inicializa o cliente do Supabase
if "supabase_client" not in st.session_state:
    st.session_state.supabase_client = create_client(SUPABASE_URL, SUPABASE_KEY)
supabase = st.session_state.supabase_client

st.set_page_config(page_title="Dashboard GERTAXI", page_icon="📊", layout="wide")

# --- FORÇAR TEMA ESCURO NO PAINEL ---
st.markdown("""
    <style>
    .stApp, [data-testid="stAppViewContainer"] { 
        background-color: #1a1c1e !important; 
    }
    h1, h2, h3, p, span, label, .stMarkdown { 
        color: #ffffff !important; 
    }
    .stDataFrame {
        background-color: #2d3034 !important;
    }
    </style>
""", unsafe_allow_html=True)

st.title("📊 Painel de Controle e Indicadores - GERTAXI")
st.write("Análise em tempo real dos feedbacks coletados pelo chatbot.")
st.write("---")

# 1. Busca os dados ao vivo do Supabase
with st.spinner("Conectando ao banco de dados da GERTAXI..."):
    try:
        resposta_banco = supabase.table("pesquisa_satisfacao").select("*").execute()
        dados = resposta_banco.data
    except Exception as e:
        st.error(f"Erro ao conectar com o banco: {e}")
        dados = []

if len(dados) == 0:
    st.info("Nenhum registro encontrado no banco de dados até o momento.")
else:
    df = pd.DataFrame(dados)
    
    # Dicionário de tradução dos campos
    colunas_notas = {
        "nota_atendimento_empresa": "Atendimento Empresa",
        "nota_agente_vendas": "Agente de Vendas",
        "nota_conforto_veiculo": "Conforto Veículo",
        "nota_educacao_motorista": "Gentileza Motorista",
        "nota_higiene_funcionarios": "Higiene Equipe",
        "nota_pontualidade": "Pontualidade",
        "nota_seguranca": "Segurança na Viagem",
        "nota_geral": "Nota Geral"
    }
    
    colunas_existentes = [col for col in colunas_notas.keys() if col in df.columns]

    # --- BLOCO 1: MÉTRICAS GERENCIAIS (KPIs) ---
    total_respostas = len(df)
    
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric(label="Total de Pesquisas Coletadas", value=total_respostas)
    with c2:
        if "nota_geral" in df.columns:
            media_geral = df["nota_geral"].astype(float).mean()
            st.metric(label="Média Geral da Experiência", value=f"{media_geral:.2f} / 5.0")
    with c3:
        if "indicaria_empresa" in df.columns:
            sim_indicaria = (df["indicaria_empresa"] == "Sim").sum()
            porcentagem = (sim_indicaria / total_respostas) * 100
            st.metric(label="Taxa de Recomendação", value=f"{porcentagem:.1f}%")

    st.write("---")

    # --- BLOCO 2: GRÁFICO DE DESEMPENHO ---
    st.subheader("📈 Comparativo de Médias por Quesito")
    if colunas_existentes:
        df_medias = df[colunas_existentes].astype(float).mean().rename(index=colunas_notas)
        st.bar_chart(df_medias)

    st.write("---")

    # --- BLOCO 3: TABELA DETALHADA E DOWNLOAD ---
    st.subheader("📋 Histórico Completo de Feedbacks (Tabulado)")
    
    colunas_exibir = ["criado_em", "nome", "email", "telefone"] + colunas_existentes + ["indicaria_empresa", "comentario"]
    colunas_exibir = [c for c in colunas_exibir if c in df.columns]
    
    df_exibicao = df[colunas_exibir].copy()
    
    if "criado_em" in df_exibicao.columns:
        df_exibicao["criado_em"] = pd.to_datetime(df_exibicao["criado_em"]).dt.strftime('%d/%m/%Y %H:%M')
    
    # --- NOVA FUNÇÃO: CONVERSOR PARA EXCEL COM OPENPYXL ---
    # Usamos o openpyxl (nativo do pandas) para criar o arquivo .xlsx na memória
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
        df_exibicao.to_excel(writer, index=False, sheet_name='Feedbacks GERTAXI')
    
    # Cria o botão de download posicionado logo acima da tabela
    st.download_button(
        label="📥 Baixar Dados em Excel (.xlsx)",
        data=buffer.getvalue(),
        file_name="pesquisa_satisfacao_gertaxi.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    
    # Exibe a tabela na tela
    st.dataframe(df_exibicao, use_container_width=True)