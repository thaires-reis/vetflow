
import streamlit as st
import pandas as pd
import base64
import html
import re
import uuid

from datetime import date, datetime
from pathlib import Path
from decimal import Decimal, InvalidOperation
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from database import get_engine
from ui import (
    cabecalho_pagina,
    estado_vazio,
    rotulo_status_consulta,
    navegacao_secoes,
    manter_estado
)


# ==========================================
# CONFIGURAÇÕES
# ==========================================

ESPECIES = [
    "Canina",
    "Felina",
    "Lagomorfo",
    "Ave",
    "Roedor",
    "Réptil",
    "Outro"
]

SEXOS = {
    "": "Selecione o sexo",
    "F": "Feminino",
    "M": "Masculino",
    "I": "Indefinido"
}

PORTES = [
    "Mini",
    "Pequeno",
    "Médio",
    "Grande",
    "Gigante"
]

STATUS_REPRODUTIVOS = [
    "Não informado",
    "Sim",
    "Não"
]

STATUS_PACIENTE = [
    "Ativo",
    "Óbito",
    "Transferido"
]

ALERTAS_MANEJO = [
    "Dócil",
    "Assustado",
    "Bravo/Morde",
    "Usar focinheira"
]

SECAO_PESQUISA = "🔎 Pesquisar"
SECAO_CADASTRO = "➕ Cadastrar"
SECAO_EDICAO = "✏️ Editar ficha"


OPCAO_OUTRA_RACA = "➕ Outra raça"

PASTA_UPLOADS = (
    Path(__file__).resolve().parent.parent
    / "uploads"
    / "animais"
)


# ==========================================
# LIMPEZA DO FORMULÁRIO DE CADASTRO
# ==========================================

def limpar_formulario_cadastro():

    chaves_cadastro = [
        "novo_animal_tutor",
        "novo_animal_nome",
        "novo_animal_especie",
        "novo_animal_outra_especie",
        "novo_animal_raca_opcao",
        "novo_animal_outra_raca",
        "novo_animal_sexo",
        "novo_animal_data",
        "novo_animal_idade_estimada",
        "novo_animal_peso",
        "novo_animal_unidade",
        "novo_animal_pelagem",
        "novo_animal_castrado",
        "novo_animal_data_castracao",
        "novo_animal_microchip",
        "novo_animal_rga",
        "novo_animal_porte",
        "novo_animal_alertas",
        "novo_animal_alergias",
        "novo_animal_status",
        "novo_animal_foto"
    ]

    for chave in chaves_cadastro:
        st.session_state.pop(chave, None)


# ==========================================
# PADRONIZAÇÃO DE TEXTOS
# ==========================================

def normalizar_iniciais(texto):

    texto = (texto or "").strip().title()

    particulas = {"da", "das", "de", "do", "dos", "e"}
    palavras = texto.split()

    for i in range(1, len(palavras)):

        if palavras[i].lower() in particulas:
            palavras[i] = palavras[i].lower()

    return " ".join(palavras)


def normalizar_peso_digitado(chave):

    peso = st.session_state.get(chave, "")

    peso_limpo = "".join(
        caractere
        for caractere in peso
        if caractere.isdigit()
        or caractere in ",."
    )

    separadores = [
        i for i, caractere in enumerate(peso_limpo)
        if caractere in ",."
    ]

    if len(separadores) > 1:

        primeiro = separadores[0]

        peso_limpo = (
            peso_limpo[:primeiro + 1]
            + peso_limpo[primeiro + 1:].replace(",", "").replace(".", "")
        )

    st.session_state[chave] = peso_limpo


# ==========================================
# VALIDAÇÕES
# ==========================================

def validar_nome_animal(nome):

    nome = (nome or "").strip()

    return bool(
        nome
        and re.fullmatch(r"[A-Za-zÀ-ÿ\s'-]+", nome)
    )


def validar_especie_personalizada(especie):

    especie = (especie or "").strip()

    return bool(
        especie
        and re.fullmatch(r"[A-Za-zÀ-ÿ\s'-]+", especie)
        and len(especie) <= 50
    )


def converter_peso(peso):

    peso = str(peso or "").strip()

    if not peso:
        return None

    if "," in peso and "." in peso:
        return None

    try:

        valor = Decimal(peso.replace(",", "."))

        if not valor.is_finite() or valor <= 0:
            return None

        return valor

    except (InvalidOperation, ValueError):

        return None


def converter_para_kg(peso, unidade):

    valor = converter_peso(peso)

    if valor is None:
        return None

    if unidade == "g":
        return valor / Decimal("1000")

    return valor


def validar_microchip(microchip):

    microchip = (microchip or "").strip()

    return (
        not microchip
        or bool(re.fullmatch(r"\d+", microchip))
    )


def obter_id_valido(valor):

    if isinstance(valor, bool):
        return None

    if isinstance(valor, int):
        return valor

    if isinstance(valor, str) and valor.strip().isdigit():
        return int(valor.strip())

    return None


# ==========================================
# PROTEÇÃO CONTRA ANIMAIS DUPLICADOS
# ==========================================

def verificar_animal_duplicado(
    connection,
    tutor_id,
    nome,
    especie,
    outra_especie=None,
    animal_id=None
):
    """
    Verifica se já existe outro animal com a mesma combinação:
    tutor, nome, espécie e espécie personalizada.

    Na edição, ignora o próprio animal.
    """

    consulta = """
        SELECT id_animal
        FROM animais
        WHERE
            id_tutor = :tutor
            AND LOWER(TRIM(nome)) = LOWER(TRIM(:nome))
            AND LOWER(TRIM(especie)) = LOWER(TRIM(:especie))
            AND LOWER(TRIM(COALESCE(outra_especie, ''))) =
                LOWER(TRIM(COALESCE(:outra_especie, '')))
    """

    parametros = {
        "tutor": tutor_id,
        "nome": nome,
        "especie": especie,
        "outra_especie": outra_especie
    }

    if animal_id is not None:

        consulta += " AND id_animal <> :animal_id"

        parametros["animal_id"] = animal_id

    consulta += " LIMIT 1"

    resultado = connection.execute(
        text(consulta),
        parametros
    ).first()

    return resultado is not None


def tratar_erro_integridade(erro):

    mensagem = str(erro.orig).lower()

    if "uq_animais_tutor_nome_especie" in mensagem:

        return (
            "Este animal já está cadastrado para "
            "o tutor selecionado."
        )

    return (
        "Não foi possível salvar os dados. "
        "Verifique as informações e tente novamente."
    )


# ==========================================
# CARREGAR TUTORES
# ==========================================

def carregar_tutores():

    with get_engine().connect() as connection:

        return connection.execute(
            text("""
                SELECT id_tutor, nome
                FROM tutores
                ORDER BY nome
            """)
        ).mappings().all()


# ==========================================
# CARREGAR RAÇAS
# ==========================================

