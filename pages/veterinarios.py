
import streamlit as st
import pandas as pd
import re

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from database import get_engine
from ui import (
    cabecalho_pagina,
    navegacao_secoes,
    manter_estado
)


# ==========================================
# CONFIGURAÇÕES
# ==========================================

ESTADOS = [
    "AC", "AL", "AP", "AM", "BA", "CE", "DF",
    "ES", "GO", "MA", "MT", "MS", "MG", "PA",
    "PB", "PR", "PE", "PI", "RJ", "RN", "RS",
    "RO", "RR", "SC", "SE", "SP", "TO"
]


# ==========================================
# NORMALIZAÇÃO
# ==========================================

def normalizar_nome(texto):

    texto = texto.strip().title()

    particulas = {"da", "das", "de", "do", "dos", "e"}
    palavras = texto.split()

    for i in range(1, len(palavras)):
        if palavras[i].lower() in particulas:
            palavras[i] = palavras[i].lower()

    return " ".join(palavras)


def normalizar_email(email):

    return email.strip().lower()


def somente_numeros(valor):

    return re.sub(r"\D", "", valor or "")


# ==========================================
# VALIDAÇÃO DE NOME
# ==========================================

def validar_nome(nome):

    return len(nome.strip().split()) >= 2


# ==========================================
# CPF
# ==========================================

def validar_cpf(cpf):

    cpf = somente_numeros(cpf)

    if len(cpf) != 11 or cpf == cpf[0] * 11:
        return False

    for tamanho in (9, 10):

        soma = sum(
            int(cpf[i]) * (tamanho + 1 - i)
            for i in range(tamanho)
        )

        digito = (soma * 10) % 11

        if digito == 10:
            digito = 0

        if digito != int(cpf[tamanho]):
            return False

    return True


def formatar_cpf(cpf):

    numeros = somente_numeros(cpf)

    if len(numeros) == 11:
        return (
            f"{numeros[:3]}.{numeros[3:6]}."
            f"{numeros[6:9]}-{numeros[9:]}"
        )

    return numeros


# ==========================================
# E-MAIL
# ==========================================

def validar_email(email):

    padrao = (
        r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+"
        r"@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}"
        r"[A-Za-z0-9])?"
        r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}"
        r"[A-Za-z0-9])?)+$"
    )

    return bool(re.fullmatch(padrao, email))


# ==========================================
# TELEFONE
# ==========================================

def validar_telefone(telefone):

    numeros = somente_numeros(telefone)

    return len(numeros) in (10, 11)


def formatar_telefone(telefone):

    numeros = somente_numeros(telefone)

    if len(numeros) == 11:
        return (
            f"({numeros[:2]}) "
            f"{numeros[2:7]}-{numeros[7:]}"
        )

    if len(numeros) == 10:
        return (
            f"({numeros[:2]}) "
            f"{numeros[2:6]}-{numeros[6:]}"
        )

    return telefone


SECAO_PESQUISA = "🔎 Pesquisar"
SECAO_CADASTRO = "➕ Cadastrar"
SECAO_EDICAO = "✏️ Editar"


def abrir_edicao_veterinario(id_veterinario):
    """Vai para a seção de edição já com o veterinário selecionado."""

    st.session_state["veterinario_selecionado"] = id_veterinario
    st.session_state["secao_veterinarios"] = SECAO_EDICAO


# ==========================================
# CARREGAR ESPECIALIDADES
# ==========================================

def carregar_especialidades():

    with get_engine().connect() as connection:

        resultado = connection.execute(
            text("""
                SELECT
                    id_especialidade,
                    nome
                FROM especialidades
                ORDER BY nome
            """)
        ).mappings().all()

    return {
        item["id_especialidade"]: item["nome"]
        for item in resultado
    }


# ==========================================
# VERIFICAR DUPLICIDADE
# ==========================================

def verificar_duplicidade(
    connection,
    cpf,
    crmv,
    id_atual=None
):

    consulta = text("""
        SELECT
            id_veterinario,
            cpf,
            crmv
        FROM veterinarios
        WHERE
            (
                cpf = :cpf
                OR crmv = :crmv
            )
            AND (
                :id_atual IS NULL
                OR id_veterinario <> :id_atual
            )
    """)

    return connection.execute(
        consulta,
        {
            "cpf": cpf,
            "crmv": crmv,
            "id_atual": id_atual
        }
    ).mappings().first()


