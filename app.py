import secrets
from functools import wraps
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from database import BancoIMC
from imc import calcular_imc

app = Flask(__name__, static_folder="public")
CORS(app)

db = BancoIMC()

# Armazena tokens ativos em memória: { "token_gerado": usuario_dict }
tokens_ativos: dict[str, dict] = {}


# --- SEED INICIAL AUTOMÁTICO (para facilitar testes) ---
def inicializar_seed():
    cliente = db.buscar_por_codigo_ou_email("ana@cliente.com")
    if not cliente:
        cliente = db.cadastrar_usuario("Ana Clara", "ana@cliente.com", "123456")
        db.criar_acompanhamento(cliente["id"], "Semana 1", 72.0, 1.65, "Início do acompanhamento")
        db.criar_acompanhamento(cliente["id"], "Semana 2", 70.8, 1.65, "Caminhada 3x na semana")
        db.criar_acompanhamento(cliente["id"], "Semana 3", 69.9, 1.65, "Alimentação equilibrada")
    print(f"Seed pronto! Login: ana@cliente.com | Senha: 123456 | Código Consulta: {cliente['codigo_cliente']}")


inicializar_seed()


# --- DECORADOR DE AUTENTICAÇÃO (TOKEN) ---
def login_obrigatorio(funcao):
    @wraps(funcao)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"erro": "Token não informado. Faça login primeiro."}), 401
        token = auth_header.replace("Bearer ", "").strip()
        usuario = tokens_ativos.get(token)
        if not usuario:
            return jsonify({"erro": "Token inválido ou expirado."}), 401
        return funcao(usuario, *args, **kwargs)

    return wrapper


# --- ROTA DO FRONT-END (TELA ÚNICA COM DUAS VISÕES NA ETAPA 4) ---
@app.route("/")
def pagina_inicial():
    return send_from_directory("public", "index.html")


# --- ROTAS PÚBLICAS (TELA 1 — CLIENTE CALCULAR E VER RESULTADOS) ---
@app.route("/api/calcular-rapido", methods=["POST"])
def rota_calcular_rapido():
    dados = request.get_json() or {}
    try:
        peso = float(dados.get("peso_kg", 0))
        altura = float(dados.get("altura_m", 0))
        resultado = calcular_imc(peso, altura)
        return jsonify(resultado), 200
    except (ValueError, TypeError) as e:
        return jsonify({"erro": str(e)}), 400


@app.route("/api/resultados/<identificador>", methods=["GET"])
def rota_consultar_resultados_cliente(identificador: str):
    """Permite que a cliente consulte seu histórico usando o código (ex: CLI-1234) ou e-mail."""
    usuario = db.buscar_por_codigo_ou_email(identificador)
    if not usuario:
        return jsonify({"erro": "Cliente não encontrada com este código ou e-mail."}), 404
    historico = db.listar_acompanhamentos(usuario["id"])
    return jsonify({
        "cliente": {
            "nome": usuario["nome"],
            "codigo_cliente": usuario["codigo_cliente"],
        },
        "total_semanas": len(historico),
        "historico": historico,
    }), 200


# --- ROTAS DE AUTENTICAÇÃO ---
@app.route("/api/auth/register", methods=["POST"])
def rota_cadastrar():
    dados = request.get_json() or {}
    nome = dados.get("nome", "").strip()
    email = dados.get("email", "").strip()
    senha = dados.get("senha", "").strip()

    if not nome or not email or not senha:
        return jsonify({"erro": "Preencha nome, e-mail e senha."}), 400

    try:
        novo = db.cadastrar_usuario(nome, email, senha)
        return jsonify({"mensagem": "Conta criada com sucesso!", "usuario": novo}), 201
    except ValueError as e:
        return jsonify({"erro": str(e)}), 400


@app.route("/api/auth/login", methods=["POST"])
def rota_login():
    dados = request.get_json() or {}
    email = dados.get("email", "").strip()
    senha = dados.get("senha", "").strip()

    usuario = db.autenticar_usuario(email, senha)
    if not usuario:
        return jsonify({"erro": "E-mail ou senha incorretos."}), 401

    token = secrets.token_hex(24)
    tokens_ativos[token] = usuario
    return jsonify({"token": token, "usuario": usuario}), 200


# --- CRUD ACOMPANHAMENTOS SEMANAIS (TELA 2 — ÁREA LOGADA) ---
@app.route("/api/acompanhamentos", methods=["GET"])
@login_obrigatorio
def rota_listar_meus_acompanhamentos(usuario: dict):
    return jsonify({
        "usuario": usuario,
        "historico": db.listar_acompanhamentos(usuario["id"]),
    }), 200


@app.route("/api/acompanhamentos", methods=["POST"])
@login_obrigatorio
def rota_criar_acompanhamento(usuario: dict):
    dados = request.get_json() or {}
    try:
        semana = dados.get("semana", "").strip()
        if not semana:
            return jsonify({"erro": "Informe o nome/número da semana (ex: Semana 4)."}), 400

        peso = float(dados.get("peso_kg", 0))
        altura = float(dados.get("altura_m", 0))
        observacao = dados.get("observacao", "")

        registro = db.criar_acompanhamento(usuario["id"], semana, peso, altura, observacao)
        return jsonify({"mensagem": "Acompanhamento registrado!", "registro": registro}), 201
    except (ValueError, TypeError) as e:
        return jsonify({"erro": str(e)}), 400


@app.route("/api/acompanhamentos/<int:registro_id>", methods=["PUT"])
@login_obrigatorio
def rota_atualizar_acompanhamento(usuario: dict, registro_id: int):
    dados = request.get_json() or {}
    try:
        semana = dados.get("semana", "").strip()
        if not semana:
            return jsonify({"erro": "Informe o nome/número da semana."}), 400

        peso = float(dados.get("peso_kg", 0))
        altura = float(dados.get("altura_m", 0))
        observacao = dados.get("observacao", "")

        atualizado = db.atualizar_acompanhamento(
            registro_id, usuario["id"], semana, peso, altura, observacao
        )
        if not atualizado:
            return jsonify({"erro": "Registro não encontrado."}), 404
        return jsonify({"mensagem": "Acompanhamento atualizado!", "registro": atualizado}), 200
    except (ValueError, TypeError) as e:
        return jsonify({"erro": str(e)}), 400


@app.route("/api/acompanhamentos/<int:registro_id>", methods=["DELETE"])
@login_obrigatorio
def rota_excluir_acompanhamento(usuario: dict, registro_id: int):
    sucesso = db.excluir_acompanhamento(registro_id, usuario["id"])
    if not sucesso:
        return jsonify({"erro": "Registro não encontrado."}), 404
    return jsonify({"mensagem": "Acompanhamento excluído com sucesso!"}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)