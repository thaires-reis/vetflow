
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
# PADRONIZAÇÃO DE TEXTOS
# ==========================================

def normalizar_iniciais(texto):

    texto = texto.strip().title()

    particulas = {"da", "das", "de", "do", "dos", "e"}
    palavras = texto.split()

    for i in range(1, len(palavras)):
        if palavras[i].lower() in particulas:
            palavras[i] = palavras[i].lower()

    return " ".join(palavras)


def limpar_nome_digitado(chave):

    nome = st.session_state.get(chave, "")

    nome_limpo = "".join(
        caractere
        for caractere in nome
        if caractere.isalpha()
        or caractere.isspace()
        or caractere in "-'"
    )

    st.session_state[chave] = nome_limpo


def normalizar_email_digitado(chave):

    email = st.session_state.get(chave, "")
    st.session_state[chave] = email.lower().strip()


def normalizar_endereco_digitado(chave):

    endereco = st.session_state.get(chave, "")
    st.session_state[chave] = normalizar_iniciais(endereco)


# ==========================================
# VALIDAÇÃO DE NOME COMPLETO
# ==========================================

def validar_nome(nome):

    palavras = nome.strip().split()
    return len(palavras) >= 2


# ==========================================
# VALIDAÇÃO DE CPF
# ==========================================

def validar_cpf(cpf):

    cpf = re.sub(r"\D", "", cpf)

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


# ==========================================
# MÁSCARA DE CPF
# ==========================================

def formatar_cpf(cpf):

    numeros = re.sub(r"\D", "", cpf)

    if len(numeros) == 11:
        return (
            f"{numeros[:3]}.{numeros[3:6]}."
            f"{numeros[6:9]}-{numeros[9:11]}"
        )

    return numeros


def aplicar_mascara_cpf():

    cpf_digitado = st.session_state.get(
        "novo_tutor_cpf", ""
    )

    numeros = re.sub(r"\D", "", cpf_digitado)[:11]

    if len(numeros) == 11:
        numeros = formatar_cpf(numeros)

    st.session_state["novo_tutor_cpf"] = numeros


def aplicar_mascara_cpf_edicao():

    cpf_digitado = st.session_state.get(
        "editar_tutor_cpf", ""
    )

    numeros = re.sub(r"\D", "", cpf_digitado)[:11]

    if len(numeros) == 11:
        numeros = formatar_cpf(numeros)

    st.session_state["editar_tutor_cpf"] = numeros


# ==========================================
# VALIDAÇÃO DE E-MAIL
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
# VALIDAÇÃO DE TELEFONE
# ==========================================

def validar_telefone(telefone, tipo=None):

    numeros = re.sub(r"\D", "", telefone)

    if len(numeros) not in (10, 11):
        return False

    if tipo == "Telefone" and len(numeros) != 10:
        return False

    if tipo == "Celular" and len(numeros) != 11:
        return False

    ddd = numeros[:2]

    ddds_validos = {
        "11", "12", "13", "14", "15", "16", "17", "18", "19",
        "21", "22", "24", "27", "28",
        "31", "32", "33", "34", "35", "37", "38",
        "41", "42", "43", "44", "45", "46", "47", "48", "49",
        "51", "53", "54", "55",
        "61", "62", "63", "64", "65", "66", "67", "68", "69",
        "71", "73", "74", "75", "77", "79",
        "81", "82", "83", "84", "85", "86", "87", "88", "89",
        "91", "92", "93", "94", "95", "96", "97", "98", "99"
    }

    if ddd not in ddds_validos:
        return False

    numero = numeros[2:]

    if len(numero) == 9:
        return numero[0] == "9"

    if len(numero) == 8:
        return numero[0] in "2345"

    return False


# ==========================================
# MÁSCARA DE TELEFONE
# ==========================================

def formatar_telefone(telefone):

    numeros = re.sub(r"\D", "", telefone)

    if len(numeros) == 11:
        return f"({numeros[:2]}){numeros[2:7]}-{numeros[7:]}"

    if len(numeros) == 10:
        return f"({numeros[:2]}){numeros[2:6]}-{numeros[6:]}"

    return numeros


# ==========================================
# IDENTIFICAÇÃO AUTOMÁTICA DO TELEFONE
# ==========================================

def identificar_telefone():

    telefone_digitado = st.session_state.get(
        "novo_tutor_telefone", ""
    )

    numeros = re.sub(r"\D", "", telefone_digitado)[:11]

    if len(numeros) == 10:

        st.session_state["novo_tutor_tipo_telefone"] = "Telefone"
        st.session_state["novo_tutor_telefone"] = formatar_telefone(
            numeros
        )

    elif len(numeros) == 11:

        st.session_state["novo_tutor_tipo_telefone"] = "Celular"
        st.session_state["novo_tutor_telefone"] = formatar_telefone(
            numeros
        )

    else:

        st.session_state["novo_tutor_tipo_telefone"] = ""
        st.session_state["novo_tutor_telefone"] = numeros


