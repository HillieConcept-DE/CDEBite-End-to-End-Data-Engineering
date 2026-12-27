"""Small snapshot export. All six tables share a read-only transaction."""
from common import PG,SCHEMA,cols,folder,need
import decimal
def export(root):
    import psycopg,pyarrow as pa,pyarrow.parquet as pq
    from psycopg import sql
    import os
    with psycopg.connect(need('CDE_PG_DSN'),connect_timeout=20) as db:
        db.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
        db.execute("SET LOCAL TIME ZONE 'UTC'")
        for name in PG:
            fields=cols(name)
            query=sql.SQL('SELECT {} FROM {}').format(sql.SQL(', ').join(map(sql.Identifier,fields)),sql.Identifier(os.getenv('CDE_PG_SCHEMA','public'),name))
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
