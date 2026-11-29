
import streamlit as st
from database import test_connection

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
# TESTE DE CONEXÃO COM O BANCO
# ==========================================

try:
    test_connection()
    st.success("Conexão com o banco de dados estabelecida!")
except Exception as e:
    st.error(f"Não foi possível conectar ao banco de dados: {e}")


# ==========================================
# IDENTIDADE VISUAL
# ==========================================

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Nunito', sans-serif;
    }

    .stApp {
        background-color: #F7F9F7;
    }

    [data-testid="stSidebar"] {
        background-color: #EAF3ED;
        border-right: 1px solid #DCE9DF;
    }

    [data-testid="stSidebar"] * {
        color: #345B4B;
    }

    .brand {
        font-size: 27px;
        font-weight: 800;
        color: #397A62;
        margin-bottom: 0;
    }

    .subtitle {
        color: #496657;
        font-size: 13px;
        margin-top: -5px;
    }

    .welcome {
        background: linear-gradient(120deg, #E5F2E9, #E7F0F7);
        padding: 30px;
        border-radius: 18px;
        margin: 10px 0 25px 0;
    }

    .welcome h2 {
        color: #345B4B !important;
        font-size: 27px;
        font-weight: 800;
        margin-bottom: 8px;
    }

    .welcome p {
        color: #496657 !important;
        font-size: 15px;
        margin-bottom: 0;
    }

    .metric-card {
        background-color: #FFFFFF;
        padding: 20px;
        border-radius: 15px;
        border: 1px solid #E0E9E2;
        box-shadow: 0 2px 8px rgba(50, 80, 60, 0.05);
        min-height: 105px;
    }

    .metric-label {
        color: #496657 !important;
        font-size: 14px;
        font-weight: 700;
    }

    .metric-value {
        color: #2F604B !important;
        font-size: 29px;
        font-weight: 800;
        margin-top: 5px;
    }

    h1, h2, h3,
    [data-testid="stMarkdownContainer"] h1,
    [data-testid="stMarkdownContainer"] h2,
    [data-testid="stMarkdownContainer"] h3 {
        color: #345B4B !important;
    }

    [data-testid="stHeading"] {
        color: #345B4B !important;
    }

    [data-testid="stMarkdownContainer"] p {
        color: #496657;
    }

    div.stButton > button {
        background-color: #397A62;
        color: #FFFFFF !important;
        border-radius: 10px;
        border: none;
        padding: 10px 20px;
        font-weight: 700;
        transition: all 0.2s ease;
    }

    div.stButton > button:hover {
        background-color: #2F6651;
        color: #FFFFFF !important;
        border: none;
        transform: translateY(-2px);
    }

    [data-testid="stAlert"] {
        border-radius: 12px;
    }

    hr {
        border-color: #DCE9DF;
    }

</style>
""", unsafe_allow_html=True)


# ==========================================
# MENU LATERAL
# ==========================================

paginas = [
    "🏠 Início",
    "👥 Tutores",
    "🐶 Animais",
    "🩺 Veterinários",
    "📅 Consultas",
    "📋 Atendimentos"
]

if "pagina" not in st.session_state:
    st.session_state["pagina"] = "🏠 Início"

with st.sidebar:

    st.markdown(
        '<p class="brand">🐾 VetFlow</p>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<p class="subtitle">Gestão veterinária com cuidado</p>',
        unsafe_allow_html=True
    )

    st.divider()

    st.markdown("### MENU PRINCIPAL")

    pagina = st.radio(
        "Navegação",
        paginas,
        key="pagina",
        label_visibility="collapsed"
    )

    st.divider()

    st.caption("VetFlow • Sistema de Gestão Veterinária")
    st.caption("Versão 1.0")


# ==========================================
# TELA INICIAL
# ==========================================

if pagina == "🏠 Início":

    st.markdown("""
    <div class="welcome">
        <h2>Olá! Seja bem-vindo ao VetFlow 🐾</h2>
        <p>
            Tudo o que sua clínica precisa para organizar a rotina
            e cuidar melhor dos seus pacientes.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.subheader("Visão geral")

    col1, col2, col3, col4 = st.columns(4)

    indicadores = [
        (col1, "👥 Tutores cadastrados", "30"),
        (col2, "🐶 Animais cadastrados", "60"),
        (col3, "🩺 Veterinários", "10"),
        (col4, "📅 Consultas registradas", "100")
    ]

    for coluna, titulo, valor in indicadores:

        with coluna:

            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">{titulo}</div>
                <div class="metric-value">{valor}</div>
            </div>
            """, unsafe_allow_html=True)

    st.write("")

    st.subheader("Acesso rápido")

    st.write("Escolha uma área para começar:")

    c1, c2, c3 = st.columns(3)

    with c1:
        if st.button(
            "👥 Gerenciar tutores",
            use_container_width=True
        ):
            st.session_state["pagina"] = "👥 Tutores"
            st.rerun()

    with c2:
        if st.button(
            "🐶 Gerenciar animais",
            use_container_width=True
        ):
            st.session_state["pagina"] = "🐶 Animais"
            st.rerun()

    with c3:
        if st.button(
            "📅 Consultas",
            use_container_width=True
        ):
            st.session_state["pagina"] = "📅 Consultas"
            st.rerun()

    st.write("")

    st.info(
        "Os indicadores desta primeira versão são demonstrativos. "
        "Na próxima etapa, vamos conectá-los ao banco de dados."
    )


# ==========================================
# DEMAIS TELAS
# ==========================================

else:

    st.title(pagina)

    st.info(
        "Esta área será desenvolvida nas próximas etapas."
    )
