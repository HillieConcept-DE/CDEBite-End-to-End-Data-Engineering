import json, os, re
from pathlib import Path
SCHEMA=json.loads(Path(__file__).with_name('schema.json').read_text())
PG='orders order_items users couriers restaurants payments'.split()
SHEETS=['refunds','courier_shifts','marketing_campaigns_promos','restaurant_commission_contracts']
GPS=['app_events','driver_gps_pings']
REGION='eu-central-1'
def cols(name):
    return [c for c in SCHEMA[name] if c not in ('source_file','loaded_at_utc','_rescued_data')]
def need(key):
    s=os.environ.get(key,'').strip()
    if not s: raise ValueError('Missing setting '+key)
    return s
def folder(name):
    if name in PG:return 'postgres/'+name
    if name in GPS:return 'telemetry/'+name
    return 'google_sheets/'+('support_refunds_disputes' if name=='refunds' else name)
def uri(value):
    m=re.fullmatch(r's3://([a-z0-9][a-z0-9.-]{1,61}[a-z0-9])/([A-Za-z0-9_./=-]+)',value.rstrip('/'))
    if not m or any(p in ('','.','..') for p in m[2].split('/')):raise ValueError('Expected a dedicated S3 folder URI')
    return m.groups()
def inspect_files(root):
    import pyarrow.parquet as pq
    counts={}; files={}
    for name in PG+SHEETS+GPS:
        paths=sorted((root/folder(name)).rglob('*.parquet'))
        if not paths or (name not in GPS and len(paths)!=1):
            raise ValueError(name+': expected one current snapshot per non-telemetry dataset and at least one telemetry part')
        rows=0
        for p in paths:
            if not p.resolve().is_relative_to(root.resolve()):raise ValueError('Unexpected file link')
            meta=pq.read_metadata(p)
            missing=set(cols(name))-set(meta.schema.to_arrow_schema().names)
            if missing:raise ValueError(name+' missing fields: '+', '.join(sorted(missing)))
            rows+=meta.num_rows
        if not rows:raise ValueError('Empty dataset '+name)
        print(name,len(paths),'files',rows,'rows')
        counts[name]=rows;files[name]=paths
    print('TOTAL',sum(map(len,files.values())),'files',sum(counts.values()),'rows')
    return counts,files
