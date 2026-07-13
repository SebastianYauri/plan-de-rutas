#!/usr/bin/env python3
"""Convierte los JSON scrapeados de Wikiroutes (wr_data/) en paraderos_wikiroutes.csv
con el mismo espíritu de esquema que la BBDD Moovit, para que generar_datos.py los integre."""
import csv
import json
import os
import sys
import glob

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WR_DIR = sys.argv[1] if len(sys.argv) > 1 else None
if not WR_DIR or not os.path.isdir(WR_DIR):
    print("Uso: integrar_wikiroutes.py <carpeta wr_data>")
    sys.exit(1)
CSV_OUT = os.path.join(BASE, 'paraderos_wikiroutes.csv')

filas = []
rutas_sin_coord = []
for fn in sorted(glob.glob(os.path.join(WR_DIR, '*.json'))):
    with open(fn, encoding='utf-8') as f:
        d = json.load(f)
    ruta = d.get('ruta', '')
    if ruta == '__done__':
        continue
    for idx, s in enumerate(d['sentidos']):
        orden = 0
        perdidos = 0
        for stop in s['stops']:
            if not stop.get('coord'):
                perdidos += 1
                continue
            orden += 1
            filas.append({
                'ruta_prr': ruta,
                'sentido_idx': str(idx),
                'sentido_desc': s['desc'].replace('—', '-'),
                'orden': orden,
                'paradero': stop['name'],
                'lat': stop['coord'][0],
                'lng': stop['coord'][1],
                'wr_stop_id': stop['id'],
                'en_servicio': 'si' if d.get('enServicio') else 'no',
                'fuente_url': f"https://wikiroutes.info/es/{d['city']}?routes={d['wrId']}",
            })
        if perdidos:
            rutas_sin_coord.append((ruta, idx, perdidos))

with open(CSV_OUT, 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=['ruta_prr', 'sentido_idx', 'sentido_desc', 'orden',
                                      'paradero', 'lat', 'lng', 'wr_stop_id', 'en_servicio', 'fuente_url'])
    w.writeheader()
    w.writerows(filas)

rutas = sorted(set(x['ruta_prr'] for x in filas))
print(f"Rutas: {len(rutas)} | Filas de paraderos: {len(filas)}")
if rutas_sin_coord:
    print(f"Paraderos sin coordenada (omitidos): {sum(x[2] for x in rutas_sin_coord)} en {len(rutas_sin_coord)} ruta+sentido")
print(f"Escrito: {CSV_OUT}")
