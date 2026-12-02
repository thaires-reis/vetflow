
import hashlib
import hmac

from sqlalchemy import text

from database import get_engine


def verificar_senha(senha, senha_hash):
    try:
        algoritmo, iteracoes, salt, hash_original = senha_hash.split("$")

        if algoritmo != "pbkdf2_sha256":
            return False

        hash_calculado = hashlib.pbkdf2_hmac(
            "sha256",
            senha.encode("utf-8"),
            salt.encode("utf-8"),
            int(iteracoes)
        ).hex()

        return hmac.compare_digest(
            hash_calculado,
            hash_original
        )

    except (ValueError, TypeError, AttributeError):
        return False


def autenticar_usuario(email, senha):
    engine = get_engine()

    with engine.connect() as conexao:
        usuario = conexao.execute(
            text("""
                SELECT
                    id_usuario,
                    nome,
                    email,
                    senha_hash,
                    perfil,
                    ativo
                FROM usuarios
                WHERE LOWER(email) = LOWER(:email)
                LIMIT 1
            """),
            {"email": email.strip()}
        ).mappings().first()

    if not usuario:
        return None

    if not usuario["ativo"]:
        return None

    if usuario["perfil"] not in ("ADMIN", "FUNCIONARIO"):
        return None

    if not verificar_senha(senha, usuario["senha_hash"]):
        return None

    return {
        "id_usuario": usuario["id_usuario"],
        "nome": usuario["nome"],
        "email": usuario["email"],
        "perfil": usuario["perfil"]
    }
