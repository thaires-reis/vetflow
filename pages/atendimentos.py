
import streamlit as st
import pandas as pd

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from database import get_engine


# ==========================================
# CONFIGURAÇÕES
# ==========================================

STATUS_CONSULTA_AGENDADA = "AGENDADA"


# ==========================================
# CARREGAR CONSULTAS DISPONÍVEIS
# ==========================================

def carregar_consultas_disponiveis():

    query = text("""
        SELECT
            c.id_consulta,
            c.data_hora,
            c.tipo_consulta,
            c.motivo,
            a.id_animal,
            a.nome AS nome_animal,
            a.especie,
            t.nome AS nome_tutor,
            v.nome AS nome_veterinario,
            v.crmv

        FROM consultas c

        INNER JOIN animais a
            ON a.id_animal = c.id_animal

        INNER JOIN tutores t
            ON t.id_tutor = a.id_tutor

        INNER JOIN veterinarios v
            ON v.id_veterinario = c.id_veterinario

        WHERE c.status = :status

          AND NOT EXISTS (
              SELECT 1
              FROM atendimentos at
              WHERE at.id_consulta = c.id_consulta
          )

        ORDER BY c.data_hora ASC
    """)

    try:
        with get_engine().connect() as connection:

            resultado = connection.execute(
                query,
                {"status": STATUS_CONSULTA_AGENDADA}
            )

            return pd.DataFrame(resultado.mappings().all())

    except SQLAlchemyError as erro:

        st.error(f"Erro ao carregar consultas disponíveis: {erro}")
        return pd.DataFrame()


# ==========================================
# CARREGAR HISTÓRICO DE ATENDIMENTOS
# ==========================================

def carregar_atendimentos():

    query = text("""
        SELECT
            at.id_atendimento,
            at.id_consulta,
            at.data_registro,
            at.diagnostico,
            at.procedimentos,
            at.observacoes,

            c.data_hora AS data_consulta,
            c.data_realizada,
            c.tipo_consulta,
            c.motivo,
            c.status,

            a.id_animal,
            a.nome AS nome_animal,
            a.especie,

            t.nome AS nome_tutor,

            v.nome AS nome_veterinario,
            v.crmv

        FROM atendimentos at

        INNER JOIN consultas c
            ON c.id_consulta = at.id_consulta

        INNER JOIN animais a
            ON a.id_animal = c.id_animal

        INNER JOIN tutores t
            ON t.id_tutor = a.id_tutor

        INNER JOIN veterinarios v
            ON v.id_veterinario = c.id_veterinario

        ORDER BY at.data_registro DESC
    """)

    try:
        with get_engine().connect() as connection:

            resultado = connection.execute(query)

            return pd.DataFrame(resultado.mappings().all())

    except SQLAlchemyError as erro:

        st.error(f"Erro ao carregar histórico: {erro}")
        return pd.DataFrame()


# ==========================================
# INDICADORES
# ==========================================

def carregar_indicadores():

    query_total = text("""
        SELECT COUNT(*) AS total_atendimentos
        FROM atendimentos
    """)

    query_disponiveis = text("""
        SELECT COUNT(*) AS consultas_disponiveis
        FROM consultas c

        WHERE c.status = 'AGENDADA'

          AND NOT EXISTS (
              SELECT 1
              FROM atendimentos at
              WHERE at.id_consulta = c.id_consulta
          )
    """)

    try:
        with get_engine().connect() as connection:

            total = connection.execute(
                query_total
            ).scalar_one()

            disponiveis = connection.execute(
                query_disponiveis
            ).scalar_one()

        return total, disponiveis

    except SQLAlchemyError as erro:

        st.error(f"Erro ao carregar indicadores: {erro}")
        return 0, 0


# ==========================================
# CADASTRAR E FINALIZAR ATENDIMENTO
# ==========================================

