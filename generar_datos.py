#!/usr/bin/env python3
"""Genera portal/rutas.json desde BBDD_paraderos_MOOVIT.csv.

Reglas de depuración (validadas contra Moovit en vivo):
- Por (ruta, sentido): preferir filas 'codigo_nuevo'; si no hay, usar 'codigo_antiguo'.
- Ruta 1132: la copia 'codigo_antiguo' (línea 9605) es la ruta 1132 real;
  la copia 'codigo_nuevo' (línea "1132", Aeropuerto-Plaza San Martín) es la 1132-SX.
- Huérfanas: "1219 SX"->1219-SX, "1326 SX"->1326_SX, "1435 SX"->1435-SX; el resto se descarta.
"""
import csv
import json
import os
import re
import collections

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_IN = os.path.join(BASE, 'BBDD_paraderos_MOOVIT.csv')
JSON_OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rutas.json')

HUERFANAS = {'1219 SX': '1219-SX', '1326 SX': '1326_SX', '1435 SX': '1435-SX'}

with open(CSV_IN, encoding='utf-8-sig') as f:
    filas = list(csv.DictReader(f))

# Reasignar antes de agrupar
for x in filas:
    ruta = x['ruta_prr'].strip()
    if ruta == '1132':
        # antiguo (9605) = 1132 real; nuevo ("1132") = expreso 1132-SX
        x['ruta_prr'] = '1132' if x['match'] == 'codigo_antiguo' else '1132-SX'
        if x['match'] == 'codigo_antiguo':
            x['match'] = 'codigo_nuevo'  # tratar como versión preferida de 1132
    elif not ruta and x['codigo_moovit'] in HUERFANAS:
        x['ruta_prr'] = HUERFANAS[x['codigo_moovit']]
        x['match'] = 'codigo_nuevo'

grupos = collections.defaultdict(lambda: collections.defaultdict(list))
for x in filas:
    ruta = x['ruta_prr'].strip()
    if not ruta:
        continue
    grupos[(ruta, x['sentido_idx'])][x['match']].append(x)

rutas = collections.defaultdict(dict)
operadores = {}
n_stops = 0
for (ruta, sentido), versiones in sorted(grupos.items()):
    elegidas = versiones.get('codigo_nuevo') or versiones.get('codigo_antiguo')
    elegidas.sort(key=lambda x: int(x['orden']))
    stops = [[round(float(x['lat']), 6), round(float(x['lng']), 6), x['paradero']] for x in elegidas]
    n_stops += len(stops)
    rutas[ruta][sentido] = {'desc': elegidas[0]['sentido_desc'].strip(), 'stops': stops}
    operadores[ruta] = elegidas[0]['operador'].strip()

# Rutas complementarias scrapeadas de Wikiroutes (las que Moovit no publica)
fuentes = {r: 'moovit' for r in rutas}
en_servicio = {}
CSV_WR = os.path.join(BASE, 'paraderos_wikiroutes.csv')
if os.path.exists(CSV_WR):
    with open(CSV_WR, encoding='utf-8-sig') as f:
        wr = list(csv.DictReader(f))
    agregadas = set()
    for x in wr:
        ruta = x['ruta_prr']
        if ruta in rutas and fuentes.get(ruta) == 'moovit':
            continue  # Moovit manda si ya existe
        s = rutas[ruta].setdefault(x['sentido_idx'], {'desc': x['sentido_desc'], 'stops': []})
        s['stops'].append([round(float(x['lat']), 6), round(float(x['lng']), 6), x['paradero']])
        n_stops += 1
        fuentes[ruta] = 'wikiroutes'
        en_servicio[ruta] = x['en_servicio'] == 'si'
        operadores.setdefault(ruta, '')
        agregadas.add(ruta)
    print(f"Wikiroutes: {len(agregadas)} rutas agregadas")

def es_circular(r):
    """Ruta con un solo sentido cuyo recorrido es un bucle A-B-A (verificado en Moovit:
    la URL del sentido 1 redirige al 0; el recorrido único ya cubre ida y vuelta)."""
    if len(rutas[r]) != 1:
        return False
    s = next(iter(rutas[r].values()))
    partes = [re.sub(r'\(.*?\)', '', p).strip().lower() for p in s['desc'].split(' - ')]
    return (len(partes) >= 3 and partes[0] == partes[-1]) or s['stops'][0][2] == s['stops'][-1][2]

salida = {
    'rutas': [
        {'ruta': r, 'operador': operadores[r], 'circular': es_circular(r),
         'fuente': fuentes.get(r, 'moovit'),
         **({'en_servicio': en_servicio[r]} if r in en_servicio else {}),
         'sentidos': rutas[r]}
        for r in sorted(rutas)
    ]
}
with open(JSON_OUT, 'w', encoding='utf-8') as f:
    json.dump(salida, f, ensure_ascii=False, separators=(',', ':'))

ambos = sum(1 for r in rutas.values() if len(r) == 2)
circ = sum(1 for r in salida['rutas'] if r['circular'])
n_wr = sum(1 for r in salida['rutas'] if r['fuente'] == 'wikiroutes')
print(f"Rutas: {len(rutas)} ({ambos} con ida y vuelta, {circ} circulares, {len(rutas)-ambos-circ} con un solo sentido)")
print(f"Fuentes: {len(rutas)-n_wr} Moovit + {n_wr} Wikiroutes")
print(f"Paraderos: {n_stops}")
print(f"Escrito: {JSON_OUT} ({os.path.getsize(JSON_OUT)//1024} KB)")
