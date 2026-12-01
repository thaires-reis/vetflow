
import streamlit as st
import pandas as pd

from datetime import date, time, datetime, timedelta

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from database import get_engine


# ==========================================
# CONFIGURAÇÕES
# ==========================================

STATUS_CONSULTA = [
    "AGENDADA",
    "REALIZADA",
    "CANCELADA"
]

TIPOS_CONSULTA = [
    "INICIAL",
    "RETORNO"
]


# ==========================================
# FUNÇÕES AUXILIARES
# ==========================================

def carregar_animais():

    query = text("""
        SELECT
            a.id_animal,
            a.nome AS nome_animal,
            a.especie,
            t.id_tutor,
            t.nome AS nome_tutor
        FROM animais a
        INNER JOIN tutores t
            ON a.id_tutor = t.id_tutor
        ORDER BY a.nome
    """)

    with get_engine().connect() as conexao:
        resultado = conexao.execute(query).mappings().all()

    return [dict(registro) for registro in resultado]


def carregar_veterinarios():

    query = text("""
        SELECT
            id_veterinario,
            nome,
            crmv
        FROM veterinarios
        WHERE ativo = TRUE
        ORDER BY nome
    """)

    with get_engine().connect() as conexao:
        resultado = conexao.execute(query).mappings().all()

    return [dict(registro) for registro in resultado]


def carregar_consultas_origem(id_animal):

    query = text("""
        SELECT
            id_consulta,
            data_hora,
            tipo_consulta,
            motivo
        FROM consultas
        WHERE id_animal = :id_animal
          AND status = 'REALIZADA'
        ORDER BY data_hora DESC
    """)

    with get_engine().connect() as conexao:
        resultado = conexao.execute(
            query,
            {"id_animal": id_animal}
        ).mappings().all()

    return [dict(registro) for registro in resultado]


def carregar_indicadores():

    query = text("""
        SELECT
            COUNT(*) AS total,
            COUNT(*) FILTER (
                WHERE status = 'AGENDADA'
            ) AS agendadas,
            COUNT(*) FILTER (
                WHERE status = 'REALIZADA'
            ) AS realizadas,
            COUNT(*) FILTER (
                WHERE status = 'CANCELADA'
            ) AS canceladas
        FROM consultas
    """)

    with get_engine().connect() as conexao:
        resultado = conexao.execute(query).mappings().one()

    return resultado


def carregar_consultas():

    query = text("""
        SELECT
            c.id_consulta,
            c.id_consulta_origem,
            c.data_hora,
            c.tipo_consulta,
            c.status,
            c.motivo,
            c.id_animal,
            c.id_veterinario,
            a.nome AS nome_animal,
            a.especie,
            t.nome AS nome_tutor,
            v.nome AS nome_veterinario,
            v.crmv
        FROM consultas c
        INNER JOIN animais a
            ON c.id_animal = a.id_animal
        INNER JOIN tutores t
            ON a.id_tutor = t.id_tutor
        INNER JOIN veterinarios v
            ON c.id_veterinario = v.id_veterinario
        ORDER BY c.data_hora DESC, c.id_consulta DESC
    """)

    with get_engine().connect() as conexao:
        resultado = conexao.execute(query).mappings().all()

    return [dict(registro) for registro in resultado]


def carregar_detalhes_consulta_origem(id_consulta):

    query = text("""
        SELECT
            id_consulta,
            data_hora,
            tipo_consulta,
            status,
            motivo
        FROM consultas
        WHERE id_consulta = (
            SELECT id_consulta_origem
            FROM consultas
            WHERE id_consulta = :id_consulta
        )
    """)

    with get_engine().connect() as conexao:
        resultado = conexao.execute(
            query,
            {"id_consulta": id_consulta}
        ).mappings().first()

    return dict(resultado) if resultado else None


def formatar_consulta_origem(consulta):

    data_formatada = consulta["data_hora"].strftime(
        "%d/%m/%Y às %H:%M"
    )

    descricao = consulta["motivo"] or "Sem motivo informado"

    return (
        f"Consulta #{consulta['id_consulta']} - "
        f"{data_formatada} - {descricao[:60]}"
    )


# ==========================================
# CADASTRO DE CONSULTA
# ==========================================

