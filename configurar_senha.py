
import hashlib
import secrets
from getpass import getpass

from sqlalchemy import text
from database import get_engine


USUARIOS = [
    {
        "id": 1,
        "nome": "Administrador",
        "email": "adm@vetflow.com",
        "perfil": "ADMIN"
    },
    {
        "id": 11,
        "nome": "Thaires",
        "email": "thaires@vetflow.com",
        "perfil": "FUNCIONARIO"
    },
    {
        "id": 12,
        "nome": "Eduardo",
        "email": "eduardo@vetflow.com",
        "perfil": "FUNCIONARIO"
    }
]


def gerar_hash(senha):
    salt = secrets.token_hex(16)

    resultado = hashlib.pbkdf2_hmac(
        "sha256",
        senha.encode("utf-8"),
        salt.encode("utf-8"),
        600000
    ).hex()

    return f"pbkdf2_sha256$600000${salt}${resultado}"


def configurar_usuarios():
    print("\n=== VETFLOW | CONFIGURAÇÃO DE USUÁRIOS ===")

    senhas = []

    for usuario in USUARIOS:
        print(f"\nConta: {usuario['email']}")

        senha = getpass("Digite a senha: ")
        confirmacao = getpass("Confirme a senha: ")

        if senha != confirmacao:
            print("As senhas não coincidem. Operação cancelada.")
            return

        if len(senha) < 8:
            print("A senha deve ter pelo menos 8 caracteres.")
            return

        senhas.append(gerar_hash(senha))

    engine = get_engine()

    with engine.begin() as conexao:

        # Verifica se os três usuários existem
        for usuario in USUARIOS:
            existe = conexao.execute(
                text("""
                    SELECT id_usuario
                    FROM usuarios
                    WHERE id_usuario = :id
                """),
                {"id": usuario["id"]}
            ).first()

            if not existe:
                raise ValueError(
                    f"Usuário de ID {usuario['id']} não encontrado."
                )

        # Verifica se os e-mails já pertencem a outras contas
        for usuario in USUARIOS:
            conflito = conexao.execute(
                text("""
                    SELECT id_usuario
                    FROM usuarios
                    WHERE email = :email
                      AND id_usuario <> :id
                """),
                {
                    "email": usuario["email"],
                    "id": usuario["id"]
                }
            ).first()

            if conflito:
                raise ValueError(
                    f"O e-mail {usuario['email']} já está cadastrado."
                )

        # Desativa as outras nove contas
        conexao.execute(
            text("""
                UPDATE usuarios
                SET ativo = FALSE
                WHERE id_usuario NOT IN (1, 11, 12)
            """)
        )

        # Configura as três contas escolhidas
        for indice, usuario in enumerate(USUARIOS):
            conexao.execute(
                text("""
                    UPDATE usuarios
                    SET nome = :nome,
                        email = :email,
                        perfil = :perfil,
                        senha_hash = :senha_hash,
                        ativo = TRUE
                    WHERE id_usuario = :id
                """),
                {
                    "nome": usuario["nome"],
                    "email": usuario["email"],
                    "perfil": usuario["perfil"],
                    "senha_hash": senhas[indice],
                    "id": usuario["id"]
                }
            )

    print("\nConfiguração concluída com sucesso!")
    print("Três contas ativas configuradas.")
    print("As demais contas foram desativadas.")


if __name__ == "__main__":
    configurar_usuarios()
