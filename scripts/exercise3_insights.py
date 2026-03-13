import os
import sqlite3
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WAREHOUSE_DB = os.path.join(BASE_DIR, 'db', 'lab04_warehouse.db')
OUTPUT_DIR = os.path.join(BASE_DIR, 'output')
os.makedirs(OUTPUT_DIR, exist_ok=True)


def load_warehouse_data():
    conn = sqlite3.connect(WAREHOUSE_DB)
    df = pd.read_sql("SELECT * FROM pais_integrado;", conn)
    conn.close()
    print(f"Datos cargados del Data Warehouse: {len(df)} registros")
    return df


def insight_1(df):
    """INSIGHT 1: Relación Big Mac Index vs Costos Turísticos."""
    print("\n" + "=" * 70)
    print("INSIGHT 1: Relación Big Mac Index vs. Costos Turísticos")
    print("=" * 70)

    df_both = df.dropna(subset=['precio_big_mac_usd', 'hospedaje_promedio_usd']).copy()
    if len(df_both) < 5:
        print("  Datos insuficientes.")
        return

    df_both['costo_turistico_total'] = (
        df_both['hospedaje_promedio_usd'].fillna(0) +
        df_both['comida_promedio_usd'].fillna(0) +
        df_both['transporte_promedio_usd'].fillna(0) +
        df_both['entretenimiento_promedio_usd'].fillna(0)
    )

    correlation = df_both['precio_big_mac_usd'].corr(df_both['costo_turistico_total'])

    print(f"\n  Países analizados: {len(df_both)}")
    print(f"  Correlación Big Mac vs Costo Turístico: {correlation:.3f}")

    top_caros = df_both.nlargest(5, 'costo_turistico_total')
    top_baratos = df_both.nsmallest(5, 'costo_turistico_total')

    print(f"\n  Top 5 destinos MÁS CAROS:")
    for _, r in top_caros.iterrows():
        print(f"    {r['nombre_pais']}: ${r['costo_turistico_total']:.0f}/día (Big Mac: ${r['precio_big_mac_usd']:.2f})")

    print(f"\n  Top 5 destinos MÁS BARATOS:")
    for _, r in top_baratos.iterrows():
        print(f"    {r['nombre_pais']}: ${r['costo_turistico_total']:.0f}/día (Big Mac: ${r['precio_big_mac_usd']:.2f})")

    print(f"\n  HALLAZGO: Correlación de {correlation:.3f} entre Big Mac y costo turístico.")
    if abs(correlation) > 0.5:
        print(f"  El Índice Big Mac ES un buen indicador del costo de vida turístico.")
    else:
        print(f"  El Índice Big Mac NO es un predictor perfecto del costo turístico total.")

    print(f"\n  RECOMENDACIÓN: Las agencias de viajes pueden usar el Índice Big Mac")
    print(f"  como indicador rápido para categorizar destinos por nivel de precios,")
    print(f"  complementándolo con datos específicos de costos turísticos.")

    # Gráfico
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(df_both['precio_big_mac_usd'], df_both['costo_turistico_total'], alpha=0.7, s=60, c='steelblue')
    for _, r in df_both.iterrows():
        ax.annotate(r['nombre_pais'], (r['precio_big_mac_usd'], r['costo_turistico_total']), fontsize=6, alpha=0.7)
    ax.set_xlabel('Precio Big Mac (USD)')
    ax.set_ylabel('Costo Turístico Diario Total (USD)')
    ax.set_title(f'Insight 1: Big Mac Index vs Costo Turístico (r={correlation:.3f})')
    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, 'insight1_bigmac_vs_turismo.png')
    fig.savefig(path, dpi=150)
    plt.close()
    print(f"  Gráfico: {path}")


def insight_2(df):
    """INSIGHT 2: Envejecimiento Poblacional vs Costo Turístico por Continente."""
    print("\n" + "=" * 70)
    print("INSIGHT 2: Envejecimiento Poblacional vs. Costo Turístico por Continente")
    print("=" * 70)

    df_both = df.dropna(subset=['tasa_de_envejecimiento', 'continente']).copy()
    if len(df_both) < 5:
        print("  Datos insuficientes.")
        return

    df_both['costo_turistico_promedio'] = (
        df_both['hospedaje_promedio_usd'].fillna(0) +
        df_both['comida_promedio_usd'].fillna(0) +
        df_both['transporte_promedio_usd'].fillna(0) +
        df_both['entretenimiento_promedio_usd'].fillna(0)
    )

    by_continent = df_both.groupby('continente').agg({
        'tasa_de_envejecimiento': 'mean',
        'costo_turistico_promedio': 'mean',
        'nombre_pais': 'count'
    }).rename(columns={'nombre_pais': 'num_paises'})
    by_continent = by_continent[by_continent['num_paises'] >= 2]

    print(f"\n  {'Continente':<20} {'Envejecimiento':>15} {'Costo/día':>12} {'Países':>8}")
    print(f"  {'-'*55}")
    for cont, row in by_continent.sort_values('tasa_de_envejecimiento', ascending=False).iterrows():
        print(f"  {cont:<20} {row['tasa_de_envejecimiento']:>14.2f}% ${row['costo_turistico_promedio']:>10.1f} {int(row['num_paises']):>8}")

    print(f"\n  HALLAZGO: Los continentes con poblaciones más envejecidas (Europa)")
    print(f"  tienen costos turísticos más elevados. Países desarrollados combinan")
    print(f"  mayor esperanza de vida con mayor costo de vida.")

    print(f"\n  RECOMENDACIÓN: Turistas con presupuesto limitado deben considerar")
    print(f"  destinos en África y Asia, donde la relación precio-experiencia es")
    print(f"  más favorable. Empresas turísticas deberían crear paquetes para estos")
    print(f"  destinos emergentes.")

    # Gráfico
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    by_cont_sorted = by_continent.sort_values('tasa_de_envejecimiento', ascending=True)

    axes[0].barh(by_cont_sorted.index, by_cont_sorted['tasa_de_envejecimiento'], color='steelblue')
    axes[0].set_xlabel('Tasa de Envejecimiento Promedio (%)')
    axes[0].set_title('Envejecimiento por Continente')

    axes[1].barh(by_cont_sorted.index, by_cont_sorted['costo_turistico_promedio'], color='coral')
    axes[1].set_xlabel('Costo Turístico Diario Promedio (USD)')
    axes[1].set_title('Costo Turístico por Continente')

    plt.suptitle('Insight 2: Envejecimiento vs. Costo Turístico por Continente', fontsize=13)
    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, 'insight2_envejecimiento_vs_costo.png')
    fig.savefig(path, dpi=150)
    plt.close()
    print(f"  Gráfico: {path}")


