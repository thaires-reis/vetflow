"""
Componentes visuais compartilhados do VetFlow.

Este módulo concentra o estilo (CSS) e pequenos componentes de interface
usados por todas as telas. Ele não acessa o banco de dados e não contém
regras de negócio.
"""

import html

import streamlit as st


# ==========================================
# PALETA
# ==========================================

COR_PRIMARIA = "#1F7A5C"
COR_PRIMARIA_ESCURA = "#165C45"
COR_PRIMARIA_CLARA = "#E6F2ED"
COR_TEXTO = "#1F2D28"
COR_TEXTO_SUAVE = "#5E7168"
COR_BORDA = "#DDE7E2"
COR_FUNDO = "#F5F8F7"


# ==========================================
# ESTILO GLOBAL
# ==========================================

_CSS = f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"], .stApp, button, input, textarea, select {{
        font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif;
    }}

    /* ---------- Estrutura geral ---------- */

    /* Oculta a lista automática de arquivos da pasta pages/ */
    [data-testid="stSidebarNav"] {{
        display: none;
    }}

    #MainMenu, footer {{
        visibility: hidden;
    }}

    header[data-testid="stHeader"] {{
        background: transparent;
    }}

    .block-container {{
        padding-top: 2.2rem;
        padding-bottom: 4rem;
        max-width: 1280px;
    }}

    h1, h2, h3, h4 {{
        color: {COR_TEXTO};
        letter-spacing: -0.01em;
    }}

    h1 {{ font-weight: 800; }}
    h2, h3 {{ font-weight: 700; }}

    hr {{
        border-color: {COR_BORDA} !important;
        margin: 1.4rem 0 !important;
    }}

    /* ---------- Cabeçalho de página ---------- */

    .vf-page-header {{
        display: flex;
        align-items: center;
        gap: 16px;
        margin-bottom: 0.4rem;
    }}

    .vf-page-icon {{
        width: 52px;
        height: 52px;
        border-radius: 14px;
        background: {COR_PRIMARIA_CLARA};
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 26px;
        flex-shrink: 0;
    }}

    .vf-page-title {{
        font-size: 1.75rem;
        font-weight: 800;
        line-height: 1.2;
        color: {COR_TEXTO};
        margin: 0;
    }}

    .vf-page-subtitle {{
        color: {COR_TEXTO_SUAVE};
        font-size: 0.97rem;
        margin: 2px 0 0 0;
    }}

    .vf-section-title {{
        font-size: 1.15rem;
        font-weight: 700;
        color: {COR_TEXTO};
        margin: 0.2rem 0 0.1rem 0;
    }}

    .vf-section-caption {{
        color: {COR_TEXTO_SUAVE};
        font-size: 0.92rem;
        margin-bottom: 0.8rem;
    }}

    /* ---------- Menu lateral ---------- */

    [data-testid="stSidebar"] {{
        background-color: #FFFFFF;
        border-right: 1px solid {COR_BORDA};
    }}

    [data-testid="stSidebar"] .block-container,
    [data-testid="stSidebarUserContent"] {{
        padding-top: 1.2rem;
    }}

    .vf-brand {{
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 4px 4px 2px 4px;
    }}

    .vf-brand-logo {{
        width: 42px;
        height: 42px;
        border-radius: 12px;
        background: {COR_PRIMARIA};
        color: #FFFFFF;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 22px;
        flex-shrink: 0;
    }}

    .vf-brand-name {{
        font-size: 1.25rem;
        font-weight: 800;
        color: {COR_TEXTO};
        line-height: 1.1;
    }}

    .vf-brand-tag {{
        font-size: 0.78rem;
        color: {COR_TEXTO_SUAVE};
    }}

    .vf-user-card {{
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 10px 12px;
        border: 1px solid {COR_BORDA};
        border-radius: 12px;
        background: {COR_FUNDO};
        margin: 6px 0 10px 0;
    }}

    .vf-avatar {{
        width: 36px;
        height: 36px;
        border-radius: 50%;
        background: {COR_PRIMARIA};
        color: #FFFFFF;
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 700;
        flex-shrink: 0;
    }}

    .vf-user-name {{
        font-weight: 700;
        font-size: 0.92rem;
        color: {COR_TEXTO};
        line-height: 1.2;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }}

    .vf-user-role {{
        font-size: 0.76rem;
        color: {COR_TEXTO_SUAVE};
    }}

    .vf-nav-label {{
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: {COR_TEXTO_SUAVE};
        margin: 14px 0 6px 4px;
    }}

    /* Navegação lateral (radio estilizado como menu) */

    [data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] {{
        gap: 4px;
    }}

    [data-testid="stSidebar"] [data-testid="stRadio"] label {{
        width: 100%;
        padding: 9px 12px;
        border-radius: 10px;
        cursor: pointer;
        transition: background-color 0.15s ease;
    }}

    [data-testid="stSidebar"] [data-testid="stRadio"] label:hover {{
        background-color: {COR_PRIMARIA_CLARA};
    }}

    [data-testid="stSidebar"] [data-testid="stRadio"] label > div:first-child {{
        display: none;
    }}

    [data-testid="stSidebar"] [data-testid="stRadio"] label p {{
        font-size: 0.95rem;
        font-weight: 600;
    }}

    [data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {{
        background-color: {COR_PRIMARIA_CLARA};
    }}

    [data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p {{
        color: {COR_PRIMARIA_ESCURA};
        font-weight: 800;
    }}

    .vf-status-pill {{
        display: inline-flex;
        align-items: center;
        gap: 8px;
        font-size: 0.8rem;
        color: {COR_TEXTO_SUAVE};
        padding: 4px 4px;
    }}

    .vf-dot {{
        width: 9px;
        height: 9px;
        border-radius: 50%;
        display: inline-block;
    }}

    .vf-dot-ok {{ background: #2E9E6F; }}
    .vf-dot-erro {{ background: #D14343; }}

    /* ---------- Métricas (cards) ---------- */

    div[data-testid="stMetric"] {{
        background: #FFFFFF;
        border: 1px solid {COR_BORDA};
        border-radius: 14px;
        padding: 16px 18px;
        box-shadow: 0 1px 2px rgba(31, 45, 40, 0.04);
    }}

    div[data-testid="stMetric"] [data-testid="stMetricLabel"] p {{
        color: {COR_TEXTO_SUAVE};
        font-size: 0.85rem;
        font-weight: 600;
    }}

    div[data-testid="stMetric"] [data-testid="stMetricValue"] {{
        color: {COR_PRIMARIA_ESCURA};
        font-weight: 800;
    }}

    /* ---------- Cartões e formulários ---------- */

    div[data-testid="stForm"] {{
        border-radius: 14px;
        background: #FFFFFF;
        border: 1px solid {COR_BORDA};
        padding: 1.2rem 1.3rem;
    }}

    [data-testid="stExpander"] {{
        background: #FFFFFF;
        border: 1px solid {COR_BORDA} !important;
        border-radius: 14px !important;
        overflow: hidden;
    }}

    [data-testid="stExpander"] summary {{
        font-weight: 700;
    }}

    /* ---------- Campos ---------- */

    [data-testid="stWidgetLabel"] p {{
        font-weight: 600;
        font-size: 0.9rem;
        color: {COR_TEXTO};
    }}

    div[data-baseweb="input"],
    div[data-baseweb="select"] > div,
    div[data-baseweb="textarea"] {{
        border-radius: 10px !important;
    }}

    input::placeholder,
    textarea::placeholder {{
        color: #8A9B93 !important;
        opacity: 1 !important;
    }}

    /* ---------- Botões ---------- */

    .stButton button,
    .stFormSubmitButton button,
    .stDownloadButton button {{
        border-radius: 10px;
        font-weight: 700;
        padding: 0.5rem 1.1rem;
        transition: all 0.15s ease;
    }}

    .stButton button[kind="primary"],
    .stFormSubmitButton button[kind="primary"],
    .stFormSubmitButton button[kind="primaryFormSubmit"] {{
        background-color: {COR_PRIMARIA};
        border-color: {COR_PRIMARIA};
        color: #FFFFFF;
    }}

    .stButton button[kind="primary"]:hover,
    .stFormSubmitButton button[kind="primary"]:hover,
    .stFormSubmitButton button[kind="primaryFormSubmit"]:hover {{
        background-color: {COR_PRIMARIA_ESCURA};
        border-color: {COR_PRIMARIA_ESCURA};
    }}

    /* ---------- Abas e navegação horizontal ---------- */

    [data-testid="stTabs"] button[role="tab"] {{
        font-weight: 700;
        padding: 0.6rem 1.1rem;
    }}

    [data-testid="stTabs"] button[role="tab"] p {{
        font-size: 0.97rem;
        font-weight: 700;
    }}

    [data-testid="stTabs"] [data-baseweb="tab-list"] {{
        gap: 4px;
        border-bottom: 1px solid {COR_BORDA};
    }}

    [data-testid="stMain"] [data-testid="stRadio"] [role="radiogroup"][aria-orientation="horizontal"],
    [data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"] {{
        gap: 8px;
    }}

    /* ---------- Navegação por seções (aparência de abas) ---------- */

    [class*="st-key-nav_"] [data-testid="stRadio"] [role="radiogroup"] {{
        gap: 4px;
        border-bottom: 1px solid {COR_BORDA};
        flex-wrap: wrap;
    }}

    [class*="st-key-nav_"] [data-testid="stRadio"] label {{
        padding: 0.55rem 1.1rem;
        margin: 0;
        border-bottom: 3px solid transparent;
        border-radius: 8px 8px 0 0;
        cursor: pointer;
        transition: background-color 0.15s ease;
    }}

    [class*="st-key-nav_"] [data-testid="stRadio"] label:hover {{
        background-color: {COR_PRIMARIA_CLARA};
    }}

    [class*="st-key-nav_"] [data-testid="stRadio"] label > div:first-child {{
        display: none;
    }}

    [class*="st-key-nav_"] [data-testid="stRadio"] label p {{
        font-size: 0.97rem;
        font-weight: 700;
        color: {COR_TEXTO_SUAVE};
    }}

    [class*="st-key-nav_"] [data-testid="stRadio"] label:has(input:checked) {{
        border-bottom-color: {COR_PRIMARIA};
    }}

    [class*="st-key-nav_"] [data-testid="stRadio"] label:has(input:checked) p {{
        color: {COR_PRIMARIA_ESCURA};
    }}

    /* ---------- Tabelas ---------- */

    [data-testid="stDataFrame"] {{
        border: 1px solid {COR_BORDA};
        border-radius: 12px;
        overflow: hidden;
    }}

    /* ---------- Alertas ---------- */

    [data-testid="stAlert"] {{
        border-radius: 12px;
    }}

    /* ---------- Estado vazio ---------- */

    .vf-empty {{
        text-align: center;
        padding: 2.2rem 1rem;
        border: 1px dashed {COR_BORDA};
        border-radius: 14px;
        background: #FFFFFF;
        color: {COR_TEXTO_SUAVE};
    }}

    .vf-empty-icon {{
        font-size: 2rem;
        margin-bottom: 4px;
    }}

    /* ---------- Login ---------- */

    .vf-login-brand {{
        text-align: center;
        margin-bottom: 0.4rem;
    }}

    .vf-login-logo {{
        width: 64px;
        height: 64px;
        border-radius: 18px;
        background: {COR_PRIMARIA};
        color: #FFFFFF;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-size: 32px;
        margin-bottom: 12px;
    }}

    .vf-login-title {{
        font-size: 2rem;
        font-weight: 800;
        color: {COR_TEXTO};
        margin: 0;
    }}

    .vf-login-subtitle {{
        color: {COR_TEXTO_SUAVE};
        margin: 2px 0 0 0;
    }}

    .vf-login-footer {{
        text-align: center;
        color: {COR_TEXTO_SUAVE};
        font-size: 0.8rem;
        margin-top: 1.2rem;
    }}

    /* ---------- Ficha do animal ---------- */

    .vf-ficha-topo {{
        text-align: center;
        padding: 6px 0 10px 0;
    }}

    .vf-ficha-foto {{
        width: 132px;
        height: 132px;
        border-radius: 50%;
        object-fit: cover;
        border: 4px solid {COR_PRIMARIA_CLARA};
        display: block;
        margin: 0 auto 10px auto;
    }}

    .vf-ficha-foto-vazia {{
        width: 132px;
        height: 132px;
        border-radius: 50%;
        background: {COR_PRIMARIA_CLARA};
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 58px;
        margin: 0 auto 10px auto;
    }}

    .vf-ficha-nome {{
        font-size: 1.6rem;
        font-weight: 800;
        color: {COR_TEXTO};
        line-height: 1.2;
        margin: 0;
    }}

    .vf-ficha-sub {{
        color: {COR_TEXTO_SUAVE};
        font-size: 0.92rem;
        margin: 2px 0 8px 0;
    }}

    .vf-badge {{
        display: inline-block;
        padding: 2px 11px;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 700;
    }}

    .vf-badge-ok {{ background: #E3F4EC; color: #17694C; }}
    .vf-badge-neutro {{ background: #ECEFED; color: #4C5C54; }}
    .vf-badge-info {{ background: #E5EEF8; color: #285A94; }}

    .vf-ficha-grid {{
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 14px 16px;
        margin-top: 10px;
        padding-top: 14px;
        border-top: 1px solid {COR_BORDA};
    }}

    .vf-ficha-linha {{
        display: flex;
        gap: 10px;
        align-items: flex-start;
        min-width: 0;
    }}

    .vf-ficha-ico {{
        font-size: 1.1rem;
        line-height: 1.4;
    }}

    .vf-ficha-rot {{
        font-size: 0.7rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: {COR_TEXTO_SUAVE};
    }}

    .vf-ficha-val {{
        font-size: 0.93rem;
        font-weight: 600;
        color: {COR_TEXTO};
        overflow-wrap: anywhere;
    }}

    .vf-ficha-secao {{
        margin-top: 16px;
        padding-top: 14px;
        border-top: 1px solid {COR_BORDA};
    }}

    .vf-ficha-secao-titulo {{
        font-size: 0.95rem;
        font-weight: 800;
        color: {COR_TEXTO};
        margin-bottom: 8px;
    }}

    .vf-chip {{
        display: inline-block;
        padding: 3px 11px;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 700;
        margin: 0 6px 6px 0;
    }}

    .vf-chip-ok {{ background: #E3F4EC; color: #17694C; }}
    .vf-chip-atencao {{ background: #FFF1D6; color: #8A5A00; }}
    .vf-chip-perigo {{ background: #FBE3E3; color: #A02828; }}

    /* ---------- Atalhos da página inicial ---------- */

    .vf-greeting {{
        font-size: 1.9rem;
        font-weight: 800;
        color: {COR_TEXTO};
        margin: 0;
    }}

    .vf-greeting-sub {{
        color: {COR_TEXTO_SUAVE};
        margin: 2px 0 0 0;
    }}
</style>
"""

_CSS_LOGIN = """
<style>
    [data-testid="stSidebar"],
    [data-testid="stSidebarCollapsedControl"],
    [data-testid="collapsedControl"] {
        display: none;
    }
</style>
"""


def aplicar_estilo(pagina_login=False):
    """Injeta o CSS global. Na tela de login, oculta o menu lateral."""

    st.markdown(_CSS, unsafe_allow_html=True)

    if pagina_login:
        st.markdown(_CSS_LOGIN, unsafe_allow_html=True)


# ==========================================
# COMPONENTES
# ==========================================

def cabecalho_pagina(icone, titulo, subtitulo=""):
    """Cabeçalho padrão das telas: ícone, título e descrição curta."""

    subtitulo_html = (
        f'<p class="vf-page-subtitle">{html.escape(subtitulo)}</p>'
        if subtitulo
        else ""
    )

    st.markdown(
        f"""
        <div class="vf-page-header">
            <div class="vf-page-icon">{html.escape(icone)}</div>
            <div>
                <p class="vf-page-title">{html.escape(titulo)}</p>
                {subtitulo_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.write("")


def titulo_secao(titulo, legenda=""):
    """Título de seção com legenda opcional."""

    st.markdown(
        f'<p class="vf-section-title">{html.escape(titulo)}</p>',
        unsafe_allow_html=True
    )

    if legenda:
        st.markdown(
            f'<p class="vf-section-caption">{html.escape(legenda)}</p>',
            unsafe_allow_html=True
        )


def estado_vazio(icone, mensagem):
    """Aviso amigável quando não há registros para mostrar."""

    st.markdown(
        f"""
        <div class="vf-empty">
            <div class="vf-empty-icon">{html.escape(icone)}</div>
            <div>{html.escape(mensagem)}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def marca_lateral():
    """Logotipo e nome do sistema no topo do menu lateral."""

    st.markdown(
        """
        <div class="vf-brand">
            <div class="vf-brand-logo">🐾</div>
            <div>
                <div class="vf-brand-name">VetFlow</div>
                <div class="vf-brand-tag">Gestão veterinária</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


def cartao_usuario(nome, perfil):
    """Cartão com as iniciais, o nome e o perfil do usuário logado."""

    partes = [parte for parte in str(nome).split() if parte]
    iniciais = "".join(parte[0] for parte in partes[:2]).upper() or "?"

    rotulos = {
        "ADMIN": "Administrador",
        "FUNCIONARIO": "Funcionário"
    }

    st.markdown(
        f"""
        <div class="vf-user-card">
            <div class="vf-avatar">{html.escape(iniciais)}</div>
            <div style="min-width:0;">
                <div class="vf-user-name">{html.escape(str(nome))}</div>
                <div class="vf-user-role">
                    {html.escape(rotulos.get(perfil, str(perfil).title()))}
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


def rotulo_menu(texto):
    """Pequeno rótulo de grupo no menu lateral."""

    st.markdown(
        f'<div class="vf-nav-label">{html.escape(texto)}</div>',
        unsafe_allow_html=True
    )


def indicador_conexao(conectado):
    """Indicador discreto do estado da conexão com o banco."""

    classe = "vf-dot-ok" if conectado else "vf-dot-erro"
    texto = "Banco de dados conectado" if conectado else "Banco de dados offline"

    st.markdown(
        f"""
        <div class="vf-status-pill">
            <span class="vf-dot {classe}"></span>{texto}
        </div>
        """,
        unsafe_allow_html=True
    )


# ==========================================
# ROTULAGEM DE STATUS (apenas exibição)
# ==========================================

_STATUS_CONSULTA = {
    "AGENDADA": "🟡 Agendada",
    "REALIZADA": "🟢 Realizada",
    "CANCELADA": "🔴 Cancelada"
}


def rotulo_status_consulta(status):
    """Texto de exibição, com marcador de cor, para o status da consulta."""

    return _STATUS_CONSULTA.get(
        str(status).upper(),
        str(status).capitalize()
    )


# ==========================================
# NAVEGAÇÃO ENTRE SEÇÕES DE UMA TELA
# ==========================================

def navegacao_secoes(opcoes, chave):
    """
    Navegação com aparência de abas. Diferente de st.tabs, o valor fica
    em st.session_state[chave], o que permite trocar de seção por código
    (por exemplo, o botão "Editar" que leva à seção de edição).
    Somente a seção escolhida é executada.
    """

    with st.container(key=f"nav_{chave}"):

        return st.radio(
            "Seção",
            opcoes,
            horizontal=True,
            label_visibility="collapsed",
            key=chave
        )


def manter_estado(*chaves):
    """
    Preserva valores de campos (como a caixa de pesquisa) enquanto o
    usuário passa por outra seção da mesma tela. Sem isso, o Streamlit
    descarta o valor de campos que não foram desenhados na execução.
    """

    for chave in chaves:

        if chave in st.session_state:
            st.session_state[chave] = st.session_state[chave]