def cadastrar_consulta(
    id_animal,
    id_veterinario,
    tipo_consulta,
    id_consulta_origem,
    data_hora,
    motivo
):

    if tipo_consulta == "INICIAL" and id_consulta_origem is not None:
        return False, (
            "Uma consulta inicial não pode possuir consulta de origem."
        )

    if tipo_consulta == "RETORNO" and id_consulta_origem is None:
        return False, "Selecione a consulta de origem do retorno."

    try:

        with get_engine().begin() as conexao:

            animal = conexao.execute(
                text("""
                    SELECT id_animal
                    FROM animais
                    WHERE id_animal = :id_animal
                """),
                {"id_animal": id_animal}
            ).first()

            if animal is None:
                return False, "O animal selecionado não foi encontrado."

            veterinario = conexao.execute(
                text("""
                    SELECT id_veterinario
                    FROM veterinarios
                    WHERE id_veterinario = :id_veterinario
                      AND ativo = TRUE
                """),
                {"id_veterinario": id_veterinario}
            ).first()

            if veterinario is None:
                return False, "O veterinário selecionado não está ativo."

            if tipo_consulta == "RETORNO":

                origem = conexao.execute(
                    text("""
                        SELECT id_consulta
                        FROM consultas
                        WHERE id_consulta = :id_consulta_origem
                          AND id_animal = :id_animal
                          AND status = 'REALIZADA'
                    """),
                    {
                        "id_consulta_origem": id_consulta_origem,
                        "id_animal": id_animal
                    }
                ).first()

                if origem is None:
                    return False, (
                        "A consulta de origem não foi encontrada, "
                        "não pertence ao animal selecionado ou ainda "
                        "não foi realizada."
                    )

            conflito = conexao.execute(
                text("""
                    SELECT
                        id_consulta,
                        id_animal,
                        id_veterinario
                    FROM consultas
                    WHERE data_hora = :data_hora
                      AND status <> 'CANCELADA'
                      AND (
                          id_veterinario = :id_veterinario
                          OR id_animal = :id_animal
                      )
                    LIMIT 1
                """),
                {
                    "data_hora": data_hora,
                    "id_veterinario": id_veterinario,
                    "id_animal": id_animal
                }
            ).mappings().first()

            if conflito:

                if conflito["id_veterinario"] == id_veterinario:
                    return False, (
                        "Este veterinário já possui uma consulta "
                        "agendada neste horário."
                    )

                return False, (
                    "Este animal já possui uma consulta "
                    "agendada neste horário."
                )

            resultado = conexao.execute(
                text("""
                    INSERT INTO consultas (
                        id_animal,
                        id_veterinario,
                        id_consulta_origem,
                        tipo_consulta,
                        data_hora,
                        status,
                        motivo
                    )
                    VALUES (
                        :id_animal,
                        :id_veterinario,
                        :id_consulta_origem,
                        :tipo_consulta,
                        :data_hora,
                        'AGENDADA',
                        :motivo
                    )
                    RETURNING id_consulta
                """),
                {
                    "id_animal": id_animal,
                    "id_veterinario": id_veterinario,
                    "id_consulta_origem": id_consulta_origem,
                    "tipo_consulta": tipo_consulta,
                    "data_hora": data_hora,
                    "motivo": motivo.strip() if motivo else None
                }
            )

            id_nova_consulta = resultado.scalar_one()

        return True, id_nova_consulta

    except IntegrityError:

        return False, (
            "Não foi possível cadastrar a consulta devido "
            "a uma restrição do banco de dados. "
            "Confira os dados informados."
        )

    except SQLAlchemyError as erro:

        return False, f"Erro ao acessar o banco de dados: {erro}"


# ==========================================
# EDIÇÃO DE CONSULTA
# ==========================================