def cadastrar_atendimento(
    id_consulta,
    diagnostico,
    procedimentos,
    observacoes
):

    try:

        with get_engine().begin() as connection:

            # ----------------------------------
            # 1. LOCALIZAR E BLOQUEAR A CONSULTA
            # ----------------------------------

            consulta = connection.execute(
                text("""
                    SELECT
                        id_consulta,
                        status
                    FROM consultas
                    WHERE id_consulta = :id_consulta
                    FOR UPDATE
                """),
                {"id_consulta": id_consulta}
            ).mappings().first()

            if consulta is None:
                return False, "Consulta não encontrada."

            if consulta["status"] != STATUS_CONSULTA_AGENDADA:

                return False, (
                    "Somente consultas agendadas podem receber "
                    "um novo atendimento."
                )

            # ----------------------------------
            # 2. VERIFICAR ATENDIMENTO EXISTENTE
            # ----------------------------------

            existente = connection.execute(
                text("""
                    SELECT id_atendimento
                    FROM atendimentos
                    WHERE id_consulta = :id_consulta
                """),
                {"id_consulta": id_consulta}
            ).first()

            if existente:

                return False, (
                    "Esta consulta já possui um atendimento registrado."
                )

            # ----------------------------------
            # 3. REGISTRAR O ATENDIMENTO
            # ----------------------------------

            resultado = connection.execute(
                text("""
                    INSERT INTO atendimentos (
                        id_consulta,
                        diagnostico,
                        procedimentos,
                        observacoes
                    )
                    VALUES (
                        :id_consulta,
                        :diagnostico,
                        :procedimentos,
                        :observacoes
                    )
                    RETURNING id_atendimento
                """),
                {
                    "id_consulta": id_consulta,
                    "diagnostico": diagnostico or None,
                    "procedimentos": procedimentos or None,
                    "observacoes": observacoes or None
                }
            )

            id_atendimento = resultado.scalar_one()

            # ----------------------------------
            # 4. FINALIZAR A CONSULTA
            # ----------------------------------

            connection.execute(
                text("""
                    UPDATE consultas
                    SET
                        status = 'REALIZADA',
                        data_realizada = CURRENT_TIMESTAMP,
                        data_cancelamento = NULL
                    WHERE id_consulta = :id_consulta
                """),
                {"id_consulta": id_consulta}
            )

        # A transação foi concluída com sucesso.

        return (
            True,
            f"Atendimento #{id_atendimento} registrado com sucesso! "
            f"A consulta #{id_consulta} foi finalizada."
        )

    except IntegrityError:

        return (
            False,
            "Não foi possível registrar o atendimento. "
            "Esta consulta pode já possuir um registro."
        )

    except SQLAlchemyError as erro:

        return False, f"Erro ao registrar atendimento: {erro}"


# ==========================================
# ATUALIZAR ATENDIMENTO
# ==========================================

def atualizar_atendimento(
    id_atendimento,
    diagnostico,
    procedimentos,
    observacoes
):

    try:

        with get_engine().begin() as connection:

            atendimento = connection.execute(
                text("""
                    SELECT id_atendimento
                    FROM atendimentos
                    WHERE id_atendimento = :id_atendimento
                    FOR UPDATE
                """),
                {"id_atendimento": id_atendimento}
            ).first()

            if atendimento is None:
                return False, "Atendimento não encontrado."

            connection.execute(
                text("""
                    UPDATE atendimentos
                    SET
                        diagnostico = :diagnostico,
                        procedimentos = :procedimentos,
                        observacoes = :observacoes
                    WHERE id_atendimento = :id_atendimento
                """),
                {
                    "id_atendimento": id_atendimento,
                    "diagnostico": diagnostico or None,
                    "procedimentos": procedimentos or None,
                    "observacoes": observacoes or None
                }
            )

        return True, "Atendimento atualizado com sucesso!"

    except SQLAlchemyError as erro:

        return False, f"Erro ao atualizar atendimento: {erro}"


# ==========================================
# FORMATAÇÃO
# ==========================================

def formatar_data(valor):

    if valor is None or pd.isna(valor):
        return "Não informada"

    return pd.to_datetime(valor).strftime(
        "%d/%m/%Y às %H:%M"
    )


