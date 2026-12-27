from datetime import datetime, timedelta, timezone
from airflow.sdk import DAG, task

HOST = 'dbc-cbd0e542-3473.cloud.databricks.com'
HTTP_PATH = '/sql/1.0/warehouses/7a1c7ce34994a7aa'
DBT = '/home/airflow/cdebite-dbt/bin/dbt'
PROJECT = '/opt/cdebite/project'
PROFILE = '/opt/cdebite/profile'

def credentials(conn_id):
    if conn_id != "cdebite_sql":
        raise ValueError("Only cdebite_sql is allowed")
    import os
    if conn_id == 'worker_env':
        return os.getenv('DATABRICKS_CLIENT_ID'), os.getenv('DATABRICKS_CLIENT_SECRET')
    from airflow.sdk import Connection
    c = Connection.get(conn_id)
    extra = c.extra_dejson or {}
    if c.host and c.host.removeprefix('https://').rstrip('/') != HOST:
        raise ValueError('Connection host differs from the approved workspace.')
    return extra.get('client_id') or c.login, extra.get('client_secret') or c.password

def token_for(conn_id):
    import requests
    from airflow.sdk.log import mask_secret
    key, secret = credentials(conn_id)
    if not key or not secret:
        raise ValueError('Set a connection with OAuth application ID in Login and secret in Password.')
    mask_secret(secret)
    response = requests.post('https://' + HOST + '/oidc/v1/token',
        auth=(key, secret), data={'grant_type':'client_credentials','scope':'sql'},
        timeout=(10,30), allow_redirects=False)
    if response.status_code != 200:
        raise RuntimeError(f'OAuth returned HTTP {response.status_code}. Check credential mapping and scope.')
    token = response.json().get('access_token')
    if not token:
        raise ValueError('OAuth response missing token')
    mask_secret(token)
    return token

def command(args, tmp, token, capture=False):
    import os, subprocess
    env = {k:v for k,v in os.environ.items() if k in (
        'HOME','PATH','LANG','LC_ALL','TZ','SSL_CERT_FILE','REQUESTS_CA_BUNDLE','HTTPS_PROXY','NO_PROXY')}
    env.update(DATABRICKS_HOST=HOST, DATABRICKS_HTTP_PATH=HTTP_PATH, DATABRICKS_AUTH_TYPE='pat',
        DBT_ENV_SECRET_DATABRICKS_TOKEN=token, DBT_SEND_ANONYMOUS_USAGE_STATS='false',
        DBT_TARGET_PATH=tmp+'/target', DBT_LOG_PATH=tmp+'/logs', DBT_USE_COLORS='false')
    return subprocess.run([DBT,*args,'--project-dir',tmp+'/project','--profiles-dir',tmp],
        cwd=tmp, env=env, check=True, stdout=subprocess.PIPE if capture else None,
        text=True, timeout=1200).stdout

def _notify(context,kind):
    import smtplib, ssl
    from email.message import EmailMessage
    from airflow.sdk import Connection
    c = Connection.get('cdebite_gmail')
    address = (c.login or '').strip()
    password = (c.password or '').replace(' ', '').strip()
    if not address or not password or any(ch in address for ch in ',;\r\n') or address.count('@') != 1:
        raise ValueError('Review cdebite_gmail Login and Password.')
    ti = context['ti']
    msg = EmailMessage()
    msg['From'] = msg['To'] = address
    msg['Subject'] = '[CDEBite] '+kind+' | '+ti.dag_id+' | '+ti.task_id
    msg.set_content(f"{kind}\nDAG: {ti.dag_id}\nTask: {ti.task_id}\nRun: {ti.run_id}\nAttempt: {ti.try_number}\nOpen Airflow at http://localhost:8081 on the project PC to review the task log.")
    with smtplib.SMTP_SSL('smtp.gmail.com',465,context=ssl.create_default_context(),timeout=20) as smtp:
        smtp.login(address,password)
        smtp.send_message(msg,from_addr=address,to_addrs=[address])
    print('Gmail SMTP accepted the alert.')

def alert_failure(context):
    _notify(context,'Task failed')