def atualizar_consulta(
    id_consulta,
    id_veterinario,
    data_hora,
    motivo
):

    try:

        with get_engine().begin() as conexao:

            consulta = conexao.execute(
                text("""
                    SELECT
                        id_consulta,
                        id_animal,
                        status
                    FROM consultas
                    WHERE id_consulta = :id_consulta
                    FOR UPDATE
                """),
                {"id_consulta": id_consulta}
            ).mappings().first()

            if consulta is None:
                return False, "Consulta não encontrada."

            if consulta["status"] != "AGENDADA":
                return False, (
                    "Somente consultas agendadas podem ser editadas."
                )

            veterinario = conexao.execute(
                text("""
                    SELECT id_veterinario
                    FROM veterinarios
                    WHERE id_veterinario = :id_veterinario
                      AND ativo = TRUE
                """),
                {"id_veterinario": id_veterinario}
            ).first()

            if veterinario is None:
                return False, "O veterinário selecionado não está ativo."

            conflito = conexao.execute(
                text("""
                    SELECT
                        id_consulta,
                        id_animal,
                        id_veterinario
                    FROM consultas
                    WHERE data_hora = :data_hora
                      AND status <> 'CANCELADA'
                      AND id_consulta <> :id_consulta
                      AND (
                          id_veterinario = :id_veterinario
                          OR id_animal = :id_animal
                      )
                    LIMIT 1
                """),
                {
                    "data_hora": data_hora,
                    "id_consulta": id_consulta,
                    "id_animal": consulta["id_animal"],
                    "id_veterinario": id_veterinario
                }
            ).mappings().first()

            if conflito:

                if conflito["id_veterinario"] == id_veterinario:
                    return False, (
                        "Este veterinário já possui outra consulta "
                        "agendada neste horário."
                    )

                return False, (
                    "Este animal já possui outra consulta "
                    "agendada neste horário."
                )

            conexao.execute(
                text("""
                    UPDATE consultas
                    SET
                        id_veterinario = :id_veterinario,
                        data_hora = :data_hora,
                        motivo = :motivo
                    WHERE id_consulta = :id_consulta
                """),
                {
                    "id_consulta": id_consulta,
                    "id_veterinario": id_veterinario,
                    "data_hora": data_hora,
                    "motivo": motivo.strip() if motivo else None
                }
            )

        return True, "Consulta atualizada com sucesso!"

    except IntegrityError:

        return False, (
            "Não foi possível atualizar a consulta devido "
            "a uma restrição do banco de dados."
        )

    except SQLAlchemyError as erro:

        return False, f"Erro ao acessar o banco de dados: {erro}"


# ==========================================
# FINALIZAÇÃO DE CONSULTA
# ==========================================

