import psycopg2
conn = psycopg2.connect(host='db', dbname='compliance_engine', user='postgres', password='Postgres@1')
cur = conn.cursor()

cur.execute("SELECT count(*) FROM connector_connections")
print(f"connector_connections rows: {cur.fetchone()[0]}")

cur.execute("SELECT count(*) FROM connector_configs")
print(f"connector_configs rows: {cur.fetchone()[0]}")

cur.execute("SELECT platform, count(*) FROM connector_connections GROUP BY platform")
rows = cur.fetchall()
print(f"\nconnector_connections by platform:")
for r in rows:
    print(f"  {r[0]}: {r[1]}")

cur.execute("SELECT platform, count(*) FROM connector_configs GROUP BY platform")
rows = cur.fetchall()
print(f"\nconnector_configs by platform:")
for r in rows:
    print(f"  {r[0]}: {r[1]}")

cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='public' AND (table_name LIKE '%shopify%' OR table_name LIKE '%oauth%' OR table_name LIKE '%token%')")
rows = cur.fetchall()
print(f"\nShopify/OAuth/token related tables:")
for r in rows:
    print(f"  {r[0]}")

cur.execute("SELECT id, platform, org_id FROM connector_connections LIMIT 10")
rows = cur.fetchall()
print(f"\nAll connector_connections (first 10):")
for r in rows:
    print(f"  {r}")

conn.close()
