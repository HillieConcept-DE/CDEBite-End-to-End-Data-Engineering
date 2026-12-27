"""Compare local Parquet metadata to the recorded December Bronze snapshot."""
import sys
from pathlib import Path
REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'ingestion'))
from common import inspect_files, PG, GPS, SHEETS
BASE=dict(orders=15500,order_items=38754,users=2000,couriers=150,restaurants=120,payments=17327,
 refunds=662,courier_shifts=3472,marketing_campaigns_promos=5,restaurant_commission_contracts=240,
 app_events=77490,driver_gps_pings=80073)
def verify(root):
    counts,files=inspect_files(root)
    lines=['# Local snapshot reconciliation','',
        'Local Parquet metadata compared with the recorded December 2026 Bronze counts. No live SQL query or record-level comparison was performed.','',
        '| Dataset | Files | Local rows | Bronze baseline | Delta |','|---|---:|---:|---:|---:|']
    for n,expected in BASE.items():
        qty=len(files[n])
        if counts[n]!=expected or qty!=(31 if n in GPS else 1):raise SystemExit('Snapshot mismatch: '+n)
        lines.append(f'| {n} | {qty} | {counts[n]:,} | {expected:,} | 0 |')
    lines.extend(['| **Total** | **72** | **235,793** | **235,793** | **0** |','','The GPS count is before Silver deduplication. The baseline is historical and is not a production freshness threshold.'])
    return '\n'.join(lines)+'\n'
if __name__=='__main__':
    if len(sys.argv)!=2:sys.exit('Provide the raw folder path.')
    verify(Path(sys.argv[1]))
    print('PASS: all 12 dataset counts and file counts match the baseline.')
