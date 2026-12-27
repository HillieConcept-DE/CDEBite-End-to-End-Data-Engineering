"""Keep sheet data as text, including the original leading hash in order references."""
from common import SHEETS,cols,folder,need
import re
def convert(name,rows):
    import pyarrow as pa
    if len(rows)<2:raise ValueError('Empty sheet '+name)
    names=[re.sub('[^a-z0-9]+','_',s.strip().lower()).strip('_') for s in rows[0]]
    fields=cols(name)
    if any(names.count(c)!=1 for c in fields):raise ValueError('Check missing or duplicate headers for '+name+': '+', '.join(c for c in fields if names.count(c)!=1))
    data=[row for row in rows[1:] if any(str(v).strip() for v in row)]
    columns={}
    for field in fields:
        j=names.index(field)
        columns[field]=pa.array([r[j] if len(r)>j else None for r in data],type=pa.string())
    return pa.table(columns)
def sheets_client():
    import google.auth
    import gspread
    credentials, _ = google.auth.default(
        scopes=['https://www.googleapis.com/auth/spreadsheets.readonly']
    )
    return gspread.authorize(credentials)


def export(root):
    import pyarrow.parquet as pq
    client = sheets_client()
    for name in SHEETS:
        k='CDE_'+name.upper()
        tab=client.open_by_key(need(k+'_ID')).worksheet(need(k+'_TAB'))
        table=convert(name,tab.get_all_values())
        dest=root/folder(name);dest.mkdir(parents=True,exist_ok=True)
        pq.write_table(table,dest/'snapshot.parquet',compression='snappy')