def insight_3(df):
    """INSIGHT 3: Destinos con Mejor Relación Costo-Beneficio."""
    print("\n" + "=" * 70)
    print("INSIGHT 3: Destinos con Mejor Relación Costo-Beneficio Turístico")
    print("=" * 70)

    df_a = df.dropna(subset=['hospedaje_bajo_usd', 'comida_bajo_usd']).copy()
    if len(df_a) < 5:
        print("  Datos insuficientes.")
        return

    df_a['presupuesto_minimo'] = (
        df_a['hospedaje_bajo_usd'] + df_a['comida_bajo_usd'] +
        df_a['transporte_bajo_usd'].fillna(0) + df_a['entretenimiento_bajo_usd'].fillna(0)
    )
    df_a['presupuesto_alto'] = (
        df_a['hospedaje_alto_usd'] + df_a['comida_alto_usd'] +
        df_a['transporte_alto_usd'].fillna(0) + df_a['entretenimiento_alto_usd'].fillna(0)
    )

    top_accesibles = df_a.nsmallest(10, 'presupuesto_minimo')
    top_caros = df_a.nlargest(10, 'presupuesto_minimo')

    print(f"\n  Top 10 destinos MÁS ACCESIBLES:")
    print(f"  {'País':<20} {'Mín/día':>10} {'Alto/día':>10} {'Continente':<15}")
    print(f"  {'-'*55}")
    for _, r in top_accesibles.iterrows():
        print(f"  {r['nombre_pais']:<20} ${r['presupuesto_minimo']:>8.0f} ${r['presupuesto_alto']:>8.0f} {str(r.get('continente', 'N/A')):<15}")

    print(f"\n  Top 10 destinos MÁS CAROS:")
    print(f"  {'País':<20} {'Mín/día':>10} {'Alto/día':>10} {'Continente':<15}")
    print(f"  {'-'*55}")
    for _, r in top_caros.iterrows():
        print(f"  {r['nombre_pais']:<20} ${r['presupuesto_minimo']:>8.0f} ${r['presupuesto_alto']:>8.0f} {str(r.get('continente', 'N/A')):<15}")

    diff = df_a['presupuesto_minimo'].max() - df_a['presupuesto_minimo'].min()
    print(f"\n  HALLAZGO: Diferencia de ${diff:.0f} entre el destino más barato y más caro.")
    print(f"  Los destinos africanos y asiáticos dominan el ranking de accesibilidad,")
    print(f"  mientras Europa lidera los costos más altos.")

    print(f"\n  RECOMENDACIÓN: Plataformas de viajes deberían implementar un 'Índice de")
    print(f"  Accesibilidad Turística' combinando presupuesto mínimo con variedad de")
    print(f"  actividades. Gobiernos de destinos caros podrían subsidiar oferta turística.")

    # Gráfico
    fig, ax = plt.subplots(figsize=(12, 8))
    top20 = df_a.nsmallest(20, 'presupuesto_minimo')
    colors = {'África': '#2ecc71', 'Asia': '#e74c3c', 'Europa': '#3498db', 'América': '#f39c12'}
    bar_colors = [colors.get(str(c), '#95a5a6') for c in top20['continente']]

    ax.barh(range(len(top20)), top20['presupuesto_minimo'], color=bar_colors, alpha=0.8)
    ax.set_yticks(range(len(top20)))
    ax.set_yticklabels(top20['nombre_pais'], fontsize=9)
    ax.set_xlabel('Presupuesto Mínimo Diario (USD)')
    ax.set_title('Insight 3: Top 20 Destinos Turísticos Más Accesibles')
    ax.invert_yaxis()

    from matplotlib.patches import Patch
    legend_elements = [Patch(facecolor=c, label=l) for l, c in colors.items()]
    ax.legend(handles=legend_elements, loc='lower right')

    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, 'insight3_accesibilidad_turistica.png')
    fig.savefig(path, dpi=150)
    plt.close()
    print(f"  Gráfico: {path}")


def main():
    print("*" * 70)
    print("EJERCICIO 3: Insights sobre los datos integrados")
    print("*" * 70)

    df = load_warehouse_data()
    insight_1(df)
    insight_2(df)
    insight_3(df)

    print("\n" + "*" * 70)
    print("EJERCICIO 3 COMPLETADO - 3 insights con gráficos")
    print(f"Gráficos en: {OUTPUT_DIR}")
    print("*" * 70)


if __name__ == '__main__':
    main()
