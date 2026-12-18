"""Carga las ocho exportaciones sin modificarlas. Python 3 + psql."""
import argparse,csv,io,json,subprocess,sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path

def preparar(folder):
    tables=json.loads(Path(__file__).with_name('modelo.json').read_text())['tablas']
    sources=[n for n in tables if n not in ('tipos_sensor','mediciones_sensor')]
    data={n:json.loads((folder/(n+'.json')).read_text(encoding='utf-8'),parse_float=Decimal) for n in sources}
    original={n:len(rows) for n,rows in data.items()}
    catalog={}
    for s in data['sensores']:
        tipo=s['tipo_sensor']; attrs=(s.pop('variable'),s.pop('unidad'))
        if tipo in catalog and catalog[tipo]!=attrs:
            raise ValueError(f'Tipo con magnitudes/unidades incompatibles: {tipo}')
        catalog[tipo]=attrs
    data['tipos_sensor']=[dict(tipo_sensor=t,variable=v,unidad=u) for t,(v,u) in sorted(catalog.items())]
    maps={}
    for n in ('centros_acopio','productores','tanques','lotes','sensores','lecturas_sensores','pruebas_calidad','eventos_operativos'):
        key=next(iter(tables[n]))['atributo']; maps[n]={r[key]:r for r in data[n]}
        if len(maps[n])!=len(data[n]): raise ValueError('PK duplicada en '+n)
    details=[]; before=0; wrong_tank=0; bad_detail=0
    for r in data['lecturas_sensores']:
        l=maps['lotes'][r['lote_id']]
        tank=r.pop('tanque_id')
        if l['tanque_id']!=tank: wrong_tank+=1
        before+=datetime.fromisoformat(r['fecha_hora'].replace('Z','+00:00'))<datetime.fromisoformat(l['fecha_recepcion'].replace('Z','+00:00'))
        temp=r.pop('sensores_temperatura'); a=r.pop('agitation'); e=r.pop('ambiente'); r['estado_agitacion']=a['estado_agitacion']
        readings=[(v['sensor_id'],v['valor'],'temperatura_leche',v['unidad'],position) for position,v in temp.items()]
        readings += [(a['giroscopio']['sensor_id'],a['giroscopio']['velocidad_angular_rad_s'],'giroscopio','rad/s','motor_agitador'),(a['acelerometro']['sensor_id'],a['acelerometro']['aceleracion_m_s2'],'acelerometro','m/s2','motor_agitador'),(e['sensor_temperatura_id'],e['temperatura_c'],'temperatura_ambiental','°C','entorno_tanque'),(e['sensor_humedad_id'],e['humedad_relativa_pct'],'humedad_ambiental','%','entorno_tanque')]
        if len(readings)!=7 or len({x[0] for x in readings})!=7: raise ValueError('Se esperaban siete sensores distintos en el formato exportado')
        for sid,val,typ,unit,pos in readings:
            s=maps['sensores'][sid]
            if (s['tanque_id'],s['tipo_sensor'],catalog[s['tipo_sensor']][1],s['ubicacion'])!=(tank,typ,unit,pos): bad_detail+=1
            details.append(dict(lectura_id=r['lectura_id'],sensor_id=sid,valor=val))
    data['mediciones_sensor']=details
    if wrong_tank or bad_detail: raise ValueError(f'Tanque de lote incoherente: {wrong_tank}; sensor/unidad/ubicación incoherente: {bad_detail}')
    for rel in json.loads(Path(__file__).with_name('modelo.json').read_text())['relaciones']:
        p,h,k=rel['padre'],rel['hijo'],rel['fk']; ids={r[k] for r in data[p]}
        if any(r[k] not in ids for r in data[h]): raise ValueError(f'FK huérfana: {h}.{k}')
    for n,cols in tables.items():
        keys={c['atributo'] for c in cols}
        for r in data[n]:
            if set(r)!=keys or any(v is None for v in r.values()): raise ValueError(f'Campos inesperados, faltantes o nulos en {n}: {set(r)^keys}')
    cross=sum(maps['productores'][r['productor_id']]['centro_id']!=maps['tanques'][r['tanque_id']]['centro_id'] for r in data['lotes'])
    over=sum(r['volumen_litros']>maps['tanques'][r['tanque_id']]['capacidad_litros'] for r in data['lotes'])
    early_quality=sum(datetime.fromisoformat(r['fecha_hora_muestreo'].replace('Z','+00:00'))<datetime.fromisoformat(maps['lotes'][r['lote_id']]['fecha_recepcion'].replace('Z','+00:00')) for r in data['pruebas_calidad'])
    report={'documentos_origen':original,'filas_destino':{n:len(data[n]) for n in tables},'lecturas_anteriores_recepcion':before,'lotes_centro_productor_distinto_receptor':cross,'lotes_volumen_mayor_capacidad_individual':over,'pruebas_antes_recepcion':early_quality,'lecturas_tanque_distinto_lote':wrong_tank,'mediciones_incoherentes_catalogo':bad_detail,'fk_huerfanas':0,'pk_duplicadas':0}
    return tables,data,report

def sql_copy(tables,data):
    out=io.StringIO();out.write('BEGIN;\nSET LOCAL search_path TO lacteos, public;\nSET LOCAL TIME ZONE \'UTC\';\n')
    for n,cols in tables.items():
        names=[c['atributo'] for c in cols]
        out.write(f'COPY {n} ({", ".join(names)}) FROM STDIN WITH (FORMAT csv);\n')
        writer=csv.writer(out,lineterminator='\n',quoting=csv.QUOTE_ALL)
        for r in data[n]: writer.writerow([r[k] for k in names])
        out.write('\\.\n')
    out.write('COMMIT;\n');return out.getvalue()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('carpeta',type=Path);p.add_argument('--dsn',help='Conexión PostgreSQL (omitir para solo validar)');args=p.parse_args()
    t,d,r=preparar(args.carpeta);print(json.dumps(r,ensure_ascii=False,indent=2),flush=True)
    if args.dsn:
        subprocess.run(['psql','-X','-v','ON_ERROR_STOP=1','-d',args.dsn],input=sql_copy(t,d),text=True,check=True)