# ==========================================
# NOVO ATENDIMENTO
# ==========================================

def render_novo_atendimento():

    st.subheader("➕ Registrar novo atendimento")

    st.write(
        "Selecione uma consulta agendada para registrar "
        "as informações clínicas do paciente."
    )

    # --------------------------------------
    # MENSAGEM DE RESULTADO
    # --------------------------------------

    if "mensagem_novo_atendimento" in st.session_state:

        tipo, mensagem = st.session_state.pop(
            "mensagem_novo_atendimento"
        )

        if tipo == "sucesso":
            st.success(mensagem)
        else:
            st.error(mensagem)

    # --------------------------------------
    # CONSULTAS DISPONÍVEIS
    # --------------------------------------

    consultas = carregar_consultas_disponiveis()

    if consultas.empty:

        st.info(
            "Não existem consultas agendadas disponíveis "
            "para atendimento."
        )

        return

    opcoes_consultas = {}

    for _, consulta in consultas.iterrows():

        identificacao = (
            f"Consulta #{consulta['id_consulta']} | "
            f"{consulta['nome_animal']} | "
            f"{formatar_data(consulta['data_hora'])} | "
            f"Dr(a). {consulta['nome_veterinario']}"
        )

        opcoes_consultas[
            int(consulta["id_consulta"])
        ] = identificacao

    # --------------------------------------
    # FORMULÁRIO
    # --------------------------------------

    with st.form("form_novo_atendimento"):

        st.markdown("#### Consulta agendada")

        id_consulta = st.selectbox(
            "Selecione a consulta",
            options=list(opcoes_consultas.keys()),
            format_func=lambda valor: opcoes_consultas[valor]
        )

        consulta_selecionada = consultas[
            consultas["id_consulta"] == id_consulta
        ].iloc[0]

        st.divider()

        st.markdown("#### Dados do paciente")

        col1, col2 = st.columns(2)

        with col1:

            st.text_input(
                "Animal",
                value=str(consulta_selecionada["nome_animal"]),
                disabled=True
            )

            st.text_input(
                "Espécie",
                value=str(consulta_selecionada["especie"]),
                disabled=True
            )

        with col2:

            st.text_input(
                "Tutor",
                value=str(consulta_selecionada["nome_tutor"]),
                disabled=True
            )

            st.text_input(
                "Veterinário",
                value=str(consulta_selecionada["nome_veterinario"]),
                disabled=True
            )

        st.text_input(
            "CRMV",
            value=str(consulta_selecionada["crmv"]),
            disabled=True
        )

        st.divider()

        st.markdown("#### Informações clínicas")

        diagnostico = st.text_area(
            "Diagnóstico",
            placeholder="Descreva o diagnóstico do paciente...",
            height=120
        )

        procedimentos = st.text_area(
            "Procedimentos realizados",
            placeholder="Descreva os procedimentos realizados...",
            height=120
        )

        observacoes = st.text_area(
            "Observações adicionais",
            placeholder="Informações complementares sobre o atendimento...",
            height=100
        )

        enviar = st.form_submit_button(
            "Registrar e finalizar atendimento",
            type="primary",
            use_container_width=True
        )

    # --------------------------------------
    # PROCESSAR CADASTRO
    # --------------------------------------

    if enviar:

        if not any([
            diagnostico.strip(),
            procedimentos.strip(),
            observacoes.strip()
        ]):

            st.warning(
                "Preencha pelo menos um campo das informações clínicas."
            )

            return

        sucesso, mensagem = cadastrar_atendimento(
            id_consulta=id_consulta,
            diagnostico=diagnostico.strip(),
            procedimentos=procedimentos.strip(),
            observacoes=observacoes.strip()
        )

        st.session_state["mensagem_novo_atendimento"] = (
            "sucesso" if sucesso else "erro",
            mensagem
        )

        st.rerun()


# ==========================================
# HISTÓRICO DE ATENDIMENTOS
# ==========================================