# ==========================================
# SALVAR ESPECIALIDADES
# ==========================================

def salvar_especialidades(
    connection,
    id_veterinario,
    especialidades
):

    connection.execute(
        text("""
            DELETE FROM veterinario_especialidades
            WHERE id_veterinario = :id
        """),
        {"id": id_veterinario}
    )

    for id_especialidade in especialidades:

        connection.execute(
            text("""
                INSERT INTO veterinario_especialidades (
                    id_veterinario,
                    id_especialidade
                )
                VALUES (
                    :id_veterinario,
                    :id_especialidade
                )
            """),
            {
                "id_veterinario": id_veterinario,
                "id_especialidade": id_especialidade
            }
        )


# ==========================================
# RENDERIZAÇÃO DA PÁGINA
# ==========================================

def render_veterinarios():

    cabecalho_pagina(
        "🩺",
        "Veterinários",
        "Cadastre, consulte e gerencie os profissionais da clínica."
    )


    # ======================================
    # CARREGAMENTO DAS ESPECIALIDADES
    # ======================================

    try:

        especialidades_por_id = carregar_especialidades()

    except Exception as erro:

        st.error(
            f"Não foi possível carregar as especialidades: {erro}"
        )

        return

    if not especialidades_por_id:

        st.warning(
            "Não existem especialidades cadastradas no banco."
        )

        return

    manter_estado(
        "pesquisa_veterinarios",
        "filtro_situacao_veterinarios"
    )

    secao = navegacao_secoes(
        [SECAO_PESQUISA, SECAO_CADASTRO, SECAO_EDICAO],
        "secao_veterinarios"
    )


    # ======================================
    # CADASTRO
    # ======================================

    if secao == SECAO_CADASTRO:

        st.subheader("Identificação profissional")

        with st.form("form_novo_veterinario"):

            col1, col2 = st.columns(2)

            with col1:

                nome = st.text_input(
                    "Nome completo *",
                    placeholder="Ex.: Ana Maria Silva",
                    max_chars=100
                )

                cpf = st.text_input(
                    "CPF *",
                    placeholder="000.000.000-00",
                    max_chars=14
                )

                telefone = st.text_input(
                    "Telefone / WhatsApp *",
                    placeholder="(19) 99999-9999",
                    max_chars=15
                )

            with col2:

                uf_crmv = st.selectbox(
                    "UF do CRMV *",
                    options=ESTADOS,
                    index=ESTADOS.index("SP")
                )

                numero_crmv = st.text_input(
                    "Número do CRMV *",
                    placeholder="Ex.: 12345",
                    max_chars=20
                )

                email = st.text_input(
                    "E-mail",
                    placeholder="profissional@email.com",
                    max_chars=150
                )

            especialidades = st.multiselect(
                "Especialidade(s) *",
                options=list(especialidades_por_id.keys()),
                format_func=lambda item: especialidades_por_id[item]
            )

            responsavel_tecnico = st.checkbox(
                "Este profissional é responsável técnico (RT)"
            )

            st.caption("* Campos obrigatórios")

            salvar = st.form_submit_button(
                "Salvar veterinário",
                use_container_width=True,
                type="primary"
            )

        if salvar:

            nome_limpo = normalizar_nome(nome)
            cpf_numeros = somente_numeros(cpf)
            telefone_numeros = somente_numeros(telefone)
            email_limpo = normalizar_email(email)
            crmv_numeros = somente_numeros(numero_crmv)

            erros = []

            if not validar_nome(nome_limpo):
                erros.append(
                    "Informe o nome completo do veterinário."
                )

            if not validar_cpf(cpf_numeros):
                erros.append(
                    "CPF inválido. Confira os números digitados."
                )

            if not validar_telefone(telefone_numeros):
                erros.append(
                    "Informe um telefone com DDD e número válido."
                )

            if not crmv_numeros:
                erros.append(
                    "Informe o número do CRMV."
                )

            if email_limpo and not validar_email(email_limpo):
                erros.append(
                    "O formato do e-mail informado é inválido."
                )

            if not especialidades:
                erros.append(
                    "Selecione pelo menos uma especialidade."
                )

            if erros:

                for erro in erros:
                    st.error(erro)

            else:

                crmv_completo = (
                    f"CRMV-{uf_crmv}-{crmv_numeros}"
                )

                try:

                    cadastro_concluido = False
                    cpf_duplicado = False
                    crmv_duplicado = False

                    with get_engine().begin() as connection:

                        duplicado = verificar_duplicidade(
                            connection,
                            cpf_numeros,
                            crmv_completo
                        )

                        if duplicado:

                            cpf_duplicado = (
                                duplicado["cpf"] == cpf_numeros
                            )

                            crmv_duplicado = (
                                duplicado["crmv"] == crmv_completo
                            )

                        else:

                            resultado = connection.execute(
                                text("""
                                    INSERT INTO veterinarios (
                                        nome,
                                        cpf,
                                        crmv,
                                        uf_crmv,
                                        telefone,
                                        email,
                                        responsavel_tecnico,
                                        ativo
                                    )
                                    VALUES (
                                        :nome,
                                        :cpf,
                                        :crmv,
                                        :uf_crmv,
                                        :telefone,
                                        :email,
                                        :responsavel_tecnico,
                                        TRUE
                                    )
                                    RETURNING id_veterinario
                                """),
                                {
                                    "nome": nome_limpo,
                                    "cpf": cpf_numeros,
                                    "crmv": crmv_completo,
                                    "uf_crmv": uf_crmv,
                                    "telefone": formatar_telefone(
                                        telefone_numeros
                                    ),
                                    "email": email_limpo or None,
                                    "responsavel_tecnico": responsavel_tecnico
                                }
                            )

                            id_veterinario = resultado.scalar_one()

                            salvar_especialidades(
                                connection,
                                id_veterinario,
                                especialidades
                            )

                            cadastro_concluido = True

                    # A transação foi encerrada e confirmada.
                    # Somente agora atualizamos a interface.

                    if cpf_duplicado:

                        st.error(
                            "Já existe um veterinário "
                            "cadastrado com esse CPF."
                        )

                    elif crmv_duplicado:

                        st.error(
                            "Já existe um veterinário "
                            "cadastrado com esse CRMV."
                        )

                    elif cadastro_concluido:

                        st.session_state[
                            "veterinario_cadastrado"
                        ] = True

                        st.rerun()

                except IntegrityError:

                    st.error(
                        "Não foi possível cadastrar. "
                        "O CPF ou CRMV pode já estar registrado."
                    )

                except Exception as erro:

                    st.error(
                        f"Erro ao cadastrar veterinário: {erro}"
                    )


    if secao == SECAO_CADASTRO:

        if st.session_state.get(
            "veterinario_cadastrado", False
        ):

            st.success(
                "Veterinário cadastrado com sucesso!"
            )

            st.session_state["veterinario_cadastrado"] = False

    if secao == SECAO_PESQUISA:

        # ======================================
        # PESQUISA E LISTAGEM
        # ======================================


        busca = st.text_input(
            "Digite o nome, CPF ou CRMV",
            placeholder="Ex.: Ana Silva, CPF ou CRMV-SP-12345",
            key="pesquisa_veterinarios"
        )

        filtro_status = st.selectbox(
            "Situação do cadastro",
            options=["Todos", "Ativos", "Inativos"],
            key="filtro_situacao_veterinarios"
        )

        try:

            termo = busca.strip()
            cpf_busca = somente_numeros(termo)

            tem_cpf_busca = bool(cpf_busca)

            if filtro_status == "Ativos":
                filtro_ativo = True
            elif filtro_status == "Inativos":
                filtro_ativo = False
            else:
                filtro_ativo = None

            with get_engine().connect() as connection:

                resultado = connection.execute(
                    text("""
                        SELECT
                            v.id_veterinario AS "Código",
                            v.nome AS "Nome",
                            v.crmv AS "CRMV",
                            v.cpf AS "CPF",
                            v.telefone AS "Telefone",
                            v.email AS "E-mail",
                            COALESCE(
                                string_agg(
                                    e.nome,
                                    ', '
                                    ORDER BY e.nome
                                ),
                                'Não informada'
                            ) AS "Especialidades",
                            CASE
                                WHEN v.responsavel_tecnico
                                    THEN 'Sim'
                                ELSE 'Não'
                            END AS "Responsável técnico",
                            CASE
                                WHEN v.ativo
                                    THEN 'Ativo'
                                ELSE 'Inativo'
                            END AS "Situação"
                        FROM veterinarios v
                        LEFT JOIN veterinario_especialidades ve
                            ON ve.id_veterinario = v.id_veterinario
                        LEFT JOIN especialidades e
                            ON e.id_especialidade = ve.id_especialidade
                        WHERE
                            (
                                :termo = ''
                                OR v.nome ILIKE :busca
                                OR v.crmv ILIKE :busca
                                OR (
                                    :tem_cpf_busca = TRUE
                                    AND regexp_replace(
                                        COALESCE(v.cpf, ''),
                                        '[^0-9]',
                                        '',
                                        'g'
                                    ) LIKE :cpf_busca
                                )
                            )
                            AND (
                                :filtro_ativo IS NULL
                                OR v.ativo = :filtro_ativo
                            )
                        GROUP BY v.id_veterinario
                        ORDER BY v.nome
                    """),
                    {
                        "termo": termo,
                        "busca": f"%{termo}%",
                        "cpf_busca": f"%{cpf_busca}%",
                        "tem_cpf_busca": tem_cpf_busca,
                        "filtro_ativo": filtro_ativo
                    }
                )

                dados = pd.DataFrame(
                    resultado.fetchall(),
                    columns=resultado.keys()
                )

            st.metric(
                "Veterinários encontrados",
                len(dados)
            )

            if not dados.empty:

                dados_exibicao = dados.copy()

                dados_exibicao["CPF"] = dados_exibicao["CPF"].map(
                    lambda valor: formatar_cpf(valor)
                    if isinstance(valor, str) and valor
                    else valor
                )

                dados_exibicao["Telefone"] = dados_exibicao["Telefone"].map(
                    lambda valor: formatar_telefone(valor)
                    if isinstance(valor, str) and valor
                    else valor
                )

                dados_exibicao["Situação"] = dados_exibicao["Situação"].map(
                    {
                        "Ativo": "🟢 Ativo",
                        "Inativo": "⚪ Inativo"
                    }
                ).fillna(dados_exibicao["Situação"])

                st.caption(
                    "Clique em uma linha da tabela para selecioná-la e, "
                    "depois, em Editar para alterar os dados."
                )

                evento = st.dataframe(
                    dados_exibicao,
                    use_container_width=True,
                    hide_index=True,
                    on_select="rerun",
                    selection_mode="single-row",
                    column_config={
                        "Código": st.column_config.NumberColumn(
                            "Código",
                            format="%d",
                            width="small"
                        )
                    }
                )

                linhas_selecionadas = list(evento.selection.rows)

                if linhas_selecionadas and linhas_selecionadas[0] < len(dados):

                    registro = dados.iloc[linhas_selecionadas[0]]

                    st.button(
                        f"✏️ Editar {registro['Nome']}",
                        type="primary",
                        on_click=abrir_edicao_veterinario,
                        args=(int(registro["Código"]),),
                        key="btn_editar_veterinario"
                    )

            else:

                st.info(
                    "Nenhum veterinário encontrado."
                )

        except Exception as erro:

            st.error(
                f"Não foi possível consultar os veterinários: {erro}"
            )

    if secao == SECAO_EDICAO:

        # ======================================
        # EDIÇÃO DE VETERINÁRIOS
        # ======================================


        st.write(
            "Pesquise e selecione um profissional para consultar "
            "ou atualizar seus dados cadastrais."
        )

        try:

            with get_engine().connect() as connection:

                veterinarios = connection.execute(
                    text("""
                        SELECT
                            id_veterinario,
                            nome,
                            crmv,
                            uf_crmv,
                            cpf,
                            telefone,
                            email,
                            responsavel_tecnico,
                            ativo
                        FROM veterinarios
                        ORDER BY nome
                    """)
                ).mappings().all()

            if not veterinarios:

                st.info(
                    "Ainda não existem veterinários cadastrados."
                )

            else:

                veterinarios_por_id = {
                    item["id_veterinario"]: item
                    for item in veterinarios
                }

                opcoes_veterinarios = list(
                    veterinarios_por_id.keys()
                )

                # ======================================
                # SELEÇÃO INICIAL EM BRANCO
                # ======================================

                # Esta inicialização é executada apenas uma vez
                # por sessão, evitando que a seleção antiga
                # continue carregada após a atualização do código.

                if not st.session_state.get(
                    "veterinario_selecao_inicializada", False
                ):

                    st.session_state[
                        "veterinario_selecionado"
                    ] = None

                    st.session_state[
                        "veterinario_selecao_inicializada"
                    ] = True

                # Se o veterinário selecionado não existir mais
                # na lista, a seleção volta para o campo vazio.

                selecao_atual = st.session_state.get(
                    "veterinario_selecionado"
                )

                if (
                    selecao_atual is not None
                    and selecao_atual not in opcoes_veterinarios
                ):

                    st.session_state[
                        "veterinario_selecionado"
                    ] = None

                # O selectbox permite pesquisar pelo nome ou CRMV.

                id_selecionado = st.selectbox(
                    "Pesquisar e selecionar veterinário",
                    options=[None] + opcoes_veterinarios,
                    index=0,
                    format_func=lambda item: (
                        "Escolha um veterinário..."
                        if item is None
                        else (
                            f'{veterinarios_por_id[item]["nome"]} '
                            f'— {veterinarios_por_id[item]["crmv"]}'
                        )
                    ),
                    key="veterinario_selecionado"
                )

                # ======================================
                # FORMULÁRIO DE EDIÇÃO
                # ======================================

                # O formulário só aparece depois que o usuário
                # escolher um veterinário.

                if id_selecionado is not None:

                    veterinario = veterinarios_por_id[
                        id_selecionado
                    ]

                    with get_engine().connect() as connection:

                        especialidades_atuais = connection.execute(
                            text("""
                                SELECT id_especialidade
                                FROM veterinario_especialidades
                                WHERE id_veterinario = :id
                            """),
                            {"id": id_selecionado}
                        ).scalars().all()

                    numero_crmv_atual = re.sub(
                        r"^CRMV-[A-Z]{2}-",
                        "",
                        veterinario["crmv"],
                        flags=re.IGNORECASE
                    )

                    uf_atual = (
                        veterinario["uf_crmv"]
                        or "SP"
                    )

                    if uf_atual not in ESTADOS:
                        uf_atual = "SP"

                    cpf_atual = veterinario["cpf"] or ""
                    telefone_atual = veterinario["telefone"] or ""
                    email_atual = veterinario["email"] or ""

                    chave = f"editar_veterinario_{id_selecionado}"

                    with st.form(chave):

                        st.markdown("**Identificação profissional**")

                        col1, col2 = st.columns(2)

                        with col1:

                            nome_edicao = st.text_input(
                                "Nome completo *",
                                value=veterinario["nome"],
                                max_chars=100,
                                key=f"nome_{id_selecionado}"
                            )

                            cpf_edicao = st.text_input(
                                "CPF *",
                                value=formatar_cpf(cpf_atual),
                                max_chars=14,
                                key=f"cpf_{id_selecionado}"
                            )

                            telefone_edicao = st.text_input(
                                "Telefone / WhatsApp *",
                                value=telefone_atual,
                                max_chars=15,
                                key=f"telefone_{id_selecionado}"
                            )

                        with col2:

                            uf_edicao = st.selectbox(
                                "UF do CRMV *",
                                options=ESTADOS,
                                index=ESTADOS.index(uf_atual),
                                key=f"uf_{id_selecionado}"
                            )

                            numero_crmv_edicao = st.text_input(
                                "Número do CRMV *",
                                value=numero_crmv_atual,
                                max_chars=20,
                                key=f"crmv_{id_selecionado}"
                            )

                            email_edicao = st.text_input(
                                "E-mail",
                                value=email_atual,
                                max_chars=150,
                                key=f"email_{id_selecionado}"
                            )

                        especialidades_edicao = st.multiselect(
                            "Especialidade(s) *",
                            options=list(especialidades_por_id.keys()),
                            default=[
                                item
                                for item in especialidades_atuais
                                if item in especialidades_por_id
                            ],
                            format_func=lambda item: (
                                especialidades_por_id[item]
                            ),
                            key=f"especialidades_{id_selecionado}"
                        )

                        rt_edicao = st.checkbox(
                            "Responsável técnico (RT)",
                            value=veterinario["responsavel_tecnico"],
                            key=f"rt_{id_selecionado}"
                        )

                        ativo_edicao = st.checkbox(
                            "Cadastro ativo",
                            value=veterinario["ativo"],
                            key=f"ativo_{id_selecionado}"
                        )

                        salvar_edicao = st.form_submit_button(
                            "Salvar alterações",
                            use_container_width=True,
                            type="primary"
                        )

                    # ======================================
                    # SALVAR ALTERAÇÕES
                    # ======================================

                    if salvar_edicao:

                        nome_limpo = normalizar_nome(nome_edicao)
                        cpf_numeros = somente_numeros(cpf_edicao)
                        telefone_numeros = somente_numeros(
                            telefone_edicao
                        )
                        email_limpo = normalizar_email(email_edicao)
                        crmv_numeros = somente_numeros(
                            numero_crmv_edicao
                        )

                        erros = []

                        if not validar_nome(nome_limpo):
                            erros.append(
                                "Informe o nome completo."
                            )

                        if not validar_cpf(cpf_numeros):
                            erros.append(
                                "CPF inválido."
                            )

                        if not validar_telefone(telefone_numeros):
                            erros.append(
                                "Informe um telefone válido com DDD."
                            )

                        if not crmv_numeros:
                            erros.append(
                                "Informe o número do CRMV."
                            )

                        if email_limpo and not validar_email(email_limpo):
                            erros.append(
                                "E-mail inválido."
                            )

                        if not especialidades_edicao:
                            erros.append(
                                "Selecione pelo menos uma especialidade."
                            )

                        if erros:

                            for erro in erros:
                                st.error(erro)

                        else:

                            crmv_completo = (
                                f"CRMV-{uf_edicao}-{crmv_numeros}"
                            )

                            try:

                                atualizacao_concluida = False
                                cpf_duplicado = False
                                crmv_duplicado = False

                                with get_engine().begin() as connection:

                                    duplicado = verificar_duplicidade(
                                        connection,
                                        cpf_numeros,
                                        crmv_completo,
                                        id_selecionado
                                    )

                                    if duplicado:

                                        cpf_duplicado = (
                                            duplicado["cpf"] == cpf_numeros
                                        )

                                        crmv_duplicado = (
                                            duplicado["crmv"] == crmv_completo
                                        )

                                    else:

                                        connection.execute(
                                            text("""
                                                UPDATE veterinarios
                                                SET
                                                    nome = :nome,
                                                    cpf = :cpf,
                                                    crmv = :crmv,
                                                    uf_crmv = :uf_crmv,
                                                    telefone = :telefone,
                                                    email = :email,
                                                    responsavel_tecnico = :rt,
                                                    ativo = :ativo
                                                WHERE id_veterinario = :id
                                            """),
                                            {
                                                "nome": nome_limpo,
                                                "cpf": cpf_numeros,
                                                "crmv": crmv_completo,
                                                "uf_crmv": uf_edicao,
                                                "telefone": formatar_telefone(
                                                    telefone_numeros
                                                ),
                                                "email": email_limpo or None,
                                                "rt": rt_edicao,
                                                "ativo": ativo_edicao,
                                                "id": id_selecionado
                                            }
                                        )

                                        salvar_especialidades(
                                            connection,
                                            id_selecionado,
                                            especialidades_edicao
                                        )

                                        atualizacao_concluida = True

                                # A transação já foi encerrada e confirmada.

                                if cpf_duplicado:

                                    st.error(
                                        "Outro veterinário já utiliza "
                                        "esse CPF."
                                    )

                                elif crmv_duplicado:

                                    st.error(
                                        "Outro veterinário já utiliza "
                                        "esse CRMV."
                                    )

                                elif atualizacao_concluida:

                                    st.session_state[
                                        "veterinario_atualizado"
                                    ] = True

                                    st.rerun()

                            except IntegrityError:

                                st.error(
                                    "Não foi possível atualizar. "
                                    "Verifique se o CPF ou CRMV já está cadastrado."
                                )

                            except Exception as erro:

                                st.error(
                                    f"Erro ao atualizar veterinário: {erro}"
                                )

                else:

                    st.info(
                        "Pesquise e selecione um veterinário para "
                        "visualizar os dados de edição."
                    )

        except Exception as erro:

            st.error(
                f"Não foi possível carregar os veterinários para edição: {erro}"
            )

        # ======================================
        # MENSAGEM DE SUCESSO DA EDIÇÃO
        # ======================================

        if st.session_state.get(
            "veterinario_atualizado", False
        ):

            st.success(
                "Dados do veterinário atualizados com sucesso!"
            )

            st.session_state["veterinario_atualizado"] = False

