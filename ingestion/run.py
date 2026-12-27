"""Read-only inventory by default. Live actions are separate and explicit."""
import argparse,json,sys
from pathlib import Path
from datetime import datetime,timezone
from common import inspect_files

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['audit','extract','upload','candidate'])
    parser.add_argument('directory',type=Path,help='Local raw folder to inspect, or a fresh external folder for extract')
    args=parser.parse_args()
    root=args.directory.resolve()
    if args.action=='extract':
        if any((p/'.git').exists() for p in [root,*root.parents]):raise ValueError('Choose private snapshot storage outside Git')
        root.mkdir(parents=True,exist_ok=False)
        import extract_telemetry,extract_google_sheets,extract_postgres
        for module in [extract_google_sheets,extract_postgres,extract_telemetry]:
            print('Starting',module.__name__,flush=True)
            module.export(root)
    counts,files=inspect_files(root)
    if args.action in ['audit','extract']:return
    import load_bronze,uuid
    marker=root/'.cdebite-upload.json'
    if args.action=='upload':
        if marker.exists():raise ValueError('Already uploaded. Use a fresh snapshot folder.')
        run=datetime.now(timezone.utc).strftime('r%Y%m%d_%H%M%S_')+uuid.uuid4().hex[:8]
        print('New upload label',run,flush=True)
        base=load_bronze.publish(root,run,counts,files)
        with marker.open('x') as out:json.dump(dict(run=run,counts=counts,base=base),out)
    else:
        meta=json.loads(marker.read_text())
        from common import need
        if meta['counts']!=counts or meta['base']!=need('CDE_LANDING_URI').rstrip('/'):raise ValueError('Snapshot counts or destination changed')
        load_bronze.load(meta['base'],meta['run'],counts)
if __name__=='__main__':
    try:main()
    except (ValueError,FileExistsError) as e:
        print('STOP:',str(e) if type(e) is ValueError and e.__traceback__.tb_next and not any(k in str(e) for k in ["://","password","token","secret"]) else type(e).__name__,file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print('STOP:',type(e).__name__,'Check settings locally. No source records printed.',file=sys.stderr)
        sys.exit(1)
