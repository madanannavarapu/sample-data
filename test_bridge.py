import sys
sys.path.insert(0, '/app')
from services.shopify_admin import _get_access_token, list_customers

token, shop = _get_access_token('compliance-engine-test-store.myshopify.com')
print(f'Token: {token[:20]}... Shop: {shop}')

customers, err = list_customers('compliance-engine-test-store.myshopify.com')
if err:
    print(f'ERROR: {err}')
else:
    print(f'Customers: {len(customers)} returned')
    for c in customers[:3]:
        print(f'  - {c.get("first_name","")} {c.get("last_name","")} ({c.get("email","no email")})')
