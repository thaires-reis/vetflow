
import streamlit as st

from database import test_connection
from auth import autenticar_usuario

from pages.tutores import render_tutores
from pages.animais import render_animais
from pages.veterinarios import render_veterinarios
from pages.consultas import render_consultas
from pages.atendimentos import render_atendimentos


# ==========================================
# CONFIGURAÇÃO DA PÁGINA
# ==========================================

st.set_page_config(
    page_title="VetFlow | Gestão Veterinária",
    page_icon="🐾",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# ESTILO VISUAL
# ==========================================

st.markdown("""
    <style>

        @import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"] {
            font-family: 'Nunito', sans-serif;
        }

        /* CORES GERAIS */

        .stApp {
            background-color: #F7FAF8;
            color: #34443D !important;
        }

        [data-testid="stAppViewContainer"] {
            background-color: #F7FAF8;
            color: #34443D !important;
        }

        p, label, span, li, div {
            color: inherit;
        }

        .stMarkdown,
        .stCaption {
            color: #34443D !important;
        }

        /* TÍTULOS */

        h1, h2, h3, h4 {
            color: #315C4C !important;
            font-weight: 800 !important;
        }

        /* MENU LATERAL */

        [data-testid="stSidebar"] {
            background-color: #E8F3EE;
        }

        [data-testid="stSidebar"] * {
            color: #315C4C !important;
        }

        /* RÓTULOS DOS CAMPOS */

        [data-testid="stWidgetLabel"] p {
            color: #34443D !important;
            font-size: 15px !important;
            font-weight: 700 !important;
            opacity: 1 !important;
        }

        [data-testid="stWidgetLabel"] p strong {
            color: #34443D !important;
            font-weight: 800 !important;
        }

        [data-testid="stWidgetLabel"] {
            opacity: 1 !important;
        }

        /* INDICADORES DE VALIDAÇÃO */

        [data-testid="stWidgetLabel"] p span {
            opacity: 1 !important;
            font-weight: 800 !important;
        }

        /* CAMPOS DE TEXTO */

        input,
        textarea {
            background-color: #FFFFFF !important;
            color: #34443D !important;
            font-family: 'Nunito', sans-serif !important;
        }

        input::placeholder,
        textarea::placeholder {
            color: #84948B !important;
            opacity: 1 !important;
        }

        /* CAMPOS DESABILITADOS */

        div[data-testid="stTextInput"] input:disabled {
            color: #34443D !important;
            -webkit-text-fill-color: #34443D !important;
            opacity: 1 !important;
            background-color: #F1F6F3 !important;
            cursor: not-allowed;
        }

        div[data-testid="stTextInput"] input:disabled::placeholder {
            color: #84948B !important;
            -webkit-text-fill-color: #84948B !important;
            opacity: 1 !important;
        }

        /* AUTOPREENCHIMENTO DO CHROME */

        input:-webkit-autofill,
        input:-webkit-autofill:hover,
        input:-webkit-autofill:focus,
        input:-webkit-autofill:active,
        textarea:-webkit-autofill,
        textarea:-webkit-autofill:hover,
        textarea:-webkit-autofill:focus,
        textarea:-webkit-autofill:active {
            -webkit-text-fill-color: #34443D !important;
            -webkit-box-shadow: 0 0 0 1000px #FFFFFF inset !important;
            box-shadow: 0 0 0 1000px #FFFFFF inset !important;
            caret-color: #34443D !important;
            transition: background-color 999999s ease-in-out 0s;
        }

        /* TEXTOS AUXILIARES */

        [data-testid="stTooltipIcon"] {
            opacity: 0.8;
        }

        [data-testid="stCaptionContainer"] p {
            color: #60746A !important;
            font-size: 13px !important;
        }

        /* MÉTRICAS */

        div[data-testid="stMetric"] {
            background-color: #FFFFFF;
            border: 1px solid #E1EBE5;
            padding: 15px;
            border-radius: 12px;
        }

        div[data-testid="stMetric"] label,
        div[data-testid="stMetric"] [data-testid="stMetricValue"] {
            color: #315C4C !important;
        }

        /* BOTÕES */

        .stButton button,
        .stFormSubmitButton button {
            font-family: 'Nunito', sans-serif !important;
            font-weight: 700 !important;
            border-radius: 8px;
        }

        /* RADIO */

        [data-testid="stRadio"] label,
        [data-testid="stRadio"] label p,
        [data-testid="stRadio"] label span {
            color: #34443D !important;
            opacity: 1 !important;
        }

        [data-testid="stRadio"] div[role="radiogroup"] {
            color: #34443D !important;
        }

        /* ABAS */

        [data-testid="stTabs"] button[data-baseweb="tab"],
        [data-testid="stTabs"] button[role="tab"] {
            color: #315C4C !important;
            -webkit-text-fill-color: #315C4C !important;
            opacity: 1 !important;
            font-weight: 800 !important;
        }

        [data-testid="stTabs"] button[data-baseweb="tab"] *,
        [data-testid="stTabs"] button[role="tab"] * {
            color: #315C4C !important;
            -webkit-text-fill-color: #315C4C !important;
            opacity: 1 !important;
            font-weight: 700 !important;
        }

        [data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="false"],
        [data-testid="stTabs"] button[role="tab"][aria-selected="false"] {
            color: #315C4C !important;
            -webkit-text-fill-color: #315C4C !important;
            opacity: 1 !important;
        }

        [data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="false"] *,
        [data-testid="stTabs"] button[role="tab"][aria-selected="false"] * {
            color: #315C4C !important;
            -webkit-text-fill-color: #315C4C !important;
            opacity: 1 !important;
        }

        [data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"],
        [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
            color: #244A3B !important;
            -webkit-text-fill-color: #244A3B !important;
            opacity: 1 !important;
        }

        [data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] *,
        [data-testid="stTabs"] button[role="tab"][aria-selected="true"] * {
            color: #244A3B !important;
            -webkit-text-fill-color: #244A3B !important;
            opacity: 1 !important;
        }

        [data-testid="stTabs"] button[data-baseweb="tab"]:hover,
        [data-testid="stTabs"] button[data-baseweb="tab"]:hover *,
        [data-testid="stTabs"] button[role="tab"]:hover,
        [data-testid="stTabs"] button[role="tab"]:hover * {
            color: #244A3B !important;
            -webkit-text-fill-color: #244A3B !important;
            opacity: 1 !important;
        }

        /* DIVISORES */

        hr {
            border-color: #DCE8E1 !important;
        }

        /* EXPANSORES */

        [data-testid="stExpander"] {
            border: 1px solid #DCE8E1 !important;
            border-radius: 10px !important;
            background-color: #FFFFFF !important;
            overflow: hidden;
        }

        [data-testid="stExpander"] details > summary {
            background-color: #E8F3EE !important;
            color: #315C4C !important;
            font-weight: 800 !important;
            opacity: 1 !important;
        }

        [data-testid="stExpander"] details > summary p,
        [data-testid="stExpander"] details > summary span {
            color: #315C4C !important;
            font-weight: 800 !important;
            opacity: 1 !important;
        }

        [data-testid="stExpander"] details > summary:hover {
            background-color: #DCECE3 !important;
        }

        [data-testid="stExpander"] details[open] > summary {
            border-bottom: 1px solid #DCE8E1 !important;
        }

        [data-testid="stExpander"] [data-testid="stExpanderDetails"] {
            background-color: #FFFFFF !important;
        }

        /* TABELAS */

        [data-testid="stDataFrame"] {
            border: 1px solid #E1EBE5;
            border-radius: 10px;
        }

    </style>
""", unsafe_allow_html=True)


# ==========================================
# CONTROLE DA SESSÃO
# ==========================================

if "usuario" not in st.session_state:
    st.session_state["usuario"] = None


# ==========================================
# TELA DE LOGIN
# ==========================================

if st.session_state["usuario"] is None:

    st.markdown("<br><br>", unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 1.2, 1])

    with col2:

        st.markdown(
            """
            <div style="text-align: center;">
                <h1 style="font-size: 42px;">🐾 VetFlow</h1>
                <p style="font-size: 17px; color: #60746A;">
                    Sistema de Gestão Veterinária
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.divider()

        st.subheader("Acesso ao sistema")

        st.write("Entre com seu e-mail e sua senha.")

        with st.form("form_login"):

            email = st.text_input(
                "E-mail",
                placeholder="Digite seu e-mail"
            )

            senha = st.text_input(
                "Senha",
                type="password",
                placeholder="Digite sua senha"
            )

            entrar = st.form_submit_button(
                "Entrar",
                use_container_width=True
            )

            if entrar:

                if not email.strip() or not senha:
                    st.warning(
                        "Informe seu e-mail e sua senha."
                    )

                else:
                    try:
                        usuario = autenticar_usuario(
                            email,
                            senha
                        )

                        if usuario:
                            st.session_state["usuario"] = usuario
                            st.rerun()

                        else:
                            st.error(
                                "E-mail ou senha inválidos, "
                                "ou usuário sem acesso ao sistema."
                            )

                    except Exception:
                        st.error(
                            "Não foi possível validar o acesso. "
                            "Verifique a conexão com o banco de dados."
                        )

    st.stop()


# ==========================================
# VERIFICAÇÃO DA CONEXÃO
# ==========================================

try:
    conexao_ok = test_connection()
except Exception:
    conexao_ok = False


# ==========================================
# USUÁRIO LOGADO
# ==========================================

usuario_logado = st.session_state["usuario"]


# ==========================================
# MENU LATERAL
# ==========================================

st.sidebar.title("🐾 VetFlow")

st.sidebar.caption(
    "Sistema de Gestão Veterinária"
)

st.sidebar.divider()

st.sidebar.success(
    f"Olá, {usuario_logado['nome']}!"
)

st.sidebar.caption(
    f"Perfil: {usuario_logado['perfil']}"
)

if st.sidebar.button(
    "Sair",
    use_container_width=True
):
    st.session_state["usuario"] = None
    st.rerun()

st.sidebar.divider()

pagina = st.sidebar.radio(
    "Navegação",
    [
        "🏠 Início",
        "👥 Tutores",
        "🐶 Animais",
        "🩺 Veterinários",
        "📅 Consultas",
        "📋 Atendimentos"
    ]
)

st.sidebar.divider()

if conexao_ok:
    st.sidebar.success("Banco de dados conectado")
else:
    st.sidebar.error("Banco de dados desconectado")


# ==========================================
# PÁGINA INICIAL
# ==========================================

if pagina == "🏠 Início":

    st.title("Bem-vindo ao VetFlow! 🐾")

    st.write(
        "Sistema de gestão para clínicas veterinárias."
    )

    st.divider()

    st.subheader("Painel de controle")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Sistema", "Online")

    with col2:
        st.metric(
            "Banco de dados",
            "Conectado" if conexao_ok else "Desconectado"
        )

    with col3:
        st.metric("Módulos", "6")

    st.divider()

    st.info(
        "Selecione uma opção no menu lateral para começar."
    )


# ==========================================
# GESTÃO DE TUTORES
# ==========================================

elif pagina == "👥 Tutores":

    if conexao_ok:
        render_tutores()
    else:
        st.error(
            "Não foi possível acessar o banco de dados. "
            "Verifique a conexão antes de continuar."
        )


# ==========================================
# GESTÃO DE ANIMAIS
# ==========================================

elif pagina == "🐶 Animais":

    if conexao_ok:
        render_animais()
    else:
        st.error(
            "Não foi possível acessar o banco de dados. "
            "Verifique a conexão antes de continuar."
        )


# ==========================================
# GESTÃO DE VETERINÁRIOS
# ==========================================

elif pagina == "🩺 Veterinários":

    if conexao_ok:
        render_veterinarios()
    else:
        st.error(
            "Não foi possível acessar o banco de dados. "
            "Verifique a conexão antes de continuar."
        )


# ==========================================
# GESTÃO DE CONSULTAS
# ==========================================

elif pagina == "📅 Consultas":

    if conexao_ok:
        render_consultas()
    else:
        st.error(
            "Não foi possível acessar o banco de dados. "
            "Verifique a conexão antes de continuar."
        )


# ==========================================
# GESTÃO DE ATENDIMENTOS
# ==========================================

elif pagina == "📋 Atendimentos":

    if conexao_ok:
        render_atendimentos()
    else:
        st.error(
            "Não foi possível acessar o banco de dados. "
            "Verifique a conexão antes de continuar."
        )


# ==========================================
# DEMAIS MÓDULOS
# ==========================================

else:

    st.title(pagina)

    st.info(
        "Esta área será desenvolvida nas próximas etapas."
    )
