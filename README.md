# 🐾 VetFlow

**Sistema de gestão para clínicas veterinárias**

Projeto Integrador da disciplina de Laboratório de Banco de Dados — FATEC Americana.

## Sobre o projeto

O VetFlow é uma aplicação desenvolvida para auxiliar na gestão de clínicas veterinárias, centralizando informações sobre tutores, animais, veterinários, consultas e atendimentos.

O sistema busca facilitar o gerenciamento dos cadastros, o agendamento de consultas e o acompanhamento do histórico clínico dos animais, utilizando um banco de dados relacional integrado à aplicação.

## Problema e solução

Clínicas veterinárias precisam organizar informações de tutores, pacientes, profissionais, agendamentos e atendimentos.

Quando esses dados não estão centralizados, podem ocorrer dificuldades na localização de informações, no acompanhamento do histórico clínico e na organização da agenda.

O VetFlow propõe uma solução integrada para organizar essas informações, facilitar consultas aos registros e oferecer maior controle sobre os dados da clínica.

## Funcionalidades implementadas

- Cadastro, consulta, edição e pesquisa de tutores.
- Cadastro, consulta, edição e pesquisa de animais.
- Associação entre animais e seus respectivos tutores.
- Cadastro e gerenciamento de veterinários e especialidades.
- Agendamento e gerenciamento de consultas.
- Controle de status das consultas: agendada, realizada e cancelada.
- Registro de atendimentos clínicos.
- Consulta ao histórico clínico dos animais.
- Registro e acompanhamento do histórico de peso dos animais.
- Gerenciamento de alertas de manejo dos pacientes.
- Pesquisa e filtros para facilitar a localização de registros.
- Autenticação de usuários.
- Controle de acesso às funcionalidades do sistema.

## Tecnologias utilizadas

- **Python:** linguagem de programação utilizada no desenvolvimento.
- **Streamlit:** criação da interface web da aplicação.
- **PostgreSQL:** sistema gerenciador de banco de dados relacional.
- **SQLAlchemy:** integração entre a aplicação Python e o banco de dados.
- **Pandas:** manipulação e apresentação de dados.
- **Git e GitHub:** controle de versão e armazenamento do código-fonte.

## Modelagem do banco de dados

O banco de dados do VetFlow utiliza **11 tabelas relacionadas**, organizadas para armazenar e gerenciar as informações da clínica veterinária.

| Tabela | Finalidade |
|---|---|
| `usuarios` | Armazenar os usuários e seus dados de acesso. |
| `tutores` | Armazenar os dados dos responsáveis pelos animais. |
| `animais` | Registrar os pacientes da clínica e suas informações cadastrais. |
| `racas` | Armazenar as raças dos animais, associadas às espécies. |
| `veterinarios` | Armazenar os dados dos profissionais veterinários. |
| `especialidades` | Registrar as especialidades veterinárias. |
| `veterinario_especialidades` | Relacionar veterinários às suas especialidades. |
| `consultas` | Gerenciar os agendamentos, retornos e status das consultas. |
| `atendimentos` | Registrar as informações clínicas dos atendimentos realizados. |
| `historico_peso` | Armazenar os registros de peso dos animais ao longo do tempo. |
| `animal_alertas_manejo` | Registrar alertas e cuidados específicos relacionados ao manejo dos animais. |

A estrutura contempla relacionamentos, chaves primárias, chaves estrangeiras, restrições de integridade e índices para garantir a consistência e a organização dos dados.

Os scripts SQL estão disponíveis na pasta `database`:

- `schema.sql`: estrutura do banco de dados.
- `seed.sql`: dados fictícios para testes.
- `queries.sql`: consultas SQL utilizadas no projeto.

## Segurança e autenticação

O sistema possui autenticação de usuários por e-mail e senha, com verificação de senha armazenada em formato hash.

O acesso às funcionalidades internas é permitido somente após a autenticação. O sistema também diferencia os perfis de administrador e funcionário.

## Estrutura do projeto

```text
vetflow/
│
├── app.py
├── auth.py
├── configurar_senha.py
├── database.py
├── requirements.txt
├── README.md
│
├── database/
│   ├── schema.sql
│   ├── seed.sql
│   └── queries.sql
│
├── pages/
│   ├── tutores.py
│   ├── animais.py
│   ├── veterinarios.py
│   ├── consultas.py
│   └── atendimentos.py
│
└── .streamlit/
    └── secrets.toml
```

Arquivos de configuração com credenciais e imagens cadastradas são mantidos localmente e não devem ser enviados ao repositório público.

## Como executar o projeto

### Pré-requisitos

- Python instalado.
- PostgreSQL instalado e configurado.
- Banco de dados `vetflow` criado.
- Arquivos de configuração preenchidos localmente.

### Configuração

1. Clone o repositório:

```bash
git clone https://github.com/thaires-reis/vetflow.git
```

2. Acesse a pasta do projeto:

```bash
cd vetflow
```

3. Crie e ative um ambiente virtual:

```bash
python -m venv .venv
```

No Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

4. Instale as dependências:

```bash
pip install -r requirements.txt
```

5. Configure a conexão com o PostgreSQL no arquivo `.streamlit/secrets.toml`, utilizando a estrutura:

```toml
[database]
username = "SEU_USUARIO"
password = "SUA_SENHA"
host = "localhost"
port = 5432
database = "vetflow"
```

6. Para uma instalação nova, crie as tabelas utilizando `database/schema.sql` e insira os dados fictícios utilizando `database/seed.sql`.

7. Configure as senhas das contas iniciais executando:

```bash
python configurar_senha.py
```

O script solicitará as senhas durante a execução.

8. Inicie a aplicação:

```bash
streamlit run app.py
```

A aplicação será disponibilizada no navegador.

**Observação:** o arquivo `schema.sql` é destinado à criação da estrutura em um banco novo. Não execute esse script novamente sobre um banco VetFlow já existente e populado.

## Contexto acadêmico

Projeto desenvolvido individualmente como parte da disciplina de Laboratório de Banco de Dados da FATEC Americana.

O desenvolvimento contempla modelagem de banco de dados, criação de tabelas e relacionamentos, manipulação e consulta de dados, implementação de mecanismos de segurança e integração de uma aplicação funcional com banco de dados relacional.

## Autoria

**Thaíres Nayara dos Reis Silva**

FATEC Americana