def identificar_telefone_edicao():

    telefone_digitado = st.session_state.get(
        "editar_tutor_telefone", ""
    )

    numeros = re.sub(r"\D", "", telefone_digitado)[:11]

    if len(numeros) == 10:

        st.session_state["editar_tutor_tipo_telefone"] = "Telefone"
        st.session_state["editar_tutor_telefone"] = formatar_telefone(
            numeros
        )

    elif len(numeros) == 11:

        st.session_state["editar_tutor_tipo_telefone"] = "Celular"
        st.session_state["editar_tutor_telefone"] = formatar_telefone(
            numeros
        )

    else:

        st.session_state["editar_tutor_tipo_telefone"] = ""
        st.session_state["editar_tutor_telefone"] = numeros


# ==========================================
# MENSAGENS DE VALIDAÇÃO DO TELEFONE
# ==========================================

def mensagem_erro_telefone(tipo):

    if tipo == "Telefone":

        return (
            "Número de telefone inválido. Confira o DDD e informe "
            "um telefone fixo com 10 dígitos, iniciado por 2, 3, 4 ou 5."
        )

    if tipo == "Celular":

        return (
            "Número de celular inválido. Confira o DDD e informe "
            "um celular com 11 dígitos, iniciado por 9."
        )

    return (
        "Informe um telefone fixo com 10 dígitos "
        "ou um celular com 11 dígitos."
    )


# ==========================================
# RÓTULO COM INDICADOR DE VALIDAÇÃO
# ==========================================

def rotulo_com_validacao(rotulo, valido=False):

    if valido:
        return f"{rotulo} :green[✓]"

    return rotulo


# ==========================================
# ESTILO DOS CAMPOS INVÁLIDOS
# ==========================================

def aplicar_estilo_campo_invalido(chaves):

    seletores = ", ".join(
        f".st-key-{chave} input"
        for chave in chaves
    )

    if seletores:

        st.markdown(
            f"""
            <style>
            {seletores} {{
                background-color: #FFF0F0 !important;
                border: 2px solid #DC3545 !important;
                box-shadow: 0 0 0 1px #DC3545 !important;
            }}
            </style>
            """,
            unsafe_allow_html=True
        )


# ==========================================
# VALIDAR IDENTIFICADOR DO TUTOR
# ==========================================

def obter_id_tutor_valido(valor):

    # Não aceita valores booleanos como identificadores.
    if isinstance(valor, bool):
        return None

    # Identificador numérico recebido normalmente do selectbox.
    if isinstance(valor, int):
        return valor

    # Aceita somente texto formado exclusivamente por números.
    # Exemplo: "1" pode ser convertido para 1.
    if isinstance(valor, str) and valor.isdigit():
        return int(valor)

    # Qualquer outro valor é considerado inválido.
    return None


# ==========================================
# CARREGAR DADOS DO TUTOR PARA EDIÇÃO
# ==========================================

