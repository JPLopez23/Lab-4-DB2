import os
import json

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MONGO_DIR = os.path.join(BASE_DIR, 'data', 'mongodb')


def load_and_verify_costos_turisticos():
    """Verificar y mostrar estructura de los datos de costos turísticos."""
    print("\nColección: costos_turisticos")
    print("-" * 40)

    files = [
        'costos_turisticos_africa.json',
        'costos_turisticos_america.json',
        'costos_turisticos_asia.json',
        'costos_turisticos_europa.json',
    ]

    total = 0
    all_docs = []

    for filename in files:
        filepath = os.path.join(MONGO_DIR, filename)
        with open(filepath, 'r', encoding='utf-8') as f:
            docs = json.load(f)

        # Limpieza: verificar estructura y campos requeridos
        valid = 0
        for doc in docs:
            if not doc.get('país'):
                print(f"  [WARN] Documento sin campo 'país' en {filename}")
                continue
            costos = doc.get('costos_diarios_estimados_en_dólares', {})
            if not costos:
                print(f"  [WARN] {doc.get('país')}: Sin datos de costos")
                continue
            valid += 1
            all_docs.append(doc)

        total += valid
        print(f"  {filename}: {valid}/{len(docs)} documentos válidos")

    print(f"\n  Total costos turísticos: {total} documentos")
    print(f"  Estructura: continente, región, país, capital, población,")
    print(f"              costos_diarios_estimados_en_dólares (hospedaje, comida, transporte, entretenimiento)")
    print(f"              Cada costo tiene: precio_bajo_usd, precio_promedio_usd, precio_alto_usd")

    return all_docs


def load_and_verify_big_mac():
    """Verificar y mostrar estructura del índice Big Mac."""
    print("\nColección: big_mac_index")
    print("-" * 40)

    filepath = os.path.join(MONGO_DIR, 'paises_mundo_big_mac.json')
    with open(filepath, 'r', encoding='utf-8') as f:
        docs = json.load(f)

    # Limpieza
    valid = 0
    invalid_prices = 0
    for doc in docs:
        if not doc.get('país'):
            print(f"  [WARN] Documento sin campo 'país'")
            continue
        precio = doc.get('precio_big_mac_usd')
        if precio is not None:
            try:
                float(precio)
                valid += 1
            except (ValueError, TypeError):
                invalid_prices += 1
                print(f"  [WARN] {doc['país']}: precio inválido ({precio})")
        else:
            valid += 1

    print(f"  {valid}/{len(docs)} documentos válidos")
    if invalid_prices:
        print(f"  [LIMPIEZA] {invalid_prices} precios inválidos encontrados")
    print(f"  Estructura: país, continente, precio_big_mac_usd")

    return docs


def main():
    print("=" * 60)
    print("Verificando datos NoSQL (archivos JSON - simula MongoDB)...")
    print(f"Directorio: {MONGO_DIR}")
    print("=" * 60)

    costos = load_and_verify_costos_turisticos()
    bigmac = load_and_verify_big_mac()

    print(f"\n[VERIFICACIÓN FINAL]")
    print(f"  costos_turisticos: {len(costos)} documentos")
    print(f"  big_mac_index: {len(bigmac)} documentos")
    print(f"\n[COMPLETADO] Datos NoSQL verificados exitosamente.")


if __name__ == '__main__':
    main()
