import re
with open('/opt/shopify-project/docker-compose.yml') as f:
    content = f.read()

# Remove shopify-orchestrator service block
content = re.sub(
    r'\n  shopify-orchestrator:\n(?:    .*\n?)*',
    '\n',
    content
)

# Remove from nginx depends_on
content = re.sub(r'\n      - shopify-orchestrator', '', content)

# Clean up multiple blank lines
content = re.sub(r'\n{3,}', '\n\n', content)

with open('/opt/shopify-project/docker-compose.yml', 'w') as f:
    f.write(content)
print('Done')
