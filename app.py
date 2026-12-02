import streamlit as st

from database import test_connection
from auth import autenticar_usuario
from ui import (
    aplicar_estilo,
    marca_lateral,
    cartao_usuario,
    rotulo_menu,
    indicador_conexao
)

from pages.inicio import render_inicio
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
# CONTROLE DA SESSÃO
# ==========================================

if "usuario" not in st.session_state:
    st.session_state["usuario"] = None


# ==========================================
# ESTILO VISUAL
# ==========================================

aplicar_estilo(pagina_login=st.session_state["usuario"] is None)


# ==========================================
# TELA DE LOGIN
# ==========================================

if st.session_state["usuario"] is None:

    st.write("")
    st.write("")

    col1, col2, col3 = st.columns([1, 1.1, 1])

    with col2:

        st.markdown(
            """
            <div class="vf-login-brand">
                <div class="vf-login-logo">🐾</div>
                <p class="vf-login-title">VetFlow</p>
                <p class="vf-login-subtitle">
                    Sistema de Gestão Veterinária
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.write("")

        with st.container(border=True):

            st.subheader("Acesse sua conta")

            st.caption(
                "Entre com seu e-mail e sua senha para continuar."
            )

            with st.form("form_login", border=False):

                email = st.text_input(
                    "E-mail",
                    placeholder="nome@clinica.com.br"
                )

                senha = st.text_input(
                    "Senha",
                    type="password",
                    placeholder="Digite sua senha"
                )

                entrar = st.form_submit_button(
                    "Entrar",
                    type="primary",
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

        st.markdown(
            """
            <p class="vf-login-footer">
                VetFlow · Projeto Integrador · FATEC Americana
            </p>
            """,
            unsafe_allow_html=True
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

PAGINAS = [
    "🏠 Início",
    "👥 Tutores",
    "🐶 Animais",
    "🩺 Veterinários",
    "📅 Consultas",
    "📋 Atendimentos"
]

with st.sidebar:

    marca_lateral()

    cartao_usuario(
        usuario_logado["nome"],
        usuario_logado["perfil"]
    )

    rotulo_menu("Menu")

    pagina = st.radio(
        "Navegação",
        PAGINAS,
        key="pagina",
        label_visibility="collapsed"
    )

    st.divider()

    if st.button(
        "↩ Sair",
        use_container_width=True
    ):
        st.session_state["usuario"] = None
        st.session_state.pop("pagina", None)
        st.rerun()

    indicador_conexao(conexao_ok)


# ==========================================
# CONTEÚDO
# ==========================================

MENSAGEM_SEM_BANCO = (
    "Não foi possível acessar o banco de dados. "
    "Verifique a conexão antes de continuar."
)

if pagina == "🏠 Início":

    render_inicio(usuario_logado, conexao_ok)

elif not conexao_ok:

    st.error(MENSAGEM_SEM_BANCO)

elif pagina == "👥 Tutores":

    render_tutores()

elif pagina == "🐶 Animais":

    render_animais()

elif pagina == "🩺 Veterinários":

    render_veterinarios()

elif pagina == "📅 Consultas":

    render_consultas()

elif pagina == "📋 Atendimentos":

    render_atendimentos()
