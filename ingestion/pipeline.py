"""Single-worker snapshot with an incremental telemetry cache and immutable run marker."""
import hashlib
import json
import os
import re
import sys
import tempfile
import uuid
from pathlib import Path

from common import GPS, REGION, SCHEMA, folder, inspect_files, need, uri
from load_bronze import publish, statements


def cache_key(bucket, key, etag):
    return hashlib.sha256(json.dumps([bucket, key, etag]).encode()).hexdigest()


def telemetry(client, root, cache):
    cache.mkdir(exist_ok=True, parents=True)
    for name in GPS:
        bucket, prefix = uri(need('CDE_' + name.upper() + '_URI'))
        dest = root / folder(name)
        changed = reused = 0
        for page in client.get_paginator('list_objects_v2').paginate(Bucket=bucket, Prefix=prefix+'/'):
            for obj in page.get('Contents', []):
                key = obj['Key']
                if not key.endswith('.parquet'):
                    continue
                uri('s3://' + bucket + '/' + key)
                path = dest / key[len(prefix)+1:]
                if not path.resolve().is_relative_to(dest.resolve()) or path.exists():
                    raise ValueError('Unsafe or duplicate telemetry key')
                path.parent.mkdir(parents=True, exist_ok=True)
                part = cache / cache_key(bucket, key, obj['ETag'])
                if not part.exists() or part.stat().st_size != obj['Size']:
                    import shutil
                    with tempfile.NamedTemporaryFile(dir=cache, delete=False) as out:
                        temp = Path(out.name)
                        stream = client.get_object(Bucket=bucket, Key=key, IfMatch=obj['ETag'])['Body']
                        try:
                            shutil.copyfileobj(stream, out)
                        finally:
                            stream.close()
                    if temp.stat().st_size != obj['Size']:
                        raise ValueError('Incomplete part')
                    temp.replace(part)
                    changed += 1
                else:
                    reused += 1
                os.link(part, path)
        print(name, 'new or changed', changed, 'reused', reused)


def snapshot(state):
    import boto3
    import extract_google_sheets
    import extract_postgres
    client = boto3.client('s3', region_name=REGION)
    with tempfile.TemporaryDirectory(dir=state.parent) as tmp:
        root = Path(tmp)
        extract_postgres.export(root)
        extract_google_sheets.export(root)
        telemetry(client, root, state.parent / 'parts')
        counts, files = inspect_files(root)
        version = 'r' + uuid.uuid4().hex
        base = publish(root, version, counts, files)
        record = dict(version=version, base=base, counts=counts)
        pending = state.with_suffix('.tmp')
        pending.write_text(json.dumps(record))
        pending.replace(state)


def load(state, label):
    from databricks import sql
    record = json.loads(state.read_text())
    base = need('CDE_LANDING_URI').rstrip('/')
    if record['base'] != base or set(record['counts']) != set(SCHEMA):
        raise ValueError('Snapshot configuration mismatch')
    with sql.connect(server_hostname=need('DATABRICKS_HOST'), http_path=need('DATABRICKS_HTTP_PATH'),
                     access_token=need('DBT_ENV_SECRET_DATABRICKS_TOKEN')) as conn:
        with conn.cursor() as cur:
            cur.execute("SET TIME ZONE 'UTC'")
            for target, ddl, total in statements(base, record['version'], record['counts']):
                dest = target.replace('candidate_'+record['version']+'_', 'candidate_'+label+'_')
                cur.execute(ddl.replace('CREATE TABLE '+target, 'CREATE TABLE IF NOT EXISTS '+dest))
                cur.execute(f'SELECT count(*), count(_rescued_data) FROM {dest}')
                actual, rescued = cur.fetchone()
                print(dest, actual, 'rows', rescued, 'rescued')
                if actual != total or rescued:
                    raise ValueError('Bronze validation failed')


if __name__ == '__main__':
    try:
        action, label = sys.argv[1:]
        if not re.fullmatch('s[0-9a-f]{24}', label):
            raise ValueError('Invalid label')
        state = Path('/opt/airflow/cdebite-cache') / (label+'.json')
        state.parent.mkdir(exist_ok=True, parents=True)
        if action == 'extract':
            if not state.exists():
                snapshot(state)
            else:
                print('Reusing completed upload for this run')
        elif action == 'bronze':
            load(state, label)
        else:
            raise ValueError('Invalid step')
    except Exception as exc:
        sys.exit('Snapshot step failed: '+type(exc).__name__+'. Check private configuration and permissions.')