def carregar_tutor_edicao():

    tutor_id = obter_id_tutor_valido(
        st.session_state.get("editar_tutor_selecionado")
    )

    # Impede que nomes ou textos exibidos no selectbox
    # sejam enviados para a consulta SQL.

    if tutor_id is None:

        st.session_state.pop(
            "editar_tutor_selecionado", None
        )

        st.session_state.pop(
            "editar_tutor_carregado_id", None
        )

        st.session_state.pop(
            "editar_tutor_nome", None
        )

        st.session_state.pop(
            "editar_tutor_cpf", None
        )

        st.session_state.pop(
            "editar_tutor_telefone", None
        )

        st.session_state.pop(
            "editar_tutor_tipo_telefone", None
        )

        st.session_state.pop(
            "editar_tutor_email", None
        )

        st.session_state.pop(
            "editar_tutor_endereco", None
        )

        return

    try:

        with get_engine().connect() as connection:

            tutor = connection.execute(
                text("""
                    SELECT
                        id_tutor,
                        nome,
                        cpf,
                        telefone,
                        email,
                        endereco
                    FROM tutores
                    WHERE id_tutor = :id
                """),
                {"id": tutor_id}
            ).mappings().first()

        if tutor:

            telefone = tutor["telefone"] or ""
            telefone_numeros = re.sub(r"\D", "", telefone)

            tipo_telefone = ""

            if len(telefone_numeros) == 10:
                tipo_telefone = "Telefone"

            elif len(telefone_numeros) == 11:
                tipo_telefone = "Celular"

            st.session_state["editar_tutor_nome"] = (
                normalizar_iniciais(tutor["nome"] or "")
            )

            st.session_state["editar_tutor_cpf"] = (
                formatar_cpf(tutor["cpf"] or "")
                if tutor["cpf"]
                else ""
            )

            st.session_state["editar_tutor_telefone"] = (
                formatar_telefone(telefone)
            )

            st.session_state["editar_tutor_tipo_telefone"] = (
                tipo_telefone
            )

            st.session_state["editar_tutor_email"] = (
                (tutor["email"] or "").lower().strip()
            )

            st.session_state["editar_tutor_endereco"] = (
                normalizar_iniciais(tutor["endereco"] or "")
            )

            st.session_state["editar_tutor_carregado_id"] = tutor_id

            st.session_state.pop(
                "erro_carregar_edicao", None
            )

        else:

            st.session_state.pop(
                "editar_tutor_selecionado", None
            )

            st.session_state.pop(
                "editar_tutor_carregado_id", None
            )

            st.session_state["erro_carregar_edicao"] = (
                "O tutor selecionado não foi encontrado."
            )

    except Exception as erro:

        st.session_state["erro_carregar_edicao"] = str(erro)

        st.session_state.pop(
            "editar_tutor_carregado_id", None
        )


SECAO_PESQUISA = "🔎 Pesquisar"
SECAO_CADASTRO = "➕ Cadastrar"
SECAO_EDICAO = "✏️ Editar"


# ==========================================
# LIMPAR EDIÇÃO
# ==========================================

def abrir_edicao_tutor(id_tutor):
    """Vai para a seção de edição já com o tutor selecionado e carregado."""

    st.session_state["editar_tutor_selecionado"] = id_tutor

    carregar_tutor_edicao()

    st.session_state["secao_tutores"] = SECAO_EDICAO


def limpar_tutor_edicao():

    chaves = [
        "editar_tutor_selecionado",
        "editar_tutor_nome",
        "editar_tutor_cpf",
        "editar_tutor_telefone",
        "editar_tutor_tipo_telefone",
        "editar_tutor_email",
        "editar_tutor_endereco",
        "editar_tutor_carregado_id"
    ]

    for chave in chaves:
        st.session_state.pop(chave, None)


# ==========================================
# TELA DE TUTORES
# ==========================================

