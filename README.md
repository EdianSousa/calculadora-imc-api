# ⚖️ IMC Bem-Estar — Calculadora de IMC e Acompanhamento Semanal

Aplicação Full-Stack desenvolvida em **Python (Flask)**, **SQLite** e **HTML/CSS/JavaScript** puro para cálculo de Índice de Massa Corporal (IMC) e acompanhamento semanal de evolução corporal.

## ✨ Funcionalidades

- **Calculadora Rápida de IMC:** Cálculo instantâneo com classificação segundo os padrões da OMS.
- **Consulta Pública por Código ou E-mail:** Clientes acompanham sua evolução semanal (cards de resumo, variação de peso e histórico completo) usando seu código único (ex.: `CLI-2679`) ou e-mail.
- **Autenticação de Usuários:** Cadastro com geração automática de código único de cliente, hash de senha (`SHA-256`) e login com token Bearer.
- **CRUD Completo de Acompanhamento Semanal:** Criação, listagem, edição e exclusão de registros semanais com cálculo automático de IMC e diferença de peso em relação à semana anterior.

## 🛠️ Tecnologias Utilizadas

- **Back-end:** Python 3, Flask, Flask-CORS
- **Banco de Dados:** SQLite3 (camada de acesso orientada a objetos)
- **Front-end:** HTML5, CSS3, JavaScript (Fetch API)

## 📂 Estrutura do Projeto

```text
├── imc.py              # Lógica pura e regras de negócio do cálculo de IMC
├── database.py         # Classe BancoIMC (POO) para persistência em SQLite
├── app.py              # API REST em Flask, autenticação e seed inicial
├── requirements.txt    # Dependências Python do projeto
├── public/
│   └── index.html      # Interface responsiva (Vitrine da Cliente + Painel CRUD)
└── .gitignore          # Exclusão de arquivos temporários e banco local