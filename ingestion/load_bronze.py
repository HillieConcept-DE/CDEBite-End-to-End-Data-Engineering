"""Upload a validated, unique snapshot and create new candidate Delta tables."""
from common import cols,need,folder,uri,REGION,GPS
import re
def statements(base,run,counts):
    if not re.fullmatch('[a-z][a-z0-9_]{2,36}',run):raise ValueError('Invalid run label')
    uri(base)
    for n,total in counts.items():
        target=f'workspace.cdebite_capstone.candidate_{run}_{n}'
        projection=', '.join('`'+c+'`' for c in cols(n))
        if n in GPS:projection+=', _metadata.file_path as source_file'
        path=f"{base.rstrip('/')}/{run}/{folder(n)}/"
        ddl=f"""CREATE TABLE {target} USING DELTA AS
SELECT {projection}, _rescued_data, current_timestamp() AS loaded_at_utc
FROM read_files('{path}', format => 'parquet', rescuedDataColumn => '_rescued_data')"""
        yield target,ddl,total
def publish(root,run,counts,files):
    import boto3
    base=need('CDE_LANDING_URI').rstrip('/')
    bucket,prefix=uri(base)
    s3=boto3.client('s3',region_name=REGION)
    if s3.get_bucket_location(Bucket=bucket)['LocationConstraint']!=REGION:raise ValueError('Destination must be eu-central-1')
    if s3.list_objects_v2(Bucket=bucket,Prefix=prefix+'/'+run+'/',MaxKeys=1).get('KeyCount'):raise ValueError('Run prefix already exists')
    for paths in files.values():
        for p in paths:
            key=f'{prefix}/{run}/{p.relative_to(root).as_posix()}'
            with p.open('rb') as data:
                s3.put_object(Bucket=bucket,Key=key,Body=data,IfNoneMatch='*')
    return base
def load(base,run,counts):
    from databricks import sql
    host=need('DATABRICKS_HOST')
    if not re.fullmatch(r'[a-zA-Z0-9-]+\.cloud\.databricks\.com',host):raise ValueError('Check AWS workspace hostname')
    with sql.connect(server_hostname=host,http_path=need('DATABRICKS_HTTP_PATH'),access_token=need('DBT_ENV_SECRET_DATABRICKS_TOKEN')) as conn:
        with conn.cursor() as cur:
            cur.execute("SET TIME ZONE 'UTC'")
            for table,ddl,total in statements(base,run,counts):
                cur.execute(ddl)
                cur.execute(f'SELECT count(*), count(_rescued_data) FROM {table}')
                actual,rescued=cur.fetchone()
                print(table,actual,'rows',rescued,'rescued')
                if actual!=total or rescued:raise ValueError('Inspect candidate '+table)