def render_tutores():

    cabecalho_pagina(
        "👥",
        "Tutores",
        "Consulte, pesquise e cadastre os tutores da clínica."
    )

    manter_estado(
        "pesquisa_tutores"
    )

    secao = navegacao_secoes(
        [SECAO_PESQUISA, SECAO_CADASTRO, SECAO_EDICAO],
        "secao_tutores"
    )



    # ==========================================
    # CADASTRO DE TUTORES
    # ==========================================

    if secao == SECAO_CADASTRO:

        st.subheader("Dados do tutor")

        # NOME

        nome_atual = st.session_state.get(
            "novo_tutor_nome", ""
        ).strip()

        nome_valido = validar_nome(nome_atual)

        nome = st.text_input(
            rotulo_com_validacao(
                "Nome completo *",
                nome_valido
            ),
            placeholder="Ex.: Maria Silva",
            max_chars=100,
            key="novo_tutor_nome",
            live="0ms",
            on_change=limpar_nome_digitado,
            args=("novo_tutor_nome",)
        )

        nome_limpo = normalizar_iniciais(nome)
        nome_valido = validar_nome(nome_limpo)

        if bool(nome_limpo) and not nome_valido:

            aplicar_estilo_campo_invalido([
                "novo_tutor_nome"
            ])

            st.error(
                "Informe o nome e o sobrenome do tutor."
            )

        # CPF

        cpf = st.text_input(
            rotulo_com_validacao(
                "CPF",
                len(re.sub(
                    r"\D", "",
                    st.session_state.get("novo_tutor_cpf", "")
                )) == 11
                and validar_cpf(
                    st.session_state.get("novo_tutor_cpf", "")
                )
            ),
            placeholder="000.000.000-00",
            help="Campo opcional. Digite os 11 números do CPF.",
            key="novo_tutor_cpf",
            max_chars=14,
            live="0ms",
            on_change=aplicar_mascara_cpf
        )

        cpf_numeros = re.sub(r"\D", "", cpf)

        cpf_invalido = (
            len(cpf_numeros) == 11
            and not validar_cpf(cpf_numeros)
        )

        if cpf_invalido:

            aplicar_estilo_campo_invalido([
                "novo_tutor_cpf"
            ])

            st.error(
                "CPF inválido. Confira os números digitados."
            )

        # TELEFONE

        telefone_atual = st.session_state.get(
            "novo_tutor_telefone", ""
        )

        tipo_atual = st.session_state.get(
            "novo_tutor_tipo_telefone", ""
        )

        telefone_atual_valido = (
            len(re.sub(r"\D", "", telefone_atual)) in (10, 11)
            and tipo_atual in ("Telefone", "Celular")
            and validar_telefone(telefone_atual, tipo_atual)
        )

        telefone = st.text_input(
            rotulo_com_validacao(
                "Número de telefone *",
                telefone_atual_valido
            ),
            placeholder="(19) 99999-9999",
            help="Digite os números do telefone ou celular.",
            key="novo_tutor_telefone",
            max_chars=14,
            live="0ms",
            on_change=identificar_telefone
        )

        telefone_numeros = re.sub(r"\D", "", telefone)

        tipo_telefone = st.selectbox(
            rotulo_com_validacao(
                "Tipo *",
                telefone_atual_valido
            ),
            options=["", "Telefone", "Celular"],
            format_func=lambda tipo: (
                "Selecione o tipo" if tipo == "" else tipo
            ),
            key="novo_tutor_tipo_telefone"
        )

        telefone_valido = (
            len(telefone_numeros) in (10, 11)
            and tipo_telefone in ("Telefone", "Celular")
            and validar_telefone(telefone, tipo_telefone)
        )

        if len(telefone_numeros) >= 10 and not telefone_valido:

            aplicar_estilo_campo_invalido([
                "novo_tutor_telefone"
            ])

            st.error(mensagem_erro_telefone(tipo_telefone))

        telefone = st.session_state.get(
            "novo_tutor_telefone", telefone
        )

        # E-MAIL

        email_atual = st.session_state.get(
            "novo_tutor_email", ""
        ).strip()

        email_atual_valido = (
            bool(email_atual)
            and validar_email(email_atual)
        )

        email = st.text_input(
            rotulo_com_validacao(
                "E-mail",
                email_atual_valido
            ),
            placeholder="exemplo@email.com",
            help=(
                "Campo opcional. A validação verifica o formato "
                "do endereço, não sua existência."
            ),
            max_chars=150,
            key="novo_tutor_email",
            live="0ms",
            on_change=normalizar_email_digitado,
            args=("novo_tutor_email",)
        )

        email_limpo = email.strip().lower()

        email_invalido = (
            bool(email_limpo)
            and not validar_email(email_limpo)
        )

        if email_invalido:

            aplicar_estilo_campo_invalido([
                "novo_tutor_email"
            ])

            st.error(
                "E-mail inválido. Confira o endereço digitado."
            )

        # ENDEREÇO

        endereco = st.text_input(
            rotulo_com_validacao(
                "Endereço",
                bool(st.session_state.get(
                    "novo_tutor_endereco", ""
                ).strip())
            ),
            max_chars=200,
            key="novo_tutor_endereco",
            on_change=normalizar_endereco_digitado,
            args=("novo_tutor_endereco",)
        )

        st.caption("* Campos obrigatórios")

        # BOTÃO DE CADASTRO

        salvar = st.button(
            "Salvar tutor",
            use_container_width=True,
            type="primary"
        )

        if salvar:

            nome_limpo = normalizar_iniciais(nome)
            cpf_numeros = re.sub(r"\D", "", cpf)[:11]
            telefone_numeros = re.sub(r"\D", "", telefone)
            email_limpo = email.strip().lower()
            endereco_limpo = normalizar_iniciais(endereco)

            if not nome_limpo:

                st.error("Informe o nome do tutor.")

            elif not validar_nome(nome_limpo):

                st.error(
                    "Informe o nome e o sobrenome do tutor."
                )

            elif not telefone_numeros:

                st.error("Informe o telefone do tutor.")

            elif len(telefone_numeros) not in (10, 11):

                st.error(mensagem_erro_telefone(tipo_telefone))

            elif tipo_telefone not in ("Telefone", "Celular"):

                st.error("Selecione o tipo de telefone.")

            elif not validar_telefone(telefone, tipo_telefone):

                st.error(mensagem_erro_telefone(tipo_telefone))

            elif cpf.strip() and (
                len(cpf_numeros) != 11
                or not validar_cpf(cpf_numeros)
            ):

                st.error("Corrija o CPF antes de cadastrar.")

            elif email_limpo and not validar_email(email_limpo):

                st.error("Corrija o e-mail antes de cadastrar.")

            else:

                try:

                    cadastro_realizado = False
                    cpf_existente = False

                    # A transação é aberta e encerrada neste bloco.
                    with get_engine().begin() as connection:

                        if cpf_numeros:

                            resultado_cpf = connection.execute(
                                text("""
                                    SELECT id_tutor
                                    FROM tutores
                                    WHERE cpf = :cpf
                                """),
                                {"cpf": cpf_numeros}
                            ).first()

                            cpf_existente = (
                                resultado_cpf is not None
                            )

                        if not cpf_existente:

                            connection.execute(
                                text("""
                                    INSERT INTO tutores (
                                        nome,
                                        cpf,
                                        telefone,
                                        email,
                                        endereco
                                    )
                                    VALUES (
                                        :nome,
                                        :cpf,
                                        :telefone,
                                        :email,
                                        :endereco
                                    )
                                """),
                                {
                                    "nome": nome_limpo,
                                    "cpf": cpf_numeros or None,
                                    "telefone": formatar_telefone(
                                        telefone_numeros
                                    ),
                                    "email": email_limpo or None,
                                    "endereco": endereco_limpo or None
                                }
                            )

                            cadastro_realizado = True

                    # A transação já foi encerrada e confirmada.
                    # Agora podemos atualizar a interface.

                    if cpf_existente:

                        st.error(
                            "Já existe um tutor cadastrado "
                            "com esse CPF."
                        )

                    elif cadastro_realizado:

                        st.session_state[
                            "tutor_cadastrado"
                        ] = True

                        for chave in [
                            "novo_tutor_nome",
                            "novo_tutor_cpf",
                            "novo_tutor_telefone",
                            "novo_tutor_tipo_telefone",
                            "novo_tutor_email",
                            "novo_tutor_endereco"
                        ]:

                            st.session_state.pop(chave, None)

                        st.rerun()

                except IntegrityError:

                    st.error(
                        "Não foi possível cadastrar. "
                        "Verifique se o CPF já está registrado."
                    )

                except Exception as erro:

                    st.error(
                        f"Não foi possível cadastrar o tutor: {erro}"
                    )


    if secao == SECAO_CADASTRO:

        # ==========================================
        # MENSAGEM DE SUCESSO DO CADASTRO
        # ==========================================

        if st.session_state.get("tutor_cadastrado", False):

            st.success("Tutor cadastrado com sucesso!")

            st.session_state["tutor_cadastrado"] = False

    if secao == SECAO_PESQUISA:

        # ==========================================
        # PESQUISA DE TUTORES
        # ==========================================


        busca = st.text_input(
            "Digite o nome ou CPF do tutor",
            placeholder="Ex.: Maria ou 123.456.789-00",
            key="pesquisa_tutores"
        )

        try:

            termo_busca = busca.strip()
            cpf_busca = re.sub(r"\D", "", termo_busca)

            with get_engine().connect() as connection:

                consulta = text("""
                    SELECT
                        id_tutor AS "Código",
                        nome AS "Nome",
                        cpf AS "CPF",
                        telefone AS "Telefone",
                        email AS "E-mail",
                        endereco AS "Endereço"
                    FROM tutores
                    WHERE
                        :termo = ''
                        OR nome ILIKE :busca_nome
                        OR (
                            :cpf_busca <> ''
                            AND regexp_replace(
                                COALESCE(cpf, ''),
                                '[^0-9]',
                                '',
                                'g'
                            ) LIKE :busca_cpf
                        )
                    ORDER BY nome
                """)

                resultado = connection.execute(
                    consulta,
                    {
                        "termo": termo_busca,
                        "busca_nome": f"%{termo_busca}%",
                        "cpf_busca": cpf_busca,
                        "busca_cpf": f"%{cpf_busca}%"
                    }
                )

                dados = pd.DataFrame(
                    resultado.fetchall(),
                    columns=resultado.keys()
                )

            st.subheader("Tutores cadastrados")

            st.metric(
                "Total de tutores encontrados",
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
                        on_click=abrir_edicao_tutor,
                        args=(int(registro["Código"]),),
                        key="btn_editar_tutor"
                    )

            else:

                st.info(
                    "Nenhum tutor encontrado com os dados informados."
                )

        except Exception as erro:

            st.error(
                f"Não foi possível consultar os tutores: {erro}"
            )

    if secao == SECAO_EDICAO:

        # ==========================================
        # EDIÇÃO DE TUTORES
        # ==========================================


        st.write(
            "Pesquise pelo nome ou CPF diretamente na lista "
            "e selecione um tutor para carregar seus dados."
        )

        try:

            with get_engine().connect() as connection:

                tutores_edicao = connection.execute(
                    text("""
                        SELECT
                            id_tutor,
                            nome,
                            cpf
                        FROM tutores
                        ORDER BY nome
                    """)
                ).mappings().all()

            opcoes_tutores = {
                tutor["id_tutor"]: (
                    f'{tutor["nome"]} — CPF: '
                    f'{formatar_cpf(tutor["cpf"]) if tutor["cpf"] else "Não informado"} '
                    f'— Código {tutor["id_tutor"]}'
                )
                for tutor in tutores_edicao
            }

            # ==========================================
            # PROTEÇÃO CONTRA SELEÇÃO ANTIGA OU INVÁLIDA
            # ==========================================

            selecao_atual = st.session_state.get(
                "editar_tutor_selecionado"
            )

            selecao_id = obter_id_tutor_valido(selecao_atual)

            if (
                selecao_atual is not None
                and (
                    selecao_id is None
                    or selecao_id not in opcoes_tutores
                )
            ):

                st.session_state.pop(
                    "editar_tutor_selecionado", None
                )

                st.session_state.pop(
                    "editar_tutor_carregado_id", None
                )

                st.session_state.pop(
                    "editar_tutor_nome", None
                )

                st.session_state.pop(
                    "editar_tutor_cpf", None
                )

                st.session_state.pop(
                    "editar_tutor_telefone", None
                )

                st.session_state.pop(
                    "editar_tutor_tipo_telefone", None
                )

                st.session_state.pop(
                    "editar_tutor_email", None
                )

                st.session_state.pop(
                    "editar_tutor_endereco", None
                )

            if not tutores_edicao:

                st.info(
                    "Ainda não existem tutores cadastrados."
                )

            else:

                st.selectbox(
                    "Selecione o tutor",
                    options=[None] + list(opcoes_tutores.keys()),
                    format_func=lambda tutor_id: (
                        "Escolha um tutor..."
                        if tutor_id is None
                        else opcoes_tutores[tutor_id]
                    ),
                    key="editar_tutor_selecionado",
                    on_change=carregar_tutor_edicao
                )

            if st.session_state.get("erro_carregar_edicao"):

                st.error(
                    "Não foi possível carregar os dados do tutor: "
                    + st.session_state["erro_carregar_edicao"]
                )

                st.session_state.pop("erro_carregar_edicao", None)

            # Obtém novamente o ID e valida antes de continuar.

            tutor_selecionado = obter_id_tutor_valido(
                st.session_state.get("editar_tutor_selecionado")
            )

            # FORMULÁRIO DE EDIÇÃO

            if tutor_selecionado is not None:

                if st.session_state.get(
                    "editar_tutor_carregado_id"
                ) == tutor_selecionado:

                    st.markdown("#### Dados do tutor")

                    st.caption(
                        "Altere as informações desejadas e salve as alterações."
                    )

                    # NOME

                    nome_edicao = st.text_input(
                        rotulo_com_validacao(
                            "Nome completo *",
                            validar_nome(
                                st.session_state.get(
                                    "editar_tutor_nome", ""
                                )
                            )
                        ),
                        placeholder="Ex.: Maria Silva",
                        max_chars=100,
                        key="editar_tutor_nome",
                        live="0ms",
                        on_change=limpar_nome_digitado,
                        args=("editar_tutor_nome",)
                    )

                    nome_edicao_limpo = normalizar_iniciais(
                        nome_edicao
                    )

                    if (
                        nome_edicao_limpo
                        and not validar_nome(nome_edicao_limpo)
                    ):

                        aplicar_estilo_campo_invalido([
                            "editar_tutor_nome"
                        ])

                        st.error(
                            "Informe o nome e o sobrenome do tutor."
                        )

                    # CPF

                    cpf_edicao = st.text_input(
                        rotulo_com_validacao(
                            "CPF",
                            len(re.sub(
                                r"\D", "",
                                st.session_state.get(
                                    "editar_tutor_cpf", ""
                                )
                            )) == 11
                            and validar_cpf(
                                st.session_state.get(
                                    "editar_tutor_cpf", ""
                                )
                            )
                        ),
                        placeholder="000.000.000-00",
                        help="Campo opcional. Digite os 11 números do CPF.",
                        key="editar_tutor_cpf",
                        max_chars=14,
                        live="0ms",
                        on_change=aplicar_mascara_cpf_edicao
                    )

                    cpf_edicao_numeros = re.sub(
                        r"\D", "", cpf_edicao
                    )[:11]

                    if (
                        len(cpf_edicao_numeros) == 11
                        and not validar_cpf(cpf_edicao_numeros)
                    ):

                        aplicar_estilo_campo_invalido([
                            "editar_tutor_cpf"
                        ])

                        st.error(
                            "CPF inválido. Confira os números digitados."
                        )

                    # TELEFONE

                    telefone_edicao = st.text_input(
                        rotulo_com_validacao(
                            "Número de telefone *",
                            (
                                len(re.sub(
                                    r"\D", "",
                                    st.session_state.get(
                                        "editar_tutor_telefone", ""
                                    )
                                )) in (10, 11)
                                and st.session_state.get(
                                    "editar_tutor_tipo_telefone", ""
                                ) in ("Telefone", "Celular")
                                and validar_telefone(
                                    st.session_state.get(
                                        "editar_tutor_telefone", ""
                                    ),
                                    st.session_state.get(
                                        "editar_tutor_tipo_telefone", ""
                                    )
                                )
                            )
                        ),
                        placeholder="(19) 99999-9999",
                        help="Digite os números do telefone ou celular.",
                        key="editar_tutor_telefone",
                        max_chars=14,
                        live="0ms",
                        on_change=identificar_telefone_edicao
                    )

                    telefone_edicao_numeros = re.sub(
                        r"\D", "", telefone_edicao
                    )

                    tipo_telefone_edicao = st.selectbox(
                        "Tipo *",
                        options=["", "Telefone", "Celular"],
                        format_func=lambda tipo: (
                            "Selecione o tipo"
                            if tipo == ""
                            else tipo
                        ),
                        key="editar_tutor_tipo_telefone"
                    )

                    telefone_edicao_valido = (
                        len(telefone_edicao_numeros) in (10, 11)
                        and tipo_telefone_edicao in (
                            "Telefone", "Celular"
                        )
                        and validar_telefone(
                            telefone_edicao,
                            tipo_telefone_edicao
                        )
                    )

                    if (
                        len(telefone_edicao_numeros) >= 10
                        and not telefone_edicao_valido
                    ):

                        aplicar_estilo_campo_invalido([
                            "editar_tutor_telefone"
                        ])

                        st.error(
                            mensagem_erro_telefone(
                                tipo_telefone_edicao
                            )
                        )

                    # E-MAIL

                    email_edicao = st.text_input(
                        rotulo_com_validacao(
                            "E-mail",
                            (
                                bool(st.session_state.get(
                                    "editar_tutor_email", ""
                                ).strip())
                                and validar_email(
                                    st.session_state.get(
                                        "editar_tutor_email", ""
                                    ).strip()
                                )
                            )
                        ),
                        placeholder="exemplo@email.com",
                        help=(
                            "Campo opcional. A validação verifica o formato "
                            "do endereço, não sua existência."
                        ),
                        max_chars=150,
                        key="editar_tutor_email",
                        live="0ms",
                        on_change=normalizar_email_digitado,
                        args=("editar_tutor_email",)
                    )

                    email_edicao_limpo = email_edicao.strip().lower()

                    email_edicao_valido = (
                        not email_edicao_limpo
                        or validar_email(email_edicao_limpo)
                    )

                    if (
                        email_edicao_limpo
                        and not email_edicao_valido
                    ):

                        aplicar_estilo_campo_invalido([
                            "editar_tutor_email"
                        ])

                        st.error(
                            "E-mail inválido. Confira o endereço digitado."
                        )

                    # ENDEREÇO

                    endereco_edicao = st.text_input(
                        "Endereço",
                        max_chars=200,
                        key="editar_tutor_endereco",
                        on_change=normalizar_endereco_digitado,
                        args=("editar_tutor_endereco",)
                    )

                    st.caption("* Campos obrigatórios")

                    st.divider()

                    coluna_salvar, coluna_cancelar = st.columns(2)

                    with coluna_salvar:

                        salvar_edicao = st.button(
                            "Salvar alterações",
                            use_container_width=True,
                            type="primary"
                        )

                    with coluna_cancelar:

                        cancelar_edicao = st.button(
                            "Cancelar",
                            use_container_width=True
                        )

                    # CANCELAR EDIÇÃO

                    if cancelar_edicao:

                        limpar_tutor_edicao()
                        st.rerun()

                    # SALVAR ALTERAÇÕES

                    if salvar_edicao:

                        nome_edicao_limpo = normalizar_iniciais(
                            nome_edicao
                        )

                        cpf_edicao_numeros = re.sub(
                            r"\D", "", cpf_edicao
                        )[:11]

                        telefone_edicao_numeros = re.sub(
                            r"\D", "", telefone_edicao
                        )

                        email_edicao_limpo = (
                            email_edicao.strip().lower()
                        )

                        endereco_edicao_limpo = normalizar_iniciais(
                            endereco_edicao
                        )

                        if not nome_edicao_limpo:

                            st.error("Informe o nome do tutor.")

                        elif not validar_nome(nome_edicao_limpo):

                            st.error(
                                "Informe o nome e o sobrenome do tutor."
                            )

                        elif not telefone_edicao_numeros:

                            st.error("Informe o telefone do tutor.")

                        elif len(telefone_edicao_numeros) not in (10, 11):

                            st.error(
                                mensagem_erro_telefone(
                                    tipo_telefone_edicao
                                )
                            )

                        elif tipo_telefone_edicao not in (
                            "Telefone", "Celular"
                        ):

                            st.error("Selecione o tipo de telefone.")

                        elif not validar_telefone(
                            telefone_edicao,
                            tipo_telefone_edicao
                        ):

                            st.error(
                                mensagem_erro_telefone(
                                    tipo_telefone_edicao
                                )
                            )

                        elif cpf_edicao.strip() and (
                            len(cpf_edicao_numeros) != 11
                            or not validar_cpf(cpf_edicao_numeros)
                        ):

                            st.error("Corrija o CPF antes de salvar.")

                        elif (
                            email_edicao_limpo
                            and not validar_email(email_edicao_limpo)
                        ):

                            st.error("Corrija o e-mail antes de salvar.")

                        else:

                            try:

                                atualizacao_realizada = False
                                cpf_duplicado = False

                                # Confirma que o identificador é válido
                                # antes de executar qualquer consulta SQL.

                                id_para_atualizar = obter_id_tutor_valido(
                                    tutor_selecionado
                                )

                                if id_para_atualizar is None:

                                    st.error(
                                        "A seleção do tutor é inválida. "
                                        "Selecione novamente o tutor."
                                    )

                                else:

                                    # A transação começa aqui.

                                    with get_engine().begin() as connection:

                                        if cpf_edicao_numeros:

                                            cpf_existente = connection.execute(
                                                text("""
                                                    SELECT id_tutor
                                                    FROM tutores
                                                    WHERE cpf = :cpf
                                                    AND id_tutor <> :id
                                                """),
                                                {
                                                    "cpf": cpf_edicao_numeros,
                                                    "id": id_para_atualizar
                                                }
                                            ).first()

                                        else:

                                            cpf_existente = None

                                        if cpf_existente:

                                            cpf_duplicado = True

                                        else:

                                            resultado_update = connection.execute(
                                                text("""
                                                    UPDATE tutores
                                                    SET
                                                        nome = :nome,
                                                        cpf = :cpf,
                                                        telefone = :telefone,
                                                        email = :email,
                                                        endereco = :endereco
                                                    WHERE id_tutor = :id
                                                """),
                                                {
                                                    "nome": nome_edicao_limpo,
                                                    "cpf": (
                                                        cpf_edicao_numeros or None
                                                    ),
                                                    "telefone": formatar_telefone(
                                                        telefone_edicao_numeros
                                                    ),
                                                    "email": (
                                                        email_edicao_limpo or None
                                                    ),
                                                    "endereco": (
                                                        endereco_edicao_limpo or None
                                                    ),
                                                    "id": id_para_atualizar
                                                }
                                            )

                                            atualizacao_realizada = (
                                                resultado_update.rowcount == 1
                                            )

                                    # A transação já foi concluída.
                                    # Agora podemos atualizar a interface.

                                    if cpf_duplicado:

                                        st.error(
                                            "Este CPF já está cadastrado "
                                            "para outro tutor."
                                        )

                                    elif atualizacao_realizada:

                                        st.session_state[
                                            "tutor_editado"
                                        ] = True

                                        limpar_tutor_edicao()

                                        st.rerun()

                                    else:

                                        st.error(
                                            "Nenhum registro foi atualizado. "
                                            "Verifique se o tutor ainda existe "
                                            "no banco de dados."
                                        )

                            except IntegrityError:

                                st.error(
                                    "Não foi possível atualizar. "
                                    "Verifique se o CPF já está registrado."
                                )

                            except Exception as erro:

                                st.error(
                                    f"Não foi possível atualizar o tutor: {erro}"
                                )

                else:

                    st.info(
                        "Os dados do tutor estão sendo carregados. "
                        "Selecione novamente caso necessário."
                    )

        except Exception as erro:

            st.error(
                f"Não foi possível carregar a lista de tutores: {erro}"
            )

        # ==========================================
        # MENSAGEM DE SUCESSO DA EDIÇÃO
        # ==========================================

        if st.session_state.get("tutor_editado", False):

            st.success("Dados do tutor atualizados com sucesso!")

            st.session_state["tutor_editado"] = False

