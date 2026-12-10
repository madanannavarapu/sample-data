import sys
sys.path.insert(0, '/app')
from services.shopify_admin import _get_access_token

token = _get_access_token('compliance-engine-test-store.myshopify.com')
print(f'Token: {token[:20]}...' if token else 'Token: None')

import urllib.request, json
url = 'https://compliance-engine-test-store.myshopify.com/admin/api/2024-01/customers.json?limit=5'
req = urllib.request.Request(url, headers={
    'X-Shopify-Access-Token': token,
    'Content-Type': 'application/json'
})
try:
    resp = urllib.request.urlopen(req, timeout=15)
    data = json.loads(resp.read())
    customers = data.get('customers', [])
    print(f'Customers: {len(customers)} returned')
    for c in customers[:3]:
        name = f'{c.get("first_name","")} {c.get("last_name","")}'.strip()
        email = c.get("email", "no email")
        print(f'  - {name} ({email})')
except Exception as e:
    print(f'API Error: {e}')