def render_historico_atendimentos():

    st.subheader("📋 Histórico de atendimentos")

    atendimentos = carregar_atendimentos()

    if atendimentos.empty:

        st.info(
            "Nenhum atendimento foi registrado até o momento."
        )

        return

    # --------------------------------------
    # PESQUISA
    # --------------------------------------

    pesquisa = st.text_input(
        "Pesquisar atendimento",
        placeholder=(
            "Digite o nome do animal, tutor, veterinário ou número..."
        )
    )

    atendimentos_filtrados = atendimentos.copy()

    if pesquisa.strip():

        termo = pesquisa.strip().lower()

        mascara = (
            atendimentos_filtrados["nome_animal"]
            .astype(str).str.lower().str.contains(termo, na=False, regex=False)

            |

            atendimentos_filtrados["nome_tutor"]
            .astype(str).str.lower().str.contains(termo, na=False, regex=False)

            |

            atendimentos_filtrados["nome_veterinario"]
            .astype(str).str.lower().str.contains(termo, na=False, regex=False)

            |

            atendimentos_filtrados["id_atendimento"]
            .astype(str).str.contains(termo, na=False, regex=False)

            |

            atendimentos_filtrados["id_consulta"]
            .astype(str).str.contains(termo, na=False, regex=False)
        )

        atendimentos_filtrados = atendimentos_filtrados[mascara]

    st.divider()

    st.markdown("#### Registros encontrados")

    if atendimentos_filtrados.empty:

        st.warning(
            "Nenhum atendimento encontrado com os filtros informados."
        )

        return

    # --------------------------------------
    # TABELA
    # --------------------------------------

    tabela = atendimentos_filtrados[
        [
            "id_atendimento",
            "id_consulta",
            "data_registro",
            "nome_animal",
            "nome_tutor",
            "nome_veterinario"
        ]
    ].copy()

    tabela["data_registro"] = tabela["data_registro"].apply(
        formatar_data
    )

    tabela = tabela.rename(
        columns={
            "id_atendimento": "Atendimento",
            "id_consulta": "Consulta",
            "data_registro": "Data do registro",
            "nome_animal": "Animal",
            "nome_tutor": "Tutor",
            "nome_veterinario": "Veterinário"
        }
    )

    st.dataframe(
        tabela,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # --------------------------------------
    # SELEÇÃO DO ATENDIMENTO
    # --------------------------------------

    st.markdown("#### Consultar detalhes")

    opcoes_atendimentos = {}

    for _, atendimento in atendimentos_filtrados.iterrows():

        identificacao = (
            f"Atendimento #{atendimento['id_atendimento']} | "
            f"{atendimento['nome_animal']} | "
            f"{formatar_data(atendimento['data_registro'])}"
        )

        opcoes_atendimentos[
            int(atendimento["id_atendimento"])
        ] = identificacao

    id_atendimento = st.selectbox(
        "Selecione um atendimento",
        options=list(opcoes_atendimentos.keys()),
        format_func=lambda valor: opcoes_atendimentos[valor],
        key="atendimento_selecionado"
    )

    atendimento = atendimentos_filtrados[
        atendimentos_filtrados["id_atendimento"] == id_atendimento
    ].iloc[0]

    st.divider()

    # --------------------------------------
    # DETALHES
    # --------------------------------------

    st.markdown("#### Detalhes do atendimento")

    col1, col2 = st.columns(2)

    with col1:

        st.write("**Número do atendimento**")
        st.write(f"#{atendimento['id_atendimento']}")

        st.write("**Consulta vinculada**")
        st.write(f"#{atendimento['id_consulta']}")

        st.write("**Animal**")
        st.write(atendimento["nome_animal"])

        st.write("**Espécie**")
        st.write(atendimento["especie"])

        st.write("**Tutor**")
        st.write(atendimento["nome_tutor"])

    with col2:

        st.write("**Veterinário**")
        st.write(atendimento["nome_veterinario"])

        st.write("**CRMV**")
        st.write(atendimento["crmv"])

        st.write("**Data agendada**")
        st.write(formatar_data(atendimento["data_consulta"]))

        st.write("**Data realizada**")
        st.write(formatar_data(atendimento["data_realizada"]))

        st.write("**Data do registro**")
        st.write(formatar_data(atendimento["data_registro"]))

        st.write("**Tipo de consulta**")
        st.write(atendimento["tipo_consulta"])

    st.divider()

    # --------------------------------------
    # INFORMAÇÕES CLÍNICAS
    # --------------------------------------

    st.markdown("#### Informações clínicas")

    st.markdown("**Diagnóstico**")

    st.write(
        atendimento["diagnostico"]
        if atendimento["diagnostico"]
        else "Não informado."
    )

    st.markdown("**Procedimentos realizados**")

    st.write(
        atendimento["procedimentos"]
        if atendimento["procedimentos"]
        else "Não informado."
    )

    st.markdown("**Observações**")

    st.write(
        atendimento["observacoes"]
        if atendimento["observacoes"]
        else "Nenhuma observação registrada."
    )

    st.divider()

    # --------------------------------------
    # EDIÇÃO
    # --------------------------------------

    st.markdown("#### ✏️ Editar atendimento")

    st.caption(
        "É possível corrigir as informações clínicas. "
        "A data do registro e a consulta vinculada serão preservadas."
    )

    with st.form(
        key=f"form_editar_atendimento_{id_atendimento}"
    ):

        diagnostico = st.text_area(
            "Diagnóstico",
            value=(
                atendimento["diagnostico"]
                if atendimento["diagnostico"] is not None
                else ""
            ),
            height=120
        )

        procedimentos = st.text_area(
            "Procedimentos realizados",
            value=(
                atendimento["procedimentos"]
                if atendimento["procedimentos"] is not None
                else ""
            ),
            height=120
        )

        observacoes = st.text_area(
            "Observações",
            value=(
                atendimento["observacoes"]
                if atendimento["observacoes"] is not None
                else ""
            ),
            height=100
        )

        salvar = st.form_submit_button(
            "Salvar alterações",
            use_container_width=True
        )

    if "mensagem_edicao_atendimento" in st.session_state:

        tipo, mensagem = st.session_state.pop(
            "mensagem_edicao_atendimento"
        )

        if tipo == "sucesso":
            st.success(mensagem)
        else:
            st.error(mensagem)

    if salvar:

        if not any([
            diagnostico.strip(),
            procedimentos.strip(),
            observacoes.strip()
        ]):

            st.warning(
                "Preencha pelo menos um campo das informações clínicas."
            )

            return

        sucesso, mensagem = atualizar_atendimento(
            id_atendimento,
            diagnostico.strip(),
            procedimentos.strip(),
            observacoes.strip()
        )

        st.session_state["mensagem_edicao_atendimento"] = (
            "sucesso" if sucesso else "erro",
            mensagem
        )

        st.rerun()


# ==========================================
# PÁGINA PRINCIPAL
# ==========================================

def render_atendimentos():

    st.title("📋 Gestão de Atendimentos")

    st.write(
        "Registre os atendimentos clínicos, acompanhe os históricos "
        "e consulte as informações dos pacientes."
    )

    st.divider()

    # --------------------------------------
    # INDICADORES
    # --------------------------------------

    total_atendimentos, consultas_disponiveis = (
        carregar_indicadores()
    )

    col1, col2 = st.columns(2)

    with col1:

        st.metric(
            "Atendimentos registrados",
            total_atendimentos
        )

    with col2:

        st.metric(
            "Consultas aguardando atendimento",
            consultas_disponiveis
        )

    st.divider()

    # --------------------------------------
    # NAVEGAÇÃO
    # --------------------------------------

    secao = st.radio(
        "Navegação",
        [
            "➕ Novo atendimento",
            "📋 Histórico de atendimentos"
        ],
        horizontal=True,
        key="navegacao_atendimentos"
    )

    st.divider()

    if secao == "➕ Novo atendimento":

        render_novo_atendimento()

    elif secao == "📋 Histórico de atendimentos":

        render_historico_atendimentos()
