"""Airflow 3 DAGs for the existing CDEBite warehouse."""
from datetime import datetime, timedelta, timezone
from airflow.sdk import DAG, Param, task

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
    return subprocess.run([DBT,*args,'--project-dir',PROJECT,'--profiles-dir',PROFILE],
        cwd=tmp, env=env, check=True, stdout=subprocess.PIPE if capture else None,
        text=True, timeout=1200).stdout

@task(do_xcom_push=False, retries=1, retry_delay=timedelta(minutes=2),
      execution_timeout=timedelta(minutes=25))
def run_stage(stage):
    import tempfile, json
    from pathlib import Path
    from airflow.sdk import get_current_context
    cid = get_current_context()['params']['connection_id']
    with tempfile.TemporaryDirectory(prefix='cdebite_') as tmp:
        token = token_for(cid)
        if stage == 'check':
            command(['debug'],tmp,token)
            command(['show','--inline','select count(*) as bronze_orders from workspace.cdebite_capstone.raw_orders'],tmp,token)
        elif stage in ('silver','gold'):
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

# CDEBite email delivery. Only sends to the configured account.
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

@task(retries=0,do_xcom_push=False,on_failure_callback=alert_failure)
def test_email():
    from airflow.sdk import get_current_context
    ctx = get_current_context()
    if ctx['params']['simulate_failure']:
        raise RuntimeError('Deliberate test of the CDEBite failure callback')
    _notify(ctx,'Alert delivery test')

with DAG('cdebite_gmail_test',schedule=None,catchup=False,max_active_runs=1,
         start_date=datetime(2026,1,1,tzinfo=timezone.utc),
         params={'simulate_failure':Param(False,type='boolean')},tags=['cdebite']) as gmail_test:
    test_email()


def workflow(name, stages):
    with DAG(dag_id=name, start_date=datetime(2026,1,1,tzinfo=timezone.utc),
             schedule=None, catchup=False, max_active_runs=1, tags=['cdebite','dbt'],
             params={'connection_id':Param('cdebite_sql',type='string',minLength=1,
                       description='Airflow connection ID only. Use worker_env for existing worker OAuth environment variables.')}) as dag:
        previous=None
        for stage in stages:
            current=run_stage.override(task_id=stage, on_failure_callback=alert_failure)(stage)
            if previous is not None:
                previous >> current
            previous=current
    return dag

preflight=workflow('cdebite_dbt_check',['check'])
transform=workflow('cdebite_dbt_transform',['check','silver','gold','kpi'])
