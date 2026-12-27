"""Small snapshot export. All six tables share a read-only transaction."""
from common import PG,SCHEMA,cols,folder,need
import decimal
def resolve_tables(db):
    """Require one unique column-compatible source for each assigned dataset."""
    import os, re
    def norm(s):
        return re.sub('[^a-z0-9]', '', s.lower())
    wanted = os.getenv('CDE_PG_SCHEMA', '').strip()
    rows = db.execute("""
        SELECT table_schema, table_name, column_name
        FROM information_schema.columns
        WHERE table_schema NOT IN ('information_schema','auth','storage','vault','extensions')
          AND left(table_schema,3) <> 'pg_'
          AND regexp_replace(lower(table_name), '[^a-z0-9]', '', 'g') = ANY(%s::text[])
    """, ([prefix + norm(n) for n in PG for prefix in ('','cdebite','raw','cdebiteraw')],)).fetchall()
    tables = {}
    for schema, table, column in rows:
        if wanted and schema != wanted:
            continue
        tables.setdefault((schema,table),{}).setdefault(norm(column),[]).append(column)
    selected = {}
    for name in PG:
        matches = []
        for (schema,table), available in tables.items():
            if norm(table) not in [p+norm(name) for p in ('','cdebite','raw','cdebiteraw')]:
                continue
            missing = [c for c in cols(name) if len(available.get(norm(c),[]))!=1]
            label = re.sub('[^A-Za-z0-9_. -]','?',schema+'.'+table)
            if missing:
                print(name, label, 'missing or ambiguous fields', ','.join(missing), flush=True)
            else:
                print(name, label, 'compatible', flush=True)
                matches.append((schema,table,[available[norm(c)][0] for c in cols(name)]))
        if len(matches)==1:
            selected[name]=matches[0]
        else:
            print(name, 'compatible matches',len(matches),flush=True)
    if len(selected)!=len(PG):
        raise ValueError('Check PostgreSQL mappings')
    return selected

def export(root):
    import psycopg,pyarrow as pa,pyarrow.parquet as pq
    from psycopg import sql
    with psycopg.connect(need('CDE_PG_DSN'),connect_timeout=20) as db:
        db.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
        db.execute("SET LOCAL TIME ZONE 'UTC'")
        sources=resolve_tables(db)
        for name in PG:
            schema,table,physical=sources[name]
            print("Reading",name,flush=True)
            fields=cols(name)
            query=sql.SQL('SELECT {} FROM {}').format(sql.SQL(', ').join(map(sql.Identifier,physical)),sql.Identifier(schema,table))
            rows=db.execute(query).fetchall()
            if not rows:raise ValueError('No rows in '+name)
            arrays={}
            for c,values in zip(fields,zip(*rows)):
                typ=SCHEMA[name][c]
                if typ=='STRING':
                    arrays[c]=pa.array([str(x) if x is not None else None for x in values],type=pa.string())
                elif typ=='DECIMAL':
                    data=[decimal.Decimal(str(x)) if x is not None else None for x in values]
                    scale=max([2]+[-v.as_tuple().exponent for v in data if v is not None])
                    arrays[c]=pa.array(data,type=pa.decimal128(max(18,scale+10),scale))
                else:
                    arrays[c]=pa.array(values,type={'LONG':pa.int64(),'TIMESTAMP':pa.timestamp('us',tz='UTC'),'BOOLEAN':pa.bool_(),'DOUBLE':pa.float64()}[typ])
            dest=root/folder(name);dest.mkdir(parents=True,exist_ok=True)
            pq.write_table(pa.table(arrays),dest/'snapshot.parquet',compression='snappy')