def carregar_racas(especie):

    if not especie:
        return ["SRD - Sem Raça Definida"]

    with get_engine().connect() as connection:

        resultado = connection.execute(
            text("""
                SELECT nome
                FROM racas
                WHERE especie = :especie
                ORDER BY
                    CASE
                        WHEN nome ILIKE 'SRD%' THEN 0
                        ELSE 1
                    END,
                    nome
            """),
            {"especie": especie}
        ).scalars().all()

    racas = list(resultado)

    if not any(
        raca.upper().startswith("SRD")
        for raca in racas
    ):
        racas.insert(0, "SRD - Sem Raça Definida")

    return racas


# ==========================================
# INTERPRETAR ESPÉCIE ANTIGA
# ==========================================

def interpretar_especie(especie, outra_especie=None):

    especie = (especie or "").strip()

    legadas = {
        "Cachorro": "Canina",
        "Gato": "Felina",
        "Coelho": "Lagomorfo"
    }

    if especie in legadas:
        return legadas[especie], ""

    if especie.startswith("Outro - "):

        return (
            "Outro",
            especie.replace("Outro - ", "", 1).strip()
        )

    if especie == "Outro":
        return "Outro", outra_especie or ""

    if especie in ESPECIES:
        return especie, ""

    return "Outro", especie


# ==========================================
# HISTÓRICO DE PESO
# ==========================================

def carregar_ultimo_peso(connection, animal_id):

    return connection.execute(
        text("""
            SELECT
                peso,
                unidade,
                data_registro
            FROM historico_peso
            WHERE id_animal = :id
            ORDER BY data_registro DESC, id_historico_peso DESC
            LIMIT 1
        """),
        {"id": animal_id}
    ).mappings().first()


def registrar_peso(
    connection,
    animal_id,
    peso,
    unidade,
    observacao=None,
    origem="Manual"
):

    valor = converter_peso(peso)

    if valor is None:
        return

    peso_kg = converter_para_kg(valor, unidade)

    connection.execute(
        text("""
            INSERT INTO historico_peso (
                id_animal,
                peso,
                unidade,
                observacao,
                origem
            )
            VALUES (
                :id_animal,
                :peso,
                :unidade,
                :observacao,
                :origem
            )
        """),
        {
            "id_animal": animal_id,
            "peso": valor,
            "unidade": unidade,
            "observacao": observacao,
            "origem": origem
        }
    )

    connection.execute(
        text("""
            UPDATE animais
            SET peso = :peso
            WHERE id_animal = :id
        """),
        {
            "peso": peso_kg,
            "id": animal_id
        }
    )


# ==========================================
# FOTO DO ANIMAL
# ==========================================

def salvar_foto(upload, animal_id):

    if upload is None:
        return None

    PASTA_UPLOADS.mkdir(
        parents=True,
        exist_ok=True
    )

    extensao = Path(upload.name).suffix.lower()

    extensoes_permitidas = [
        ".jpg",
        ".jpeg",
        ".png",
        ".webp"
    ]

    if extensao not in extensoes_permitidas:
        raise ValueError(
            "Formato de imagem não permitido."
        )

    nome_arquivo = (
        f"animal_{animal_id}_{uuid.uuid4().hex[:8]}{extensao}"
    )

    caminho = PASTA_UPLOADS / nome_arquivo

    with open(caminho, "wb") as arquivo:
        arquivo.write(upload.getbuffer())

    return str(
        Path("uploads") / "animais" / nome_arquivo
    )


# ==========================================
# SALVAR ALERTAS
# ==========================================

def salvar_alertas(connection, animal_id, alertas):

    connection.execute(
        text("""
            DELETE FROM animal_alertas_manejo
            WHERE id_animal = :id
        """),
        {"id": animal_id}
    )

    for alerta in alertas:

        connection.execute(
            text("""
                INSERT INTO animal_alertas_manejo (
                    id_animal,
                    alerta
                )
                VALUES (
                    :id_animal,
                    :alerta
                )
            """),
            {
                "id_animal": animal_id,
                "alerta": alerta
            }
        )


# ==========================================
# CARREGAR ANIMAL COMPLETO
# ==========================================

def carregar_animal(animal_id):

    with get_engine().connect() as connection:

        animal = connection.execute(
            text("""
                SELECT *
                FROM animais
                WHERE id_animal = :id
            """),
            {"id": animal_id}
        ).mappings().first()

        if not animal:
            return None, [], None

        alertas = connection.execute(
            text("""
                SELECT alerta
                FROM animal_alertas_manejo
                WHERE id_animal = :id
                ORDER BY alerta
            """),
            {"id": animal_id}
        ).scalars().all()

        ultimo_peso = carregar_ultimo_peso(
            connection,
            animal_id
        )

    return animal, alertas, ultimo_peso


# ==========================================
# HISTÓRICO CLÍNICO DO ANIMAL
# ==========================================

def carregar_historico_clinico(animal_id):

    with get_engine().connect() as connection:

        resultado = connection.execute(
            text("""
                SELECT
                    c.id_consulta,
                    c.tipo_consulta,
                    c.data_hora,
                    c.data_realizada,
                    c.data_cancelamento,
                    c.status,
                    c.motivo,
                    v.nome AS nome_veterinario,
                    t.nome AS nome_tutor,
                    at.data_registro,
                    at.diagnostico,
                    at.procedimentos,
                    at.observacoes
                FROM consultas c
                INNER JOIN veterinarios v
                    ON v.id_veterinario = c.id_veterinario
                INNER JOIN animais a
                    ON a.id_animal = c.id_animal
                INNER JOIN tutores t
                    ON t.id_tutor = a.id_tutor
                LEFT JOIN atendimentos at
                    ON at.id_consulta = c.id_consulta
                WHERE c.id_animal = :id_animal
                ORDER BY c.data_hora DESC, c.id_consulta DESC
            """),
            {"id_animal": animal_id}
        ).mappings().all()

    return resultado


def formatar_data_hora(valor):

    if valor is None or pd.isna(valor):
        return "Não informado"

    return pd.to_datetime(valor).strftime("%d/%m/%Y às %H:%M")


# ==========================================
# LISTA DE ANIMAIS
# ==========================================

def carregar_lista_animais():

    with get_engine().connect() as connection:

        resultado = connection.execute(
            text("""
                SELECT
                    a.id_animal,
                    a.nome,
                    a.especie,
                    a.outra_especie,
                    t.nome AS nome_tutor
                FROM animais a
                INNER JOIN tutores t
                    ON t.id_tutor = a.id_tutor
                ORDER BY a.nome
            """)
        ).mappings().all()

    return resultado


def abrir_edicao_animal(id_animal):
    """Vai para a seção de edição já com o animal selecionado."""

    st.session_state["animal_edicao_id"] = id_animal
    st.session_state["secao_animais"] = SECAO_EDICAO


# ==========================================
# FICHA COMPLETA DO ANIMAL (VISUALIZAÇÃO)
# ==========================================

RAIZ_PROJETO = Path(__file__).resolve().parent.parent

EMOJI_ESPECIE = {
    "Canina": "🐶",
    "Felina": "🐱",
    "Lagomorfo": "🐰",
    "Ave": "🐦",
    "Roedor": "🐹",
    "Réptil": "🦎"
}

