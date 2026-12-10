import psycopg2
conn = psycopg2.connect(host='db', dbname='compliance_engine', user='postgres', password='Postgres@1')
cur = conn.cursor()

cur.execute("SELECT id, organization_id, platform, config_json FROM connector_configs WHERE platform='shopify'")
rows = cur.fetchall()
print(f"Shopify configs in connector_configs: {len(rows)}")
for r in rows:
    print(f"  id={r[0]}, org={r[1]}, platform={r[2]}, config_type={type(r[3]).__name__}")

conn.close()
