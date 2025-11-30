import json

with open('sample.json', 'r') as f:
    data = json.load(f)

bulk_lines = []
for doc in data:
    bulk_lines.append(json.dumps({"index": {"_index": "rolling-sales-faber-test"}}))
    bulk_lines.append(json.dumps(doc))

bulk_content = '\n'.join(bulk_lines) + '\n'

with open('bulk_sample.json', 'w') as out:
    out.write(bulk_content)

print('\n'.join(bulk_lines[:4]))  