def finalizar_consulta(id_consulta):

    try:

        with get_engine().begin() as conexao:

            consulta = conexao.execute(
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

            if consulta["status"] != "AGENDADA":
                return False, (
                    "Somente consultas agendadas podem ser finalizadas."
                )

            conexao.execute(
                text("""
                    UPDATE consultas
                    SET status = 'REALIZADA'
                    WHERE id_consulta = :id_consulta
                """),
                {"id_consulta": id_consulta}
            )

        return True, "Consulta finalizada com sucesso!"

    except SQLAlchemyError as erro:

        return False, f"Erro ao finalizar consulta: {erro}"


# ==========================================
# CANCELAMENTO DE CONSULTA
# ==========================================

def cancelar_consulta(id_consulta):

    try:

        with get_engine().begin() as conexao:

            consulta = conexao.execute(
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

            if consulta["status"] != "AGENDADA":
                return False, (
                    "Somente consultas agendadas podem ser canceladas."
                )

            conexao.execute(
                text("""
                    UPDATE consultas
                    SET status = 'CANCELADA'
                    WHERE id_consulta = :id_consulta
                """),
                {"id_consulta": id_consulta}
            )

        return True, "Consulta cancelada com sucesso!"

    except SQLAlchemyError as erro:

        return False, f"Erro ao cancelar consulta: {erro}"


# ==========================================
# SEÇÃO: AGENDA DE CONSULTAS
# ==========================================

def render_agenda():

    st.subheader("Agenda de consultas")

    try:
        consultas = carregar_consultas()
        veterinarios = carregar_veterinarios()

    except SQLAlchemyError as erro:
        st.error(f"Não foi possível carregar as consultas: {erro}")
        return

    if not consultas:
        st.info("Ainda não existem consultas cadastradas.")
        return

    st.write(
        "Pesquise, filtre, visualize e edite os agendamentos registrados."
    )

    # --------------------------------------
    # PESQUISA
    # --------------------------------------

    pesquisa = st.text_input(
        "Pesquisar consulta",
        placeholder="Digite o nome do animal, tutor ou número da consulta...",
        key="agenda_pesquisa"
    )

    # --------------------------------------
    # FILTROS
    # --------------------------------------

    col1, col2 = st.columns(2)

    with col1:
        status_filtro = st.selectbox(
            "Status",
            options=["TODOS"] + STATUS_CONSULTA,
            format_func=lambda valor: (
                "Todos os status"
                if valor == "TODOS"
                else valor.capitalize()
            ),
            key="agenda_status"
        )

    with col2:
        tipo_filtro = st.selectbox(
            "Tipo de consulta",
            options=["TODOS"] + TIPOS_CONSULTA,
            format_func=lambda valor: (
                "Todos os tipos"
                if valor == "TODOS"
                else (
                    "Consulta inicial"
                    if valor == "INICIAL"
                    else "Retorno"
                )
            ),
            key="agenda_tipo"
        )

    # --------------------------------------
    # FILTRO DE VETERINÁRIO
    # --------------------------------------

    veterinarios_por_id = {
        veterinario["id_veterinario"]: veterinario["nome"]
        for veterinario in veterinarios
    }

    veterinarios_consultas = sorted({
        consulta["id_veterinario"]
        for consulta in consultas
    })

    opcoes_veterinarios = [None] + veterinarios_consultas

    id_veterinario_filtro = st.selectbox(
        "Veterinário",
        options=opcoes_veterinarios,
        format_func=lambda valor: (
            "Todos os veterinários"
            if valor is None
            else veterinarios_por_id.get(valor, "Veterinário inativo")
        ),
        key="agenda_veterinario"
    )

    # --------------------------------------
    # FILTRO DE PERÍODO
    # --------------------------------------

    with st.expander("Filtrar por período"):

        ativar_periodo = st.checkbox(
            "Ativar filtro de datas",
            key="agenda_ativar_periodo"
        )

        col1, col2 = st.columns(2)

        with col1:
            data_inicial = st.date_input(
                "Data inicial",
                value=date.today() - timedelta(days=30),
                format="DD/MM/YYYY",
                key="agenda_data_inicial"
            )

        with col2:
            data_final = st.date_input(
                "Data final",
                value=date.today() + timedelta(days=30),
                format="DD/MM/YYYY",
                key="agenda_data_final"
            )

    # --------------------------------------
    # APLICAÇÃO DOS FILTROS
    # --------------------------------------

    consultas_filtradas = []

    termo = pesquisa.strip().lower()

    if ativar_periodo and data_inicial > data_final:
        st.error(
            "A data inicial não pode ser posterior à data final."
        )
        return

    for consulta in consultas:

        if status_filtro != "TODOS":
            if consulta["status"] != status_filtro:
                continue

        if tipo_filtro != "TODOS":
            if consulta["tipo_consulta"] != tipo_filtro:
                continue

        if id_veterinario_filtro is not None:
            if consulta["id_veterinario"] != id_veterinario_filtro:
                continue

        if termo:

            campos_pesquisa = [
                str(consulta["id_consulta"]),
                consulta["nome_animal"] or "",
                consulta["nome_tutor"] or "",
                consulta["nome_veterinario"] or ""
            ]

            if not any(
                termo in campo.lower()
                for campo in campos_pesquisa
            ):
                continue

        if ativar_periodo:

            data_consulta = consulta["data_hora"].date()

            if not (data_inicial <= data_consulta <= data_final):
                continue

        consultas_filtradas.append(consulta)

    # --------------------------------------
    # RESULTADO
    # --------------------------------------

    st.divider()

    st.write(
        f"**{len(consultas_filtradas)} consulta(s) encontrada(s)**"
    )

    if not consultas_filtradas:
        st.info(
            "Nenhuma consulta corresponde aos filtros selecionados."
        )
        return

    dados_tabela = []

    for consulta in consultas_filtradas:

        dados_tabela.append({
            "Nº": consulta["id_consulta"],
            "Data": consulta["data_hora"].strftime("%d/%m/%Y"),
            "Horário": consulta["data_hora"].strftime("%H:%M"),
            "Animal": consulta["nome_animal"],
            "Tutor": consulta["nome_tutor"],
            "Veterinário": consulta["nome_veterinario"],
            "Tipo": (
                "Inicial"
                if consulta["tipo_consulta"] == "INICIAL"
                else "Retorno"
            ),
            "Status": consulta["status"].capitalize()
        })

    df_consultas = pd.DataFrame(dados_tabela)

    st.dataframe(
        df_consultas,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Nº": st.column_config.NumberColumn(
                "Nº",
                format="%d"
            )
        }
    )

    # ======================================
    # DETALHES E EDIÇÃO
    # ======================================

    st.divider()

    st.subheader("Detalhes da consulta")

    consultas_por_id = {
        consulta["id_consulta"]: consulta
        for consulta in consultas_filtradas
    }

    opcoes_consultas = [None] + [
        consulta["id_consulta"]
        for consulta in consultas_filtradas
    ]

    id_consulta_selecionada = st.selectbox(
        "Selecione uma consulta para visualizar",
        options=opcoes_consultas,
        format_func=lambda valor: (
            "Escolha uma consulta..."
            if valor is None
            else (
                f"Consulta #{valor} - "
                f"{consultas_por_id[valor]['nome_animal']} - "
                f"{consultas_por_id[valor]['data_hora'].strftime('%d/%m/%Y %H:%M')}"
            )
        ),
        key="agenda_consulta_selecionada"
    )

    if id_consulta_selecionada is None:
        st.info(
            "Selecione uma consulta acima para visualizar seus detalhes."
        )
        return

    consulta = consultas_por_id[id_consulta_selecionada]

    # --------------------------------------
    # DADOS DA CONSULTA
    # --------------------------------------

    st.markdown("#### Informações do agendamento")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.write("**Número**")
        st.write(f"#{consulta['id_consulta']}")

    with col2:
        st.write("**Data**")
        st.write(consulta["data_hora"].strftime("%d/%m/%Y"))

    with col3:
        st.write("**Horário**")
        st.write(consulta["data_hora"].strftime("%H:%M"))

    col1, col2 = st.columns(2)

    with col1:
        st.write("**Animal**")
        st.write(consulta["nome_animal"])

        st.write("**Tutor**")
        st.write(consulta["nome_tutor"])

    with col2:
        st.write("**Veterinário**")
        st.write(consulta["nome_veterinario"])

        st.write("**CRMV**")
        st.write(consulta["crmv"])

    col1, col2 = st.columns(2)

    with col1:
        st.write("**Tipo de consulta**")
        st.write(
            "Consulta inicial"
            if consulta["tipo_consulta"] == "INICIAL"
            else "Retorno"
        )

    with col2:
        st.write("**Status**")
        st.write(consulta["status"].capitalize())

    st.write("**Motivo**")
    st.write(consulta["motivo"] or "Não informado.")

    # --------------------------------------
    # CONSULTA DE ORIGEM
    # --------------------------------------

    if consulta["tipo_consulta"] == "RETORNO":

        consulta_origem = carregar_detalhes_consulta_origem(
            id_consulta_selecionada
        )

        if consulta_origem:

            st.write(
                "**Consulta de origem:** "
                f"#{consulta_origem['id_consulta']} - "
                f"{consulta_origem['data_hora'].strftime('%d/%m/%Y %H:%M')}"
            )

            st.write(
                f"**Status da consulta de origem:** "
                f"{consulta_origem['status'].capitalize()}"
            )

    # ======================================
    # AÇÕES DA CONSULTA
    # ======================================

    st.divider()

    st.markdown("#### Ações da consulta")

    if consulta["status"] == "AGENDADA":

        chave_finalizacao = (
            f"confirmar_finalizacao_{id_consulta_selecionada}"
        )

        chave_cancelamento = (
            f"confirmar_cancelamento_{id_consulta_selecionada}"
        )

        col1, col2 = st.columns(2)

        with col1:

            if st.button(
                "Finalizar consulta",
                type="primary",
                use_container_width=True,
                key=f"botao_finalizar_{id_consulta_selecionada}"
            ):

                st.session_state[chave_finalizacao] = True
                st.session_state[chave_cancelamento] = False
                st.rerun()

        with col2:

            if st.button(
                "Cancelar consulta",
                type="secondary",
                use_container_width=True,
                key=f"botao_cancelar_{id_consulta_selecionada}"
            ):

                st.session_state[chave_cancelamento] = True
                st.session_state[chave_finalizacao] = False
                st.rerun()

        # ----------------------------------
        # CONFIRMAÇÃO DE FINALIZAÇÃO
        # ----------------------------------

        if st.session_state.get(chave_finalizacao, False):

            st.warning(
                "Tem certeza de que deseja finalizar esta consulta? "
                "Após a confirmação, ela não poderá mais ser editada."
            )

            col1, col2 = st.columns(2)

            with col1:

                if st.button(
                    "Sim, finalizar consulta",
                    type="primary",
                    use_container_width=True,
                    key=f"confirmar_sim_finalizar_{id_consulta_selecionada}"
                ):

                    sucesso, mensagem = finalizar_consulta(
                        id_consulta_selecionada
                    )

                    st.session_state[chave_finalizacao] = False

                    if sucesso:

                        st.session_state[
                            "consulta_finalizacao_sucesso"
                        ] = mensagem

                    else:

                        st.session_state[
                            "consulta_finalizacao_erro"
                        ] = mensagem

                    st.rerun()

            with col2:

                if st.button(
                    "Não, voltar",
                    use_container_width=True,
                    key=f"confirmar_nao_finalizar_{id_consulta_selecionada}"
                ):

                    st.session_state[chave_finalizacao] = False
                    st.rerun()

        # ----------------------------------
        # CONFIRMAÇÃO DE CANCELAMENTO
        # ----------------------------------

        if st.session_state.get(chave_cancelamento, False):

            st.warning(
                "Tem certeza de que deseja cancelar esta consulta? "
                "Ela permanecerá no histórico com o status CANCELADA."
            )

            col1, col2 = st.columns(2)

            with col1:

                if st.button(
                    "Sim, cancelar consulta",
                    type="primary",
                    use_container_width=True,
                    key=f"confirmar_sim_cancelar_{id_consulta_selecionada}"
                ):

                    sucesso, mensagem = cancelar_consulta(
                        id_consulta_selecionada
                    )

                    st.session_state[chave_cancelamento] = False

                    if sucesso:

                        st.session_state[
                            "consulta_cancelamento_sucesso"
                        ] = mensagem

                    else:

                        st.session_state[
                            "consulta_cancelamento_erro"
                        ] = mensagem

                    st.rerun()

            with col2:

                if st.button(
                    "Não, voltar",
                    use_container_width=True,
                    key=f"confirmar_nao_cancelar_{id_consulta_selecionada}"
                ):

                    st.session_state[chave_cancelamento] = False
                    st.rerun()

    elif consulta["status"] == "REALIZADA":

        st.success("Esta consulta já foi realizada.")

    else:

        st.info("Esta consulta foi cancelada.")

    # --------------------------------------
    # MENSAGENS DE RESULTADO
    # --------------------------------------

    if st.session_state.get("consulta_finalizacao_sucesso"):

        st.success(
            st.session_state["consulta_finalizacao_sucesso"]
        )

        del st.session_state["consulta_finalizacao_sucesso"]

    if st.session_state.get("consulta_finalizacao_erro"):

        st.error(
            st.session_state["consulta_finalizacao_erro"]
        )

        del st.session_state["consulta_finalizacao_erro"]

    if st.session_state.get("consulta_cancelamento_sucesso"):

        st.success(
            st.session_state["consulta_cancelamento_sucesso"]
        )

        del st.session_state["consulta_cancelamento_sucesso"]

    if st.session_state.get("consulta_cancelamento_erro"):

        st.error(
            st.session_state["consulta_cancelamento_erro"]
        )

        del st.session_state["consulta_cancelamento_erro"]

    # ======================================
    # FORMULÁRIO DE EDIÇÃO
    # ======================================

    st.divider()

    st.markdown("#### Editar consulta")

    if consulta["status"] != "AGENDADA":

        if consulta["status"] == "REALIZADA":

            st.caption(
                "A edição está bloqueada porque esta consulta "
                "já foi realizada."
            )

        else:

            st.caption(
                "A edição está bloqueada porque esta consulta "
                "foi cancelada."
            )

        return

    veterinarios_edicao = carregar_veterinarios()

    veterinarios_edicao_por_id = {
        veterinario["id_veterinario"]: veterinario
        for veterinario in veterinarios_edicao
    }

    if not veterinarios_edicao:

        st.warning("Não existem veterinários ativos disponíveis.")
        return

    ids_veterinarios = [
        veterinario["id_veterinario"]
        for veterinario in veterinarios_edicao
    ]

    if consulta["id_veterinario"] not in ids_veterinarios:

        st.warning(
            "O veterinário atualmente vinculado está inativo. "
            "Selecione outro profissional para atualizar a consulta."
        )

        id_veterinario_edicao = st.selectbox(
            "Novo veterinário responsável",
            options=ids_veterinarios,
            format_func=lambda valor: (
                f"{veterinarios_edicao_por_id[valor]['nome']} "
                f"({veterinarios_edicao_por_id[valor]['crmv']})"
            ),
            key=f"editar_veterinario_{id_consulta_selecionada}"
        )

    else:

        id_veterinario_edicao = st.selectbox(
            "Veterinário responsável",
            options=ids_veterinarios,
            index=ids_veterinarios.index(
                consulta["id_veterinario"]
            ),
            format_func=lambda valor: (
                f"{veterinarios_edicao_por_id[valor]['nome']} "
                f"({veterinarios_edicao_por_id[valor]['crmv']})"
            ),
            key=f"editar_veterinario_{id_consulta_selecionada}"
        )

    col1, col2 = st.columns(2)

    with col1:
        data_edicao = st.date_input(
            "Data da consulta",
            value=consulta["data_hora"].date(),
            format="DD/MM/YYYY",
            key=f"editar_data_{id_consulta_selecionada}"
        )

    with col2:
        horario_edicao = st.time_input(
            "Horário da consulta",
            value=consulta["data_hora"].time(),
            key=f"editar_horario_{id_consulta_selecionada}"
        )

    motivo_edicao = st.text_area(
        "Motivo da consulta",
        value=consulta["motivo"] or "",
        max_chars=200,
        key=f"editar_motivo_{id_consulta_selecionada}"
    )

    st.caption(
        "O animal, o tipo, a consulta de origem e o status "
        "são preservados para manter o histórico."
    )

    if st.button(
        "Salvar alterações",
        type="primary",
        use_container_width=True,
        key=f"salvar_consulta_{id_consulta_selecionada}"
    ):

        data_hora_edicao = datetime.combine(
            data_edicao,
            horario_edicao
        )

        sucesso, mensagem = atualizar_consulta(
            id_consulta=id_consulta_selecionada,
            id_veterinario=id_veterinario_edicao,
            data_hora=data_hora_edicao,
            motivo=motivo_edicao
        )

        if sucesso:

            st.session_state["consulta_edicao_sucesso"] = mensagem

            st.rerun()

        else:

            st.error(mensagem)

    if st.session_state.get("consulta_edicao_sucesso"):

        st.success(st.session_state["consulta_edicao_sucesso"])

        del st.session_state["consulta_edicao_sucesso"]


