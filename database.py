import sqlite3
import hashlib
import random
from datetime import datetime
from imc import calcular_imc


class BancoIMC:
    def __init__(self, nome_banco: str = "imc_acompanhamento.db"):
        self.nome_banco = nome_banco
        self.criar_tabelas()

    def _conectar(self):
        conn = sqlite3.connect(self.nome_banco)
        conn.row_factory = sqlite3.Row  # Permite acessar colunas pelo nome (como dicionário)
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def criar_tabelas(self):
        with self._conectar() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS usuarios (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nome TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    senha_hash TEXT NOT NULL,
                    codigo_cliente TEXT NOT NULL UNIQUE
                );
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS acompanhamentos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    usuario_id INTEGER NOT NULL,
                    semana TEXT NOT NULL,
                    peso_kg REAL NOT NULL,
                    altura_m REAL NOT NULL,
                    imc REAL NOT NULL,
                    classificacao TEXT NOT NULL,
                    observacao TEXT,
                    data_registro TEXT NOT NULL,
                    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
                );
            """)

    @staticmethod
    def _gerar_hash(senha: str) -> str:
        return hashlib.sha256(senha.encode("utf-8")).hexdigest()

    # --- CRUD USUÁRIOS ---
    def cadastrar_usuario(self, nome: str, email: str, senha: str) -> dict:
        codigo = f"CLI-{random.randint(1000, 9999)}"
        senha_hash = self._gerar_hash(senha)
        try:
            with self._conectar() as conn:
                cursor = conn.execute(
                    "INSERT INTO usuarios (nome, email, senha_hash, codigo_cliente) VALUES (?, ?, ?, ?)",
                    (nome.strip(), email.strip().lower(), senha_hash, codigo),
                )
                return {
                    "id": cursor.lastrowid,
                    "nome": nome.strip(),
                    "email": email.strip().lower(),
                    "codigo_cliente": codigo,
                }
        except sqlite3.IntegrityError:
            raise ValueError("Este e-mail já está cadastrado.")

    def autenticar_usuario(self, email: str, senha: str) -> dict | None:
        senha_hash = self._gerar_hash(senha)
        with self._conectar() as conn:
            row = conn.execute(
                "SELECT id, nome, email, codigo_cliente FROM usuarios WHERE email = ? AND senha_hash = ?",
                (email.strip().lower(), senha_hash),
            ).fetchone()
            return dict(row) if row else None

    def buscar_por_codigo_ou_email(self, identificador: str) -> dict | None:
        termo = identificador.strip()
        with self._conectar() as conn:
            row = conn.execute(
                "SELECT id, nome, email, codigo_cliente FROM usuarios WHERE UPPER(codigo_cliente) = UPPER(?) OR LOWER(email) = LOWER(?)",
                (termo, termo),
            ).fetchone()
            return dict(row) if row else None

    # --- CRUD ACOMPANHAMENTOS SEMANAIS ---
    def criar_acompanhamento(
        self, usuario_id: int, semana: str, peso_kg: float, altura_m: float, observacao: str = ""
    ) -> dict:
        dados_imc = calcular_imc(peso_kg, altura_m)
        with self._conectar() as conn:
            cursor = conn.execute(
                """
                INSERT INTO acompanhamentos
                (usuario_id, semana, peso_kg, altura_m, imc, classificacao, observacao, data_registro)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    usuario_id,
                    semana.strip(),
                    dados_imc["peso_kg"],
                    dados_imc["altura_m"],
                    dados_imc["imc"],
                    dados_imc["classificacao"],
                    observacao.strip(),
                    dados_imc["data_registro"],
                ),
            )
            return self.buscar_acompanhamento_por_id(cursor.lastrowid)

    def listar_acompanhamentos(self, usuario_id: int) -> list[dict]:
        with self._conectar() as conn:
            rows = conn.execute(
                "SELECT * FROM acompanhamentos WHERE usuario_id = ? ORDER BY id ASC",
                (usuario_id,),
            ).fetchall()

            lista = []
            peso_anterior = None
            for r in rows:
                item = dict(r)
                if peso_anterior is None:
                    item["diferenca_peso"] = 0.0
                else:
                    item["diferenca_peso"] = round(item["peso_kg"] - peso_anterior, 2)
                peso_anterior = item["peso_kg"]
                lista.append(item)
            return lista

    def buscar_acompanhamento_por_id(self, acompanhamento_id: int) -> dict | None:
        with self._conectar() as conn:
            row = conn.execute(
                "SELECT * FROM acompanhamentos WHERE id = ?", (acompanhamento_id,)
            ).fetchone()
            return dict(row) if row else None

    def atualizar_acompanhamento(
        self, acompanhamento_id: int, usuario_id: int, semana: str, peso_kg: float, altura_m: float, observacao: str = ""
    ) -> dict | None:
        dados_imc = calcular_imc(peso_kg, altura_m)
        with self._conectar() as conn:
            cursor = conn.execute(
                """
                UPDATE acompanhamentos
                SET semana = ?, peso_kg = ?, altura_m = ?, imc = ?, classificacao = ?, observacao = ?
                WHERE id = ? AND usuario_id = ?
                """,
                (
                    semana.strip(),
                    dados_imc["peso_kg"],
                    dados_imc["altura_m"],
                    dados_imc["imc"],
                    dados_imc["classificacao"],
                    observacao.strip(),
                    acompanhamento_id,
                    usuario_id,
                ),
            )
            if cursor.rowcount == 0:
                return None
            return self.buscar_acompanhamento_por_id(acompanhamento_id)

    def excluir_acompanhamento(self, acompanhamento_id: int, usuario_id: int) -> bool:
        with self._conectar() as conn:
            cursor = conn.execute(
                "DELETE FROM acompanhamentos WHERE id = ? AND usuario_id = ?",
                (acompanhamento_id, usuario_id),
            )
            return cursor.rowcount > 0


# Teste rápido da Etapa 2 no terminal
if __name__ == "__main__":
    print("=== Testando Orientação a Objetos + SQLite (Etapa 2) ===")
    db = BancoIMC()

    # Cria ou autentica cliente de teste
    cliente = db.buscar_por_codigo_ou_email("cliente@teste.com")
    if not cliente:
        cliente = db.cadastrar_usuario("Ana Clara", "cliente@teste.com", "123456")
        print("Cliente criada:", cliente)
    else:
        print("Cliente já existente:", cliente)

    # Registra 2 semanas para testar a diferença automática de peso!
    s1 = db.criar_acompanhamento(cliente["id"], "Semana 1", 72.0, 1.65, "Início do acompanhamento")
    s2 = db.criar_acompanhamento(cliente["id"], "Semana 2", 70.8, 1.65, "Caminhada 3x na semana")

    print("\nHistórico semanal salvo no SQLite:")
    for item in db.listar_acompanhamentos(cliente["id"]):
        print(
            f"ID {item['id']} | {item['semana']} | Peso: {item['peso_kg']}kg "
            f"(Dif: {item['diferenca_peso']:+}kg) | IMC: {item['imc']} ({item['classificacao']})"
        )