TIPOS_IMAGEM = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp"
}


def idade_texto(nascimento):

    if nascimento is None:
        return ""

    if isinstance(nascimento, datetime):
        nascimento = nascimento.date()

    hoje = date.today()

    if nascimento > hoje:
        return ""

    anos = (
        hoje.year - nascimento.year
        - ((hoje.month, hoje.day) < (nascimento.month, nascimento.day))
    )

    meses = (
        hoje.month - nascimento.month - (hoje.day < nascimento.day)
    ) % 12

    partes = []

    if anos:
        partes.append(f"{anos} ano" + ("s" if anos > 1 else ""))

    if meses:
        partes.append(f"{meses} " + ("mês" if meses == 1 else "meses"))

    return " e ".join(partes) if partes else "menos de 1 mês"


def foto_em_base64(foto_caminho):

    if not foto_caminho:
        return None

    caminho = (RAIZ_PROJETO / foto_caminho).resolve()

    if not caminho.is_relative_to(RAIZ_PROJETO) or not caminho.is_file():
        return None

    tipo = TIPOS_IMAGEM.get(caminho.suffix.lower())

    if tipo is None:
        return None

    conteudo = base64.b64encode(caminho.read_bytes()).decode("ascii")

    return f"data:{tipo};base64,{conteudo}"


def telefone_legivel(telefone):

    numeros = re.sub(r"\D", "", telefone or "")

    if len(numeros) == 11:
        return f"({numeros[:2]}) {numeros[2:7]}-{numeros[7:]}"

    if len(numeros) == 10:
        return f"({numeros[:2]}) {numeros[2:6]}-{numeros[6:]}"

    return telefone or ""


def carregar_tutor_resumo(id_tutor):

    with get_engine().connect() as connection:

        return connection.execute(
            text("""
                SELECT nome, telefone, email
                FROM tutores
                WHERE id_tutor = :id
            """),
            {"id": id_tutor}
        ).mappings().first()


def _linha_ficha(icone, rotulo, valor):

    return (
        '<div class="vf-ficha-linha">'
        f'<span class="vf-ficha-ico">{icone}</span>'
        '<div style="min-width:0;">'
        f'<div class="vf-ficha-rot">{html.escape(rotulo)}</div>'
        f'<div class="vf-ficha-val">{html.escape(str(valor))}</div>'
        '</div>'
        '</div>'
    )


def render_ficha_animal(animal_id):

    animal, alertas, ultimo_peso = carregar_animal(animal_id)

    if not animal:
        st.warning("Não foi possível localizar a ficha deste animal.")
        return

    especie = (
        animal["outra_especie"]
        if animal["especie"] == "Outro" and animal["outra_especie"]
        else animal["especie"]
    )

    # ---- foto ou avatar ----

    foto = foto_em_base64(animal["foto_caminho"])

    if foto:
        imagem = f'<img class="vf-ficha-foto" src="{foto}" alt="Foto do animal">'
    else:
        emoji = EMOJI_ESPECIE.get(animal["especie"], "🐾")
        imagem = f'<div class="vf-ficha-foto-vazia">{emoji}</div>'

    # ---- situação ----

    situacao = animal["status_paciente"] or "Ativo"

    classe_situacao = {
        "Ativo": "vf-badge-ok",
        "Transferido": "vf-badge-info"
    }.get(situacao, "vf-badge-neutro")

    subtitulo = " · ".join(
        parte for parte in [especie, animal["raca"]] if parte
    )

    # ---- linhas de dados ----

    linhas = []

    if animal["data_nascimento"]:

        nascimento = animal["data_nascimento"]
        idade = idade_texto(nascimento)

        if idade and animal["idade_estimada"]:
            idade = f"~{idade}"

        texto = nascimento.strftime("%d/%m/%Y")

        if idade:
            texto += f" ({idade})"

        linhas.append(_linha_ficha("🎂", "Nascimento", texto))

    sexo = SEXOS.get(animal["sexo"] or "", "")

    if sexo and animal["sexo"]:
        linhas.append(_linha_ficha("⚥", "Sexo", sexo))

    if ultimo_peso and ultimo_peso["peso"] is not None:

        peso = f"{float(ultimo_peso['peso']):.2f}".replace(".", ",")

        linhas.append(
            _linha_ficha(
                "⚖️",
                "Último peso",
                f"{peso} {ultimo_peso['unidade'] or ''}".strip()
            )
        )

    if animal["porte"]:
        linhas.append(_linha_ficha("📏", "Porte", animal["porte"]))

    if animal["castrado"] and animal["castrado"] != "Não informado":

        texto = (
            "Sim" if animal["castrado"] == "Sim" else "Não"
        )

        if animal["castrado"] == "Sim" and animal["data_castracao"]:
            texto += f" ({animal['data_castracao'].strftime('%d/%m/%Y')})"

        linhas.append(_linha_ficha("✂️", "Castrado", texto))

    if animal["pelagem_cor"]:
        linhas.append(_linha_ficha("🎨", "Pelagem / cor", animal["pelagem_cor"]))

    if animal["microchip"]:
        linhas.append(_linha_ficha("🔖", "Microchip", animal["microchip"]))

    if animal["rga_pedigree"]:
        linhas.append(_linha_ficha("📄", "RGA / Pedigree", animal["rga_pedigree"]))

    grade = (
        f'<div class="vf-ficha-grid">{"".join(linhas)}</div>'
        if linhas
        else ""
    )

    # ---- tutor ----

    tutor = carregar_tutor_resumo(animal["id_tutor"])

    secao_tutor = ""

    if tutor:

        contato = [
            _linha_ficha("👤", "Nome", tutor["nome"])
        ]

        if tutor["telefone"]:
            contato.append(
                _linha_ficha(
                    "📞",
                    "Telefone",
                    telefone_legivel(tutor["telefone"])
                )
            )

        if tutor["email"]:
            contato.append(_linha_ficha("✉️", "E-mail", tutor["email"]))

        secao_tutor = (
            '<div class="vf-ficha-secao">'
            '<div class="vf-ficha-secao-titulo">Tutor responsável</div>'
            f'<div class="vf-ficha-grid" style="border-top:none;'
            f'padding-top:0;margin-top:0;">{"".join(contato)}</div>'
            '</div>'
        )

    # ---- alertas de manejo ----

    secao_alertas = ""

    if alertas:

        classes = {
            "Dócil": "vf-chip-ok",
            "Assustado": "vf-chip-atencao",
            "Bravo/Morde": "vf-chip-perigo",
            "Usar focinheira": "vf-chip-perigo"
        }

        chips = "".join(
            f'<span class="vf-chip {classes.get(alerta, "vf-chip-atencao")}">'
            f'{html.escape(alerta)}</span>'
            for alerta in alertas
        )

        secao_alertas = (
            '<div class="vf-ficha-secao">'
            '<div class="vf-ficha-secao-titulo">Alertas de manejo</div>'
            f'{chips}'
            '</div>'
        )

    # ---- alergias e restrições ----

    secao_alergias = ""

    if animal["alergias_restricoes"]:

        secao_alergias = (
            '<div class="vf-ficha-secao">'
            '<div class="vf-ficha-secao-titulo">'
            'Alergias e restrições</div>'
            f'<div class="vf-ficha-val">'
            f'{html.escape(animal["alergias_restricoes"])}</div>'
            '</div>'
        )

    with st.container(border=True):

        topo = (
            '<div class="vf-ficha-topo">'
            f'{imagem}'
            f'<p class="vf-ficha-nome">{html.escape(animal["nome"])}</p>'
            f'<p class="vf-ficha-sub">{html.escape(subtitulo)}</p>'
            f'<span class="vf-badge {classe_situacao}">'
            f'{html.escape(situacao)}</span>'
            '</div>'
        )

        st.markdown(
            topo + grade + secao_tutor + secao_alertas + secao_alergias,
            unsafe_allow_html=True
        )

        # ---- histórico clínico resumido ----

        historico = carregar_historico_clinico(animal_id)

        st.markdown(
            '<div class="vf-ficha-secao-titulo" '
            'style="margin-top:16px;">Histórico clínico</div>',
            unsafe_allow_html=True
        )

        if not historico:

            st.caption(
                "Este animal ainda não possui consultas registradas."
            )

        else:

            tabela = pd.DataFrame([
                {
                    "Data": registro["data_hora"],
                    "Tipo": (
                        "Retorno"
                        if registro["tipo_consulta"] == "RETORNO"
                        else "Inicial"
                    ),
                    "Status": rotulo_status_consulta(registro["status"]),
                    "Veterinário": registro["nome_veterinario"],
                    "Diagnóstico": registro["diagnostico"] or "—"
                }
                for registro in historico
            ])

            st.dataframe(
                tabela,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Data": st.column_config.DatetimeColumn(
                        "Data",
                        format="DD/MM/YYYY HH:mm"
                    )
                }
            )

        st.caption(
            "Para alterar os dados ou a foto, use a aba "
            "“Editar ficha”."
        )


# ==========================================
# TELA PRINCIPAL
# ==========================================

def render_animais():

    # ======================================
    # LIMPAR CAMPOS APÓS CADASTRO
    # ======================================

    if st.session_state.get(
        "limpar_cadastro_animal",
        False
    ):

        limpar_formulario_cadastro()

        st.session_state["limpar_cadastro_animal"] = False

    # ======================================
    # TÍTULO
    # ======================================

    cabecalho_pagina(
        "🐶",
        "Animais",
        "Cadastre, consulte e acompanhe as informações dos pacientes."
    )

    manter_estado(
        "pesquisa_animais"
    )

    secao = navegacao_secoes(
        [SECAO_PESQUISA, SECAO_CADASTRO, SECAO_EDICAO],
        "secao_animais"
    )



    # ======================================
    # CADASTRO DE ANIMAIS
    # ======================================

    if secao == SECAO_CADASTRO:

        st.subheader("Cadastro rápido")

        try:

            tutores = carregar_tutores()

        except Exception as erro:

            st.error(
                f"Não foi possível carregar os tutores: {erro}"
            )

            tutores = []

        opcoes_tutores = {
            tutor["id_tutor"]: tutor["nome"]
            for tutor in tutores
        }

        tutor_id = st.selectbox(
            "Tutor responsável *",
            options=[None] + list(opcoes_tutores.keys()),
            format_func=lambda valor: (
                "Selecione o tutor"
                if valor is None
                else opcoes_tutores[valor]
            ),
            key="novo_animal_tutor"
        )

        nome = st.text_input(
            "Nome do animal *",
            placeholder="Ex.: Mel",
            max_chars=100,
            key="novo_animal_nome"
        )

        especie = st.selectbox(
            "Espécie *",
            options=[""] + ESPECIES,
            format_func=lambda valor: (
                "Selecione a espécie"
                if valor == ""
                else valor
            ),
            key="novo_animal_especie"
        )

        outra_especie = ""

        if especie == "Outro":

            outra_especie = st.text_input(
                "Informe a espécie *",
                placeholder="Ex.: Calopsita",
                max_chars=50,
                key="novo_animal_outra_especie"
            )

        racas = (
            carregar_racas(especie)
            if especie
            else []
        )

        opcoes_racas = racas + [OPCAO_OUTRA_RACA]

        raca_opcao = st.selectbox(
            "Raça",
            options=opcoes_racas,
            key="novo_animal_raca_opcao"
        ) if opcoes_racas else OPCAO_OUTRA_RACA

        outra_raca = ""

        if raca_opcao == OPCAO_OUTRA_RACA:

            outra_raca = st.text_input(
                "Informe a raça",
                placeholder="Digite a raça",
                max_chars=80,
                key="novo_animal_outra_raca"
            )

        raca_final = (
            normalizar_iniciais(outra_raca)
            if raca_opcao == OPCAO_OUTRA_RACA
            else raca_opcao
        )

        coluna_sexo, coluna_data = st.columns(2)

        with coluna_sexo:

            sexo = st.selectbox(
                "Sexo",
                options=list(SEXOS.keys()),
                format_func=lambda valor: SEXOS[valor],
                key="novo_animal_sexo"
            )

        with coluna_data:

            data_nascimento = st.date_input(
                "Data de nascimento",
                value=None,
                format="DD/MM/YYYY",
                key="novo_animal_data"
            )

        idade_estimada = st.checkbox(
            "A data de nascimento é estimada?",
            key="novo_animal_idade_estimada"
        )

        coluna_peso, coluna_unidade = st.columns([2, 1])

        with coluna_peso:

            peso = st.text_input(
                "Peso atual",
                placeholder="Ex.: 5,5",
                key="novo_animal_peso"
            )

        with coluna_unidade:

            unidade_peso = st.selectbox(
                "Unidade",
                options=["kg", "g"],
                key="novo_animal_unidade"
            )

        st.divider()

        # ==================================
        # FICHA COMPLETA
        # ==================================

        st.subheader("Ficha completa")

        pelagem_cor = st.text_input(
            "Pelagem / Cor",
            placeholder="Ex.: Preto e branco",
            max_chars=100,
            key="novo_animal_pelagem"
        )

        coluna_castrado, coluna_castracao = st.columns(2)

        with coluna_castrado:

            castrado = st.selectbox(
                "Castrado?",
                options=STATUS_REPRODUTIVOS,
                key="novo_animal_castrado"
            )

        with coluna_castracao:

            data_castracao = st.date_input(
                "Data da castração",
                value=None,
                format="DD/MM/YYYY",
                disabled=castrado != "Sim",
                key="novo_animal_data_castracao"
            )

        coluna_microchip, coluna_rga = st.columns(2)

        with coluna_microchip:

            microchip = st.text_input(
                "Microchip",
                placeholder="Somente números",
                max_chars=30,
                key="novo_animal_microchip"
            )

        with coluna_rga:

            rga_pedigree = st.text_input(
                "RGA / Pedigree",
                max_chars=100,
                key="novo_animal_rga"
            )

        porte = st.selectbox(
            "Porte",
            options=["Não informado"] + PORTES,
            key="novo_animal_porte"
        )

        alertas = st.multiselect(
            "Temperamento / Alertas de manejo",
            options=ALERTAS_MANEJO,
            key="novo_animal_alertas"
        )

        alergias = st.text_area(
            "Alergias e restrições",
            placeholder=(
                "Informe alergias, restrições alimentares "
                "ou cuidados especiais..."
            ),
            key="novo_animal_alergias"
        )

        status_paciente = st.selectbox(
            "Situação do paciente",
            options=STATUS_PACIENTE,
            key="novo_animal_status"
        )

        foto = st.file_uploader(
            "Foto do animal",
            type=["jpg", "jpeg", "png", "webp"],
            key="novo_animal_foto"
        )

        # ==================================
        # BOTÃO DE SALVAMENTO
        # ==================================

        salvar = st.button(
            "Salvar animal",
            type="primary",
            use_container_width=True,
            key="botao_salvar_animal"
        )

        if salvar:

            nome_limpo = normalizar_iniciais(nome)

            peso_convertido = (
                converter_peso(peso)
                if peso.strip()
                else None
            )

            especie_final = (
                "Outro"
                if especie == "Outro"
                else especie
            )

            outra_especie_final = (
                normalizar_iniciais(outra_especie)
                if especie == "Outro"
                else None
            )

            # ==============================
            # VALIDAÇÕES
            # ==============================

            if tutor_id is None:

                st.error(
                    "Selecione o tutor responsável."
                )

            elif not validar_nome_animal(nome_limpo):

                st.error(
                    "Informe um nome válido, sem números "
                    "ou caracteres especiais."
                )

            elif not especie:

                st.error(
                    "Selecione a espécie."
                )

            elif (
                especie == "Outro"
                and not validar_especie_personalizada(
                    outra_especie
                )
            ):

                st.error(
                    "Informe uma espécie válida."
                )

            elif peso.strip() and peso_convertido is None:

                st.error(
                    "Informe um peso válido maior que zero."
                )

            elif peso_convertido is not None and (
                converter_para_kg(
                    peso_convertido,
                    unidade_peso
                ) <= 0
            ):

                st.error(
                    "O peso informado é inválido."
                )

            elif not validar_microchip(microchip):

                st.error(
                    "O microchip deve conter somente números."
                )

            elif (
                castrado != "Sim"
                and data_castracao is not None
            ):

                st.error(
                    "A data de castração só pode ser informada "
                    "quando o animal está castrado."
                )

            elif (
                raca_opcao == OPCAO_OUTRA_RACA
                and not raca_final
            ):

                st.error(
                    "Informe a raça do animal."
                )

            else:

                try:

                    with get_engine().begin() as connection:

                        tutor_existente = connection.execute(
                            text("""
                                SELECT id_tutor
                                FROM tutores
                                WHERE id_tutor = :id
                            """),
                            {"id": tutor_id}
                        ).first()

                        if not tutor_existente:

                            raise ValueError(
                                "O tutor selecionado não foi encontrado."
                            )

                        # Verifica duplicidade antes do cadastro.
                        if verificar_animal_duplicado(
                            connection,
                            tutor_id,
                            nome_limpo,
                            especie_final,
                            outra_especie_final
                        ):

                            raise ValueError(
                                "Este animal já está cadastrado "
                                "para o tutor selecionado."
                            )

                        resultado = connection.execute(
                            text("""
                                INSERT INTO animais (
                                    id_tutor,
                                    nome,
                                    especie,
                                    outra_especie,
                                    raca,
                                    sexo,
                                    data_nascimento,
                                    peso,
                                    pelagem_cor,
                                    idade_estimada,
                                    castrado,
                                    data_castracao,
                                    microchip,
                                    rga_pedigree,
                                    porte,
                                    alergias_restricoes,
                                    status_paciente
                                )
                                VALUES (
                                    :id_tutor,
                                    :nome,
                                    :especie,
                                    :outra_especie,
                                    :raca,
                                    :sexo,
                                    :data_nascimento,
                                    :peso,
                                    :pelagem_cor,
                                    :idade_estimada,
                                    :castrado,
                                    :data_castracao,
                                    :microchip,
                                    :rga_pedigree,
                                    :porte,
                                    :alergias,
                                    :status
                                )
                                RETURNING id_animal
                            """),
                            {
                                "id_tutor": tutor_id,
                                "nome": nome_limpo,
                                "especie": especie_final,
                                "outra_especie": outra_especie_final,
                                "raca": raca_final or None,
                                "sexo": sexo or None,
                                "data_nascimento": data_nascimento,
                                "peso": None,
                                "pelagem_cor": pelagem_cor.strip() or None,
                                "idade_estimada": idade_estimada,
                                "castrado": castrado,
                                "data_castracao": (
                                    data_castracao
                                    if castrado == "Sim"
                                    else None
                                ),
                                "microchip": microchip.strip() or None,
                                "rga_pedigree": rga_pedigree.strip() or None,
                                "porte": (
                                    porte
                                    if porte != "Não informado"
                                    else None
                                ),
                                "alergias": alergias.strip() or None,
                                "status": status_paciente
                            }
                        )

                        animal_id = resultado.scalar_one()

                        if peso_convertido is not None:

                            registrar_peso(
                                connection,
                                animal_id,
                                peso_convertido,
                                unidade_peso,
                                "Peso registrado no cadastro inicial",
                                "Cadastro inicial"
                            )

                        salvar_alertas(
                            connection,
                            animal_id,
                            alertas
                        )

                        if foto is not None:

                            caminho_foto = salvar_foto(
                                foto,
                                animal_id
                            )

                            connection.execute(
                                text("""
                                    UPDATE animais
                                    SET foto_caminho = :caminho
                                    WHERE id_animal = :id
                                """),
                                {
                                    "caminho": caminho_foto,
                                    "id": animal_id
                                }
                            )

                    st.session_state[
                        "mensagem_animal_cadastrado"
                    ] = "Animal cadastrado com sucesso!"

                    st.session_state[
                        "limpar_cadastro_animal"
                    ] = True

                    st.rerun()

                except ValueError as erro:

                    st.error(str(erro))

                except IntegrityError as erro:

                    st.error(tratar_erro_integridade(erro))

                except Exception as erro:

                    st.error(
                        f"Não foi possível cadastrar o animal: {erro}"
                    )


    if secao == SECAO_CADASTRO:

        # ======================================
        # MENSAGEM DE CONFIRMAÇÃO
        # ======================================

        if st.session_state.get(
            "mensagem_animal_cadastrado"
        ):

            st.success(
                st.session_state["mensagem_animal_cadastrado"]
            )

            st.session_state.pop(
                "mensagem_animal_cadastrado",
                None
            )

    if secao == SECAO_PESQUISA:

        # ======================================
        # PESQUISA DE ANIMAIS
        # ======================================



        busca = st.text_input(
            "Digite o nome do animal, espécie, raça, nome ou CPF do tutor",
            placeholder="Ex.: Mel, Canina, Labrador, Maria ou CPF do tutor",
            key="pesquisa_animais"
        )

        try:

            with get_engine().connect() as connection:

                resultado = connection.execute(
                    text("""
                        SELECT
                            a.id_animal AS "Código",
                            a.nome AS "Animal",
                            CASE
                                WHEN a.especie = 'Outro'
                                    THEN COALESCE(a.outra_especie, 'Outro')
                                ELSE a.especie
                            END AS "Espécie",
                            a.raca AS "Raça",
                            CASE
                                WHEN a.sexo = 'F' THEN 'Feminino'
                                WHEN a.sexo = 'M' THEN 'Masculino'
                                WHEN a.sexo = 'I' THEN 'Indefinido'
                                ELSE 'Não informado'
                            END AS "Sexo",
                            a.data_nascimento AS "Nascimento",
                            hp.peso AS "Último peso",
                            hp.unidade AS "Unidade",
                            a.status_paciente AS "Situação",
                            t.nome AS "Tutor responsável"
                        FROM animais a
                        INNER JOIN tutores t
                            ON t.id_tutor = a.id_tutor
                        LEFT JOIN LATERAL (
                            SELECT peso, unidade
                            FROM historico_peso
                            WHERE id_animal = a.id_animal
                            ORDER BY
                                data_registro DESC,
                                id_historico_peso DESC
                            LIMIT 1
                        ) hp ON TRUE
                        WHERE
                            :termo = ''
                            OR a.nome ILIKE :busca
                            OR a.especie ILIKE :busca
                            OR COALESCE(a.outra_especie, '') ILIKE :busca
                            OR COALESCE(a.raca, '') ILIKE :busca
                            OR t.nome ILIKE :busca
                            OR COALESCE(t.cpf, '') ILIKE :busca
                        ORDER BY a.nome
                    """),
                    {
                        "termo": busca.strip(),
                        "busca": f"%{busca.strip()}%"
                    }
                )

                dados = pd.DataFrame(
                    resultado.fetchall(),
                    columns=resultado.keys()
                )

            st.metric(
                "Total de animais encontrados",
                len(dados)
            )

            if not dados.empty:

                dados_exibicao = dados.copy()

                dados_exibicao["Situação"] = dados_exibicao["Situação"].map(
                    {
                        "Ativo": "🟢 Ativo",
                        "Óbito": "⚫ Óbito",
                        "Transferido": "🔵 Transferido"
                    }
                ).fillna(dados_exibicao["Situação"])

                termo_pesquisa = busca.strip()

                coluna_tabela, coluna_ficha = st.columns(
                    [1.3, 1],
                    gap="large"
                )

                with coluna_tabela:

                    st.caption(
                        "Clique em uma linha para ver a ficha completa "
                        "do animal."
                    )

                    evento = st.dataframe(
                        dados_exibicao,
                        use_container_width=True,
                        hide_index=True,
                        on_select="rerun",
                        selection_mode="single-row",
                        column_order=[
                            "Animal",
                            "Espécie",
                            "Raça",
                            "Tutor responsável",
                            "Situação"
                        ]
                    )

                linhas_selecionadas = list(evento.selection.rows)

                posicao = None

                if linhas_selecionadas:
                    posicao = linhas_selecionadas[0]
                elif termo_pesquisa:
                    posicao = 0

                if posicao is not None and posicao >= len(dados):
                    posicao = 0

                with coluna_ficha:

                    if posicao is None:

                        estado_vazio(
                            "🐾",
                            "Pesquise um animal ou selecione uma linha "
                            "da tabela para ver a ficha completa."
                        )

                    else:

                        id_selecionado = int(dados.iloc[posicao]["Código"])

                        st.button(
                            "✏️ Editar ficha deste animal",
                            type="primary",
                            use_container_width=True,
                            on_click=abrir_edicao_animal,
                            args=(id_selecionado,),
                            key="btn_editar_animal"
                        )

                        try:

                            render_ficha_animal(id_selecionado)

                        except Exception as erro:

                            st.error(
                                f"Não foi possível carregar a ficha: {erro}"
                            )

            else:

                st.info(
                    "Nenhum animal encontrado."
                )

        except Exception as erro:

            st.error(
                f"Não foi possível consultar os animais: {erro}"
            )

    if secao == SECAO_EDICAO:

        # ======================================
        # EDIÇÃO DE ANIMAIS
        # ======================================



        try:

            animais = carregar_lista_animais()

            opcoes = {
                animal["id_animal"]: (
                    f'{animal["nome"]} — '
                    f'{animal["especie"]} — '
                    f'Tutor: {animal["nome_tutor"]} — '
                    f'Código {animal["id_animal"]}'
                )
                for animal in animais
            }

            animal_id = st.selectbox(
                "Selecione o animal",
                options=[None] + list(opcoes.keys()),
                format_func=lambda valor: (
                    "Escolha um animal..."
                    if valor is None
                    else opcoes[valor]
                ),
                key="animal_edicao_id"
            )

            if animal_id is not None:

                animal, alertas_atuais, ultimo_peso = carregar_animal(
                    animal_id
                )

                if animal:

                    # ======================================
                    # HISTÓRICO CLÍNICO
                    # ======================================

                    st.markdown("### 🩺 Histórico clínico")

                    historico = carregar_historico_clinico(animal_id)

                    if not historico:

                        st.info(
                            "Este animal ainda não possui consultas registradas."
                        )

                    else:

                        st.caption(
                            f"{len(historico)} consulta(s) encontrada(s) "
                            "para este animal."
                        )

                        for registro in historico:

                            status = (registro["status"] or "").upper()
                            data_agendada = formatar_data_hora(
                                registro["data_hora"]
                            )

                            with st.expander(
                                f"Consulta #{registro['id_consulta']} — "
                                f"{status} — {data_agendada}",
                                expanded=False
                            ):

                                coluna_data, coluna_status = st.columns(2)

                                with coluna_data:
                                    st.write("**Data agendada**")
                                    st.write(data_agendada)

                                with coluna_status:
                                    st.write("**Status**")
                                    st.write(status or "Não informado")

                                coluna_tutor, coluna_veterinario = st.columns(2)

                                with coluna_tutor:
                                    st.write("**Tutor responsável**")
                                    st.write(
                                        registro["nome_tutor"] or "Não informado"
                                    )

                                with coluna_veterinario:
                                    st.write("**Veterinário**")
                                    st.write(
                                        registro["nome_veterinario"]
                                        or "Não informado"
                                    )

                                st.write("**Tipo de consulta**")
                                st.write(
                                    registro["tipo_consulta"]
                                    or "Não informado"
                                )

                                if registro["motivo"]:
                                    st.write("**Motivo da consulta**")
                                    st.write(registro["motivo"])

                                if status == "REALIZADA":
                                    st.write("**Data de realização**")
                                    st.write(
                                        formatar_data_hora(
                                            registro["data_realizada"]
                                        )
                                    )

                                elif status == "CANCELADA":
                                    st.write("**Data do cancelamento**")
                                    st.write(
                                        formatar_data_hora(
                                            registro["data_cancelamento"]
                                        )
                                    )

                                st.divider()
                                st.write("**Diagnóstico**")
                                st.write(
                                    registro["diagnostico"]
                                    or "Não informado"
                                )

                                st.write("**Procedimentos**")
                                st.write(
                                    registro["procedimentos"]
                                    or "Não informado"
                                )

                                st.write("**Observações clínicas**")
                                st.write(
                                    registro["observacoes"]
                                    or "Não informado"
                                )

                    st.divider()

                    st.markdown(
                        "#### Cadastro e identificação"
                    )

                    tutores = carregar_tutores()

                    tutores_opcoes = {
                        tutor["id_tutor"]: tutor["nome"]
                        for tutor in tutores
                    }

                    tutor_atual = animal["id_tutor"]

                    tutor_edicao = st.selectbox(
                        "Tutor responsável *",
                        options=list(tutores_opcoes.keys()),
                        format_func=lambda valor: tutores_opcoes[valor],
                        index=(
                            list(tutores_opcoes.keys()).index(tutor_atual)
                            if tutor_atual in tutores_opcoes
                            else 0
                        ),
                        key=f"edit_tutor_{animal_id}"
                    )

                    nome_edicao = st.text_input(
                        "Nome do animal *",
                        value=animal["nome"] or "",
                        key=f"edit_nome_{animal_id}"
                    )

                    especie_atual, outra_atual = interpretar_especie(
                        animal["especie"],
                        animal["outra_especie"]
                    )

                    especie_edicao = st.selectbox(
                        "Espécie *",
                        options=ESPECIES,
                        index=ESPECIES.index(especie_atual),
                        key=f"edit_especie_{animal_id}"
                    )

                    outra_especie_edicao = ""

                    if especie_edicao == "Outro":

                        outra_especie_edicao = st.text_input(
                            "Informe a espécie *",
                            value=outra_atual,
                            key=f"edit_outra_especie_{animal_id}"
                        )

                    racas_edicao = carregar_racas(
                        especie_edicao
                    )

                    raca_atual = animal["raca"] or ""

                    if (
                        raca_atual
                        and raca_atual not in racas_edicao
                    ):
                        racas_edicao.append(raca_atual)

                    racas_edicao.append(
                        OPCAO_OUTRA_RACA
                    )

                    raca_edicao_opcao = st.selectbox(
                        "Raça",
                        options=racas_edicao,
                        index=(
                            racas_edicao.index(raca_atual)
                            if raca_atual in racas_edicao
                            else 0
                        ),
                        key=f"edit_raca_{animal_id}"
                    )

                    outra_raca_edicao = ""

                    if raca_edicao_opcao == OPCAO_OUTRA_RACA:

                        outra_raca_edicao = st.text_input(
                            "Informe a raça",
                            value=(
                                raca_atual
                                if raca_atual not in racas_edicao
                                else ""
                            ),
                            key=f"edit_outra_raca_{animal_id}"
                        )

                    raca_final_edicao = (
                        normalizar_iniciais(outra_raca_edicao)
                        if raca_edicao_opcao == OPCAO_OUTRA_RACA
                        else raca_edicao_opcao
                    )

                    sexo_atual = animal["sexo"] or ""

                    sexo_edicao = st.selectbox(
                        "Sexo",
                        options=list(SEXOS.keys()),
                        format_func=lambda valor: SEXOS[valor],
                        index=(
                            list(SEXOS.keys()).index(sexo_atual)
                            if sexo_atual in SEXOS
                            else 0
                        ),
                        key=f"edit_sexo_{animal_id}"
                    )

                    data_edicao = st.date_input(
                        "Data de nascimento",
                        value=animal["data_nascimento"],
                        format="DD/MM/YYYY",
                        key=f"edit_data_{animal_id}"
                    )

                    idade_estimada_edicao = st.checkbox(
                        "A data de nascimento é estimada?",
                        value=animal["idade_estimada"],
                        key=f"edit_idade_estimada_{animal_id}"
                    )

                    st.divider()

                    st.markdown(
                        "#### Características físicas"
                    )

                    pelagem_edicao = st.text_input(
                        "Pelagem / Cor",
                        value=animal["pelagem_cor"] or "",
                        key=f"edit_pelagem_{animal_id}"
                    )

                    porte_atual = animal["porte"] or "Não informado"

                    opcoes_porte = ["Não informado"] + PORTES

                    porte_edicao = st.selectbox(
                        "Porte",
                        options=opcoes_porte,
                        index=(
                            opcoes_porte.index(porte_atual)
                            if porte_atual in opcoes_porte
                            else 0
                        ),
                        key=f"edit_porte_{animal_id}"
                    )

                    st.divider()

                    st.markdown(
                        "#### Reprodução e identificação"
                    )

                    castrado_atual = (
                        animal["castrado"] or "Não informado"
                    )

                    castrado_edicao = st.selectbox(
                        "Castrado?",
                        options=STATUS_REPRODUTIVOS,
                        index=STATUS_REPRODUTIVOS.index(castrado_atual),
                        key=f"edit_castrado_{animal_id}"
                    )

                    data_castracao_edicao = st.date_input(
                        "Data da castração",
                        value=(
                            animal["data_castracao"]
                            if castrado_edicao == "Sim"
                            else None
                        ),
                        format="DD/MM/YYYY",
                        disabled=castrado_edicao != "Sim",
                        key=f"edit_data_castracao_{animal_id}"
                    )

                    microchip_edicao = st.text_input(
                        "Microchip",
                        value=animal["microchip"] or "",
                        key=f"edit_microchip_{animal_id}"
                    )

                    rga_edicao = st.text_input(
                        "RGA / Pedigree",
                        value=animal["rga_pedigree"] or "",
                        key=f"edit_rga_{animal_id}"
                    )

                    st.divider()

                    st.markdown(
                        "#### Saúde e manejo"
                    )

                    alergias_edicao = st.text_area(
                        "Alergias e restrições",
                        value=animal["alergias_restricoes"] or "",
                        key=f"edit_alergias_{animal_id}"
                    )

                    alertas_edicao = st.multiselect(
                        "Temperamento / Alertas de manejo",
                        options=ALERTAS_MANEJO,
                        default=alertas_atuais,
                        key=f"edit_alertas_{animal_id}"
                    )

                    status_atual = (
                        animal["status_paciente"] or "Ativo"
                    )

                    status_edicao = st.selectbox(
                        "Situação do paciente",
                        options=STATUS_PACIENTE,
                        index=STATUS_PACIENTE.index(status_atual),
                        key=f"edit_status_{animal_id}"
                    )

                    st.divider()

                    st.markdown(
                        "#### Histórico de peso"
                    )

                    if ultimo_peso:

                        st.info(
                            f"Última medição: {ultimo_peso['peso']} "
                            f"{ultimo_peso['unidade']} — "
                            f"{ultimo_peso['data_registro'].strftime('%d/%m/%Y %H:%M')}"
                        )

                    else:

                        st.info(
                            "Este animal ainda não possui histórico de peso."
                        )

                    coluna_peso, coluna_unidade = st.columns([2, 1])

                    with coluna_peso:

                        novo_peso = st.text_input(
                            "Nova medição de peso",
                            placeholder="Deixe em branco se não deseja registrar",
                            key=f"edit_novo_peso_{animal_id}"
                        )

                    with coluna_unidade:

                        nova_unidade = st.selectbox(
                            "Unidade",
                            options=["kg", "g"],
                            key=f"edit_unidade_peso_{animal_id}"
                        )

                    st.divider()

                    st.markdown(
                        "#### Foto do animal"
                    )

                    if animal["foto_caminho"]:

                        caminho_atual = (
                            Path(__file__).resolve().parent.parent
                            / animal["foto_caminho"]
                        )

                        if caminho_atual.exists():

                            st.image(
                                str(caminho_atual),
                                width=180
                            )

                    nova_foto = st.file_uploader(
                        "Adicionar ou substituir foto",
                        type=["jpg", "jpeg", "png", "webp"],
                        key=f"edit_foto_{animal_id}"
                    )

                    salvar_edicao = st.button(
                        "Salvar alterações",
                        type="primary",
                        use_container_width=True,
                        key=f"salvar_edit_{animal_id}"
                    )

                    if salvar_edicao:

                        nome_final = normalizar_iniciais(
                            nome_edicao
                        )

                        especie_final_edicao = (
                            "Outro"
                            if especie_edicao == "Outro"
                            else especie_edicao
                        )

                        outra_especie_final_edicao = (
                            normalizar_iniciais(
                                outra_especie_edicao
                            )
                            if especie_edicao == "Outro"
                            else None
                        )

                        if not validar_nome_animal(nome_final):

                            st.error(
                                "Informe um nome válido."
                            )

                        elif (
                            especie_edicao == "Outro"
                            and not validar_especie_personalizada(
                                outra_especie_edicao
                            )
                        ):

                            st.error(
                                "Informe uma espécie válida."
                            )

                        elif not validar_microchip(microchip_edicao):

                            st.error(
                                "O microchip deve conter somente números."
                            )

                        elif (
                            castrado_edicao != "Sim"
                            and data_castracao_edicao is not None
                        ):

                            st.error(
                                "A data de castração só pode ser informada "
                                "quando o animal está castrado."
                            )

                        elif (
                            novo_peso.strip()
                            and converter_peso(novo_peso) is None
                        ):

                            st.error(
                                "Informe um peso válido maior que zero."
                            )

                        elif (
                            raca_edicao_opcao == OPCAO_OUTRA_RACA
                            and not raca_final_edicao
                        ):

                            st.error(
                                "Informe a raça."
                            )

                        else:

                            try:

                                with get_engine().begin() as connection:

                                    # Verifica se a alteração criaria
                                    # um cadastro duplicado.
                                    if verificar_animal_duplicado(
                                        connection,
                                        tutor_edicao,
                                        nome_final,
                                        especie_final_edicao,
                                        outra_especie_final_edicao,
                                        animal_id
                                    ):

                                        raise ValueError(
                                            "Já existe outro animal com "
                                            "esse nome e espécie para "
                                            "o tutor selecionado."
                                        )

                                    connection.execute(
                                        text("""
                                            UPDATE animais
                                            SET
                                                id_tutor = :tutor,
                                                nome = :nome,
                                                especie = :especie,
                                                outra_especie = :outra_especie,
                                                raca = :raca,
                                                sexo = :sexo,
                                                data_nascimento = :data,
                                                pelagem_cor = :pelagem,
                                                idade_estimada = :idade_estimada,
                                                castrado = :castrado,
                                                data_castracao = :data_castracao,
                                                microchip = :microchip,
                                                rga_pedigree = :rga,
                                                porte = :porte,
                                                alergias_restricoes = :alergias,
                                                status_paciente = :status
                                            WHERE id_animal = :id
                                        """),
                                        {
                                            "tutor": tutor_edicao,
                                            "nome": nome_final,
                                            "especie": especie_final_edicao,
                                            "outra_especie": outra_especie_final_edicao,
                                            "raca": raca_final_edicao or None,
                                            "sexo": sexo_edicao or None,
                                            "data": data_edicao,
                                            "pelagem": pelagem_edicao.strip() or None,
                                            "idade_estimada": idade_estimada_edicao,
                                            "castrado": castrado_edicao,
                                            "data_castracao": (
                                                data_castracao_edicao
                                                if castrado_edicao == "Sim"
                                                else None
                                            ),
                                            "microchip": microchip_edicao.strip() or None,
                                            "rga": rga_edicao.strip() or None,
                                            "porte": (
                                                porte_edicao
                                                if porte_edicao != "Não informado"
                                                else None
                                            ),
                                            "alergias": alergias_edicao.strip() or None,
                                            "status": status_edicao,
                                            "id": animal_id
                                        }
                                    )

                                    salvar_alertas(
                                        connection,
                                        animal_id,
                                        alertas_edicao
                                    )

                                    if novo_peso.strip():

                                        peso_novo_kg = converter_para_kg(
                                            novo_peso,
                                            nova_unidade
                                        )

                                        peso_atual_kg = None

                                        if ultimo_peso:

                                            peso_atual_kg = converter_para_kg(
                                                ultimo_peso["peso"],
                                                ultimo_peso["unidade"]
                                            )

                                        if peso_novo_kg != peso_atual_kg:

                                            registrar_peso(
                                                connection,
                                                animal_id,
                                                novo_peso,
                                                nova_unidade,
                                                "Nova medição registrada na edição da ficha",
                                                "Manual"
                                            )

                                    if nova_foto is not None:

                                        caminho_foto = salvar_foto(
                                            nova_foto,
                                            animal_id
                                        )

                                        connection.execute(
                                            text("""
                                                UPDATE animais
                                                SET foto_caminho = :caminho
                                                WHERE id_animal = :id
                                            """),
                                            {
                                                "caminho": caminho_foto,
                                                "id": animal_id
                                            }
                                        )

                                st.session_state[
                                    "mensagem_animal_editado"
                                ] = "Ficha do animal atualizada com sucesso!"

                                st.rerun()

                            except ValueError as erro:

                                st.error(str(erro))

                            except IntegrityError as erro:

                                st.error(tratar_erro_integridade(erro))

                            except Exception as erro:

                                st.error(
                                    f"Não foi possível atualizar a ficha: {erro}"
                                )

        except Exception as erro:

            st.error(
                f"Não foi possível carregar os animais: {erro}"
            )

        # ======================================
        # CONFIRMAÇÃO DA EDIÇÃO
        # ======================================

        if st.session_state.get("mensagem_animal_editado"):

            st.success(
                st.session_state["mensagem_animal_editado"]
            )

            st.session_state.pop(
                "mensagem_animal_editado",
                None
            )