# ==========================================
# PÁGINA PRINCIPAL
# ==========================================

def render_consultas():

    st.title("📅 Gestão de Consultas")

    st.write(
        "Gerencie os agendamentos, consultas iniciais e retornos "
        "da clínica veterinária."
    )

    st.divider()

    # --------------------------------------
    # INDICADORES
    # --------------------------------------

    try:

        indicadores = carregar_indicadores()

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(
                "Total de consultas",
                indicadores["total"]
            )

        with col2:
            st.metric(
                "Agendadas",
                indicadores["agendadas"]
            )

        with col3:
            st.metric(
                "Realizadas",
                indicadores["realizadas"]
            )

        with col4:
            st.metric(
                "Canceladas",
                indicadores["canceladas"]
            )

    except SQLAlchemyError as erro:
        st.error(f"Não foi possível carregar os indicadores: {erro}")
        return

    st.divider()

    # --------------------------------------
    # NAVEGAÇÃO
    # --------------------------------------

    secao_consulta = st.radio(
        "Navegação das consultas",
        options=[
            "📅 Agenda de consultas",
            "➕ Nova consulta",
            "ℹ️ Informações"
        ],
        horizontal=True,
        label_visibility="collapsed",
        key="secao_consultas"
    )

    st.divider()

    # ======================================
    # AGENDA
    # ======================================

    if secao_consulta == "📅 Agenda de consultas":

        render_agenda()

    # ======================================
    # CADASTRO
    # ======================================

    elif secao_consulta == "➕ Nova consulta":

        st.subheader("Agendamento de consulta")

        try:
            animais = carregar_animais()
            veterinarios = carregar_veterinarios()

        except SQLAlchemyError as erro:
            st.error(f"Erro ao carregar os dados: {erro}")
            return

        if not animais:
            st.warning(
                "Não existem animais cadastrados. "
                "Cadastre um animal antes de agendar uma consulta."
            )
            return

        if not veterinarios:
            st.warning(
                "Não existem veterinários ativos cadastrados."
            )
            return

        # ----------------------------------
        # ANIMAL
        # ----------------------------------

        st.markdown("#### 🐾 Dados do paciente")

        animais_por_id = {
            animal["id_animal"]: animal
            for animal in animais
        }

        opcoes_animais = [None] + [
            animal["id_animal"]
            for animal in animais
        ]

        id_animal = st.selectbox(
            "Selecione o animal *",
            options=opcoes_animais,
            format_func=lambda valor: (
                "Escolha um animal..."
                if valor is None
                else (
                    f"{animais_por_id[valor]['nome_animal']} "
                    f"(Tutor: {animais_por_id[valor]['nome_tutor']})"
                )
            ),
            key="consulta_animal"
        )

        if id_animal is not None:

            animal_selecionado = animais_por_id[id_animal]

            col1, col2, col3 = st.columns(3)

            with col1:
                st.info(
                    f"**Animal:** {animal_selecionado['nome_animal']}"
                )

            with col2:
                st.info(
                    f"**Espécie:** {animal_selecionado['especie']}"
                )

            with col3:
                st.info(
                    f"**Tutor:** {animal_selecionado['nome_tutor']}"
                )

        st.divider()

        # ----------------------------------
        # TIPO DE CONSULTA
        # ----------------------------------

        st.markdown("#### 📋 Tipo de consulta")

        tipo_consulta = st.radio(
            "Selecione o tipo *",
            options=TIPOS_CONSULTA,
            format_func=lambda valor: (
                "Consulta inicial"
                if valor == "INICIAL"
                else "Retorno"
            ),
            horizontal=True,
            key="consulta_tipo"
        )

        id_consulta_origem = None

        if tipo_consulta == "RETORNO":

            if id_animal is None:

                st.warning(
                    "Selecione primeiro o animal para consultar "
                    "as consultas anteriores."
                )

            else:

                consultas_origem = carregar_consultas_origem(id_animal)

                if not consultas_origem:

                    st.warning(
                        "Este animal não possui consultas realizadas "
                        "disponíveis para vincular como origem."
                    )

                else:

                    consultas_por_id = {
                        consulta["id_consulta"]: consulta
                        for consulta in consultas_origem
                    }

                    opcoes_origem = [None] + [
                        consulta["id_consulta"]
                        for consulta in consultas_origem
                    ]

                    id_consulta_origem = st.selectbox(
                        "Consulta de origem *",
                        options=opcoes_origem,
                        format_func=lambda valor: (
                            "Selecione a consulta anterior..."
                            if valor is None
                            else formatar_consulta_origem(
                                consultas_por_id[valor]
                            )
                        ),
                        key="consulta_origem"
                    )

        st.divider()

        # ----------------------------------
        # VETERINÁRIO
        # ----------------------------------

        st.markdown("#### 🩺 Profissional responsável")

        veterinarios_por_id = {
            veterinario["id_veterinario"]: veterinario
            for veterinario in veterinarios
        }

        opcoes_veterinarios = [None] + [
            veterinario["id_veterinario"]
            for veterinario in veterinarios
        ]

        id_veterinario = st.selectbox(
            "Selecione o veterinário *",
            options=opcoes_veterinarios,
            format_func=lambda valor: (
                "Escolha um veterinário..."
                if valor is None
                else (
                    f"{veterinarios_por_id[valor]['nome']} "
                    f"({veterinarios_por_id[valor]['crmv']})"
                )
            ),
            key="consulta_veterinario"
        )

        st.divider()

        # ----------------------------------
        # DATA E HORÁRIO
        # ----------------------------------

        st.markdown("#### 🗓️ Data e horário")

        col1, col2 = st.columns(2)

        with col1:
            data_consulta = st.date_input(
                "Data da consulta *",
                value=date.today(),
                format="DD/MM/YYYY",
                key="consulta_data"
            )

        with col2:
            horario_consulta = st.time_input(
                "Horário da consulta *",
                value=time(9, 0),
                key="consulta_horario"
            )

        st.divider()

        # ----------------------------------
        # MOTIVO
        # ----------------------------------

        st.markdown("#### 📝 Motivo da consulta")

        motivo = st.text_area(
            "Descreva o motivo ou a observação do agendamento",
            max_chars=200,
            placeholder="Ex.: Consulta de rotina, vacinação, retorno...",
            key="consulta_motivo"
        )

        st.caption("Campo opcional. Máximo de 200 caracteres.")

        st.divider()

        # ----------------------------------
        # BOTÃO DE CADASTRO
        # ----------------------------------

        if st.button(
            "Agendar consulta",
            type="primary",
            use_container_width=True
        ):

            if id_animal is None:
                st.error("Selecione um animal.")

            elif id_veterinario is None:
                st.error("Selecione um veterinário.")

            elif tipo_consulta == "RETORNO" and id_consulta_origem is None:
                st.error("Selecione a consulta de origem do retorno.")

            else:

                data_hora = datetime.combine(
                    data_consulta,
                    horario_consulta
                )

                sucesso, resultado = cadastrar_consulta(
                    id_animal=id_animal,
                    id_veterinario=id_veterinario,
                    tipo_consulta=tipo_consulta,
                    id_consulta_origem=id_consulta_origem,
                    data_hora=data_hora,
                    motivo=motivo
                )

                if sucesso:

                    st.session_state["consulta_sucesso"] = (
                        f"Consulta #{resultado} agendada com sucesso!"
                    )

                    st.rerun()

                else:
                    st.error(resultado)

        # ----------------------------------
        # MENSAGEM DE SUCESSO
        # ----------------------------------

        if st.session_state.get("consulta_sucesso"):

            st.success(st.session_state["consulta_sucesso"])

            del st.session_state["consulta_sucesso"]

    # ======================================
    # INFORMAÇÕES
    # ======================================

    else:

        st.subheader("Regras de agendamento")

        st.markdown("""
        **Consultas iniciais**
        - Não possuem consulta de origem.
        - São registradas com o tipo `INICIAL`.

        **Consultas de retorno**
        - Precisam estar vinculadas a uma consulta anterior.
        - A consulta de origem precisa pertencer ao mesmo animal.
        - A consulta de origem precisa estar com status `REALIZADA`.

        **Horários**
        - Um veterinário não pode possuir duas consultas no mesmo horário.
        - Um animal não pode possuir duas consultas no mesmo horário.
        - Consultas canceladas não bloqueiam novos agendamentos.

        **Status inicial**
        - Toda consulta nova começa como `AGENDADA`.
        """)
