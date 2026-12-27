# Run once for a NEW deployment. pip install cryptography if needed.
from pathlib import Path
import secrets, subprocess
from cryptography.fernet import Fernet
root=Path(__file__).resolve().parents[1]
p=root/'airflow/.env'
if not (root/'.git').is_dir() or p.parent.resolve()!=p.parent or subprocess.run(['git','-C',str(root),'check-ignore','-q','--','airflow/.env']).returncode:
    raise SystemExit('Check Git root and .env exclusion.')
values=dict(AIRFLOW_UID='50000',AIRFLOW_IMAGE_NAME='cdebite-submission-base:3.4.1',
    FERNET_KEY=Fernet.generate_key().decode(),CDEBITE_JWT_SECRET=secrets.token_hex(32),
    POSTGRES_PASSWORD=secrets.token_hex(24),CDEBITE_ADMIN_PASSWORD=secrets.token_hex(24))
with p.open('x',encoding='utf8') as out:
    for k,v in values.items():print(k+'='+v,file=out)
print('Created private airflow/.env. Do not share or regenerate it for an existing database.')