def build(stage, tmp, token):
    import json
    from pathlib import Path
    if stage in ('silver','gold'):
        command(['build','--select','tag:cdebite_'+stage],tmp,token)
        results = json.loads(Path(tmp,'target','run_results.json').read_text())['results']
        for kind,minimum in [('model',12),('test',52 if stage=='silver' else 41)]:
            rows=[r for r in results if r['unique_id'].startswith(kind+'.')]
            if len(rows)<minimum or any(r['status'] not in ('pass','success','warn') for r in rows):
                raise RuntimeError('Missing or incomplete '+stage+' '+kind+' results')
    elif stage == 'kpi':
        sql = """with d as (
          select sum(orders_placed) as placed, sum(deliveries) as delivered,
                 sum(cancellations) as cancelled, sum(in_progress) as open_orders,
                 sum(payment_attempts) as attempts, sum(refund_tickets) as refunds,
                 sum(delivered_value) as delivered_value, sum(approved_refunds) as approved_refunds
          from {{ ref('mart_daily_performance') }}
        )
        select d.*, (select count(*) from {{ ref('stg_orders') }}) as expected_orders,
               (select count(*) from {{ ref('stg_payments') }}) as expected_attempts,
               (select count(*) from {{ ref('stg_refunds') }}) as expected_refunds from d"""
        result=command(['show','--quiet','--output','json','--inline',sql],tmp,token,True)
        row=json.loads(result)['show'][0]
        print('Gold totals',row,flush=True)
        if not (row['placed'] and row['placed']==row['expected_orders']==row['delivered']+row['cancelled']+row['open_orders']
                and row['attempts']==row['expected_attempts'] and row['refunds']==row['expected_refunds']):
            raise RuntimeError('Gold aggregates do not reconcile to Silver')
    else:
        raise ValueError('Unknown stage')

def configure(tmp, label):
    import shutil
    from pathlib import Path
    import yaml
    project = Path(tmp, 'project')
    shutil.copytree(PROJECT, project, ignore=shutil.ignore_patterns('target', 'logs', 'example', '.git'))
    path = project / 'models/staging/cdebite_silver/sources.yml'
    sources = yaml.safe_load(path.read_text())
    source, = [s for s in sources['sources'] if s['name'] == 'cdebite_bronze']
    if len(source['tables']) != 12 or source['schema'] != 'cdebite_capstone':
        raise ValueError('Review Bronze mapping')
    for table in source['tables']:
        if not table['name'].startswith('raw_'):
            raise ValueError('Unexpected source')
        table['identifier'] = 'candidate_' + label + '_' + table['name'][4:]
    path.write_text(yaml.safe_dump(sources))
    profile = yaml.safe_load(Path(PROFILE, 'profiles.yml').read_text())
    profile['cdebite_analytics']['outputs']['dev']['schema'] = 'cdebite_' + label
    Path(tmp, 'profiles.yml').write_text(yaml.safe_dump(profile))
    print('Run schema', 'workspace.cdebite_' + label)


@task(do_xcom_push=False, retries=1, retry_delay=timedelta(minutes=2),
      execution_timeout=timedelta(minutes=45), on_failure_callback=alert_failure)
def execute_snapshot(stage):
    import hashlib
    import os
    import subprocess
    import tempfile
    from airflow.sdk import get_current_context
    run_id = get_current_context()['run_id']
    label = 's' + hashlib.sha256(run_id.encode()).hexdigest()[:24]
    print('Snapshot', label)
    if stage in ('extract', 'bronze'):
        env = {k: v for k, v in os.environ.items() if k in ('HOME','PATH','LANG','CDE_LANDING_URI')}
        if stage == 'extract':
            env.update({k:v for k,v in os.environ.items() if k.startswith(('AWS_', 'CDE_','GOOGLE_APPLICATION_CREDENTIALS'))})
        else:
            env.update(DATABRICKS_HOST=HOST, DATABRICKS_HTTP_PATH=HTTP_PATH,
                       DBT_ENV_SECRET_DATABRICKS_TOKEN=token_for('cdebite_sql'))
        subprocess.run(['/home/airflow/ingest/bin/python','/opt/cdebite/ingestion/pipeline.py',stage,label],
                       env=env, check=True, timeout=2400)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            configure(tmp, label)
            build(stage, tmp, token_for('cdebite_sql'))


with DAG('cdebite_snapshot_to_gold', schedule=None, catchup=False, max_active_runs=1,
         start_date=datetime(2026,1,1,tzinfo=timezone.utc), tags=['cdebite','snapshot']) as snapshot_dag:
    previous = None
    for stage in ('extract','bronze','silver','gold','kpi'):
        current = execute_snapshot.override(task_id=stage)(stage)
        if previous is not None:
            previous >> current
        previous = current
