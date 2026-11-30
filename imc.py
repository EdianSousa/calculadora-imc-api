from datetime import datetime


def calcular_imc(peso: float, altura: float) -> dict:
    """Calcula o IMC, classifica segundo a OMS e retorna um dicionário estruturado."""
    if peso <= 0 or altura <= 0:
        raise ValueError("Peso e altura devem ser maiores que zero.")

    imc = round(peso / (altura ** 2), 2)

    if imc < 18.5:
        classificacao = "Abaixo do peso"
    elif imc < 25.0:
        classificacao = "Peso normal"
    elif imc < 30.0:
        classificacao = "Sobrepeso"
    elif imc < 35.0:
        classificacao = "Obesidade Grau I"
    elif imc < 40.0:
        classificacao = "Obesidade Grau II"
    else:
        classificacao = "Obesidade Grau III"

    return {
        "peso_kg": round(peso, 2),
        "altura_m": round(altura, 2),
        "imc": imc,
        "classificacao": classificacao,
        "data_registro": datetime.now().strftime("%d/%m/%Y %H:%M"),
    }


if __name__ == "__main__":
    print("=== Calculadora IMC — Teste da Etapa 1 ===")
    try:
        peso_digitado = float(input("Digite seu peso (kg, ex: 68.5): ").replace(",", "."))
        altura_digitada = float(input("Digite sua altura (m, ex: 1.65): ").replace(",", "."))

        resultado = calcular_imc(peso_digitado, altura_digitada)
        print("\nResultado calculado:")
        for chave, valor in resultado.items():
            print(f" - {chave}: {valor}")

    except ValueError as erro:
        print(f"\nErro nos dados informados: {erro}")