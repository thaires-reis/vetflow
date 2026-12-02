from datetime import datetime

import pandas as pd
import streamlit as st

from sqlalchemy import text

from database import get_engine
from ui import titulo_secao, estado_vazio, rotulo_status_consulta


# ==========================================
# CONSULTAS DE LEITURA PARA O PAINEL
# ==========================================

def carregar_resumo():

    with get_engine().connect() as conexao:

        resumo = conexao.execute(
            text("""
                SELECT
                    (
                        SELECT COUNT(*)
                        FROM consultas
                        WHERE status = 'AGENDADA'
                          AND data_hora::date = CURRENT_DATE
                    ) AS consultas_hoje,
                    (
                        SELECT COUNT(*)
                        FROM consultas
                        WHERE status = 'AGENDADA'
                          AND data_hora >= NOW()
                    ) AS proximas,
                    (
                        SELECT COUNT(*)
                        FROM animais
                        WHERE status_paciente = 'Ativo'
                    ) AS animais_ativos,
                    (
                        SELECT COUNT(*)
                        FROM tutores
                    ) AS tutores
            """)
        ).mappings().first()

    return dict(resumo)


def carregar_proximas_consultas(limite=8):

    with get_engine().connect() as conexao:

        resultado = conexao.execute(
            text("""
                SELECT
                    c.data_hora,
                    a.nome AS animal,
                    t.nome AS tutor,
                    v.nome AS veterinario,
                    c.tipo_consulta,
                    c.status
                FROM consultas c
                INNER JOIN animais a
                    ON a.id_animal = c.id_animal
                INNER JOIN tutores t
                    ON t.id_tutor = a.id_tutor
                INNER JOIN veterinarios v
                    ON v.id_veterinario = c.id_veterinario
                WHERE c.status = 'AGENDADA'
                  AND c.data_hora >= date_trunc('day', NOW())
                ORDER BY c.data_hora
                LIMIT :limite
            """),
            {"limite": limite}
        )

        return pd.DataFrame(
            resultado.fetchall(),
            columns=resultado.keys()
        )


# ==========================================
# NAVEGAÇÃO POR ATALHOS
# ==========================================

def ir_para(pagina):
    st.session_state["pagina"] = pagina


# ==========================================
# TELA INICIAL
# ==========================================

def saudacao():

    hora = datetime.now().hour

    if hora < 12:
        return "Bom dia"

    if hora < 18:
        return "Boa tarde"

    return "Boa noite"


def render_inicio(usuario, conexao_ok):

    primeiro_nome = str(usuario["nome"]).split()[0]

    st.markdown(
        f"""
        <p class="vf-greeting">{saudacao()}, {primeiro_nome}! 👋</p>
        <p class="vf-greeting-sub">
            Aqui está o resumo da clínica para hoje,
            {datetime.now().strftime("%d/%m/%Y")}.
        </p>
        """,
        unsafe_allow_html=True
    )

    st.write("")

    if not conexao_ok:

        st.error(
            "Não foi possível acessar o banco de dados. "
            "Verifique a conexão para visualizar o resumo."
        )

        return

    # --------------------------------------
    # INDICADORES
    # --------------------------------------

    try:
        resumo = carregar_resumo()
    except Exception as erro:
        st.error(f"Não foi possível carregar o resumo: {erro}")
        return

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Consultas hoje", resumo["consultas_hoje"])

    with col2:
        st.metric("Próximas consultas", resumo["proximas"])

    with col3:
        st.metric("Animais ativos", resumo["animais_ativos"])

    with col4:
        st.metric("Tutores cadastrados", resumo["tutores"])

    st.write("")

    # --------------------------------------
    # ATALHOS
    # --------------------------------------

    titulo_secao("Acesso rápido")

    atalhos = [
        ("📅 Agendar consulta", "📅 Consultas"),
        ("📋 Registrar atendimento", "📋 Atendimentos"),
        ("🐶 Cadastrar animal", "🐶 Animais"),
        ("👥 Cadastrar tutor", "👥 Tutores"),
    ]

    colunas = st.columns(len(atalhos))

    for coluna, (rotulo, destino) in zip(colunas, atalhos):

        with coluna:

            st.button(
                rotulo,
                key=f"atalho_{destino}",
                use_container_width=True,
                on_click=ir_para,
                args=(destino,)
            )

    st.write("")

    # --------------------------------------
    # PRÓXIMAS CONSULTAS
    # --------------------------------------

    titulo_secao(
        "Próximas consultas",
        "Consultas agendadas a partir de hoje, em ordem cronológica."
    )

    try:
        proximas = carregar_proximas_consultas()
    except Exception as erro:
        st.error(f"Não foi possível carregar a agenda: {erro}")
        return

    if proximas.empty:

        estado_vazio(
            "📅",
            "Nenhuma consulta agendada a partir de hoje."
        )

        return

    tabela = pd.DataFrame({
        "Data e hora": proximas["data_hora"],
        "Animal": proximas["animal"],
        "Tutor": proximas["tutor"],
        "Veterinário": proximas["veterinario"],
        "Tipo": proximas["tipo_consulta"].map(
            lambda tipo: "Retorno" if tipo == "RETORNO" else "Inicial"
        ),
        "Status": proximas["status"].map(rotulo_status_consulta)
    })

    st.dataframe(
        tabela,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Data e hora": st.column_config.DatetimeColumn(
                "Data e hora",
                format="DD/MM/YYYY HH:mm"
            )
        }
    )
