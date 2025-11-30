# OpenSearch Playground: Sales Plan Data

This repository sets up a local OpenSearch (v2.14.0) environment using Docker Compose, indexes 2025 sales forecast data from `sample.json` (50 documents in the `rolling_sales_plan- ` index), and enables querying/visualization via curl or Dashboards. The data focuses on product forecasts for  -like fixtures (e.g., "ENG 890-79 BRASS TOP-MOUNT"), with monthly quantities, categories (`pgaf`), and revenue estimates.

**Context**: As of November 29, 2025, this setup is tailored for rolling sales plans—e.g., querying Nov-25 performance.

## Prerequisites
- Docker and Docker Compose installed.
- Python 3 (for generating bulk files).
- Basic familiarity with curl for API calls.

## Setup Instructions

### 1. Clone/Navigate to Repo
```
git clone <repo-url> opensearch-playground
cd opensearch-playground
```

### 2. Start OpenSearch Cluster
Save the following as `docker-compose.yml` (or use the provided one):
```yaml
version: '3'
services:
  opensearch:
    image: opensearchproject/opensearch:2.14.0
    container_name: os-node
    environment:
      - discovery.type=single-node
      - bootstrap.memory_lock=true
      - "OPENSEARCH_JAVA_OPTS=-Xms512m -Xmx512m"
      - "OPENSEARCH_INITIAL_ADMIN_PASSWORD=Sourav@123" 
    ulimits:
      memlock:
        soft: -1
        hard: -1
    ports:
      - "9200:9200"
      - "9600:9600"

  opensearch-dashboards:
    image: opensearchproject/opensearch-dashboards:2.14.0
    container_name: os-dash
    environment:
      - 'OPENSEARCH_HOSTS=["https://opensearch:9200"]'
      - OPENSEARCH_SECURITY_SSL_VERIFY=false
    ports:
      - "5601:5601"
    depends_on:
      - opensearch
```

Start the services:
```
docker compose up -d
```
- Wait 1-2 min for initialization: `docker compose logs opensearch` (look for GREEN health).
- Access:
  - OpenSearch API: `https://localhost:9200` (auth: `admin` / `Sourav@123`).
  - Dashboards UI: `http://localhost:5601` (login: `admin` / `Sourav@123`).

### 3. Prepare Data
- `sample.json`: Contains 50 JSON objects (sales plans). Example entry:
  ```json
  {
    "fun_code": "854.7538.695",
    "fun_code_description": "ENG 890-79 BRASS TOP-MOUNT",
    "pgaf": "Bathroom-Vanity",
    "sku_type": "Aftermarket Part",
    "jan-25": 0, "feb-25": 5, ..., "dec-25": 2,
    "total_quantity": 46,
    "avg_price": 18142,
    "estimated_revenue": 834532
  }
  ```
- Total: ~$40M estimated revenue across categories.

### 4. Generate Bulk NDJSON
Save as `bulk_insert.py` and run:
```python
import json

with open('sample.json', 'r') as f:
    data = json.load(f)

bulk_lines = []
for doc in data:
    bulk_lines.append(json.dumps({"index": {"_index": "rolling_sales_plan"}}))
    bulk_lines.append(json.dumps(doc))

with open('bulk_sample.json', 'w') as out:
    out.write('\n'.join(bulk_lines) + '\n')

print(f"Generated bulk_sample.json with {len(data)} documents.")
```
```
python3 bulk_insert.py
```
- Output: `bulk_sample.json` (NDJSON format: action lines + docs, no commas/arrays).

### 5. Create Index with Mappings (Optional but Recommended)
Optimizes fields (e.g., integers for months, keywords for categories):
```
curl -X PUT "https://localhost:9200/rolling-sales" \
  -H "Content-Type: application/json" \
  -u admin:Sourav@123 \
  -k \
  -d '{
  "mappings": {
    "properties": {
      "fun_code": {
        "type": "text",
        "fields": {
          "keyword": {"type": "keyword"},
          "sort": {"type": "keyword"}
        }
      },
      "fun_code_description": {
        "type": "text",
        "fields": {
          "keyword": {"type": "keyword"},
          "sort": {"type": "keyword"}
        }
      },
      "pgaf": {
        "type": "text",
        "fields": {
          "keyword": {"type": "keyword"},
          "sort": {"type": "keyword"}
        }
      },
      "sku_type": {
        "type": "text",
        "fields": {
          "keyword": {"type": "keyword"},
          "sort": {"type": "keyword"}
        }
      },
      "jan-25": {"type": "integer"},
      "feb-25": {"type": "integer"},
      "mar-25": {"type": "integer"},
      "apr-25": {"type": "integer"},
      "may-25": {"type": "integer"},
      "jun-25": {"type": "integer"},
      "jul-25": {"type": "integer"},
      "aug-25": {"type": "integer"},
      "sep-25": {"type": "integer"},
      "oct-25": {"type": "integer"},
      "nov-25": {"type": "integer"},
      "dec-25": {"type": "integer"},
      "total_quantity": {"type": "integer"},
      "avg_price": {"type": "float"},
      "estimated_revenue": {"type": "float"}
    }
  }
}'

```
- Response: `{"acknowledged":true}`.

### 6. Bulk Index Data
```
curl -X POST "https://localhost:9200/_bulk" \
  -H "Content-Type: application/x-ndjson" \
  -u admin:Sourav@123 \
  -k \
  --data-binary @bulk_sample.json
```
- Success: Array of 100 items (50 `"created"` results).

### 7. Verify Setup
- **Count Docs**:
  ```
  curl -X GET "https://localhost:9200/rolling_sales_plan/_count?pretty" -u admin:Sourav@123 -k
  ```
  - Expected: `{"count":50,...}`.

- **View Mappings**:
  ```
  curl -X GET "https://localhost:9200/rolling_sales_plan/_mapping?pretty" -u admin:Sourav@123 -k
  ```

- **Sample Query** (Nov 2025: ≥3 units, by category revenue):
  ```
  curl -X GET "https://localhost:9200/rolling_sales_plan/_search?pretty" \
    -H "Content-Type: application/json" \
    -u admin:Sourav@123 \
    -k \
    -d '{
      "query": {
        "bool": {
          "filter": [{"range": {"nov-25": {"gte": 3}}}]
        }
      },
      "aggs": {
        "revenue_by_pgaf": {
          "terms": {"field": "pgaf.keyword"},
          "aggs": {"total_rev": {"sum": {"field": "estimated_revenue"}}}
        }
      },
      "size": 5
    }'
  ```
  - In Dashboards: Management > Dev Tools (paste above) or Discover > Select index.

## Data Schema
| Field                  | Type    | Description                  | Example Value             |
|------------------------|---------|------------------------------|---------------------------|
| `fun_code`            | keyword | Unique product ID            | "854.7538.695"           |
| `fun_code_description`| text    | Product name                 | "ENG 890-79 BRASS TOP-MOUNT" |
| `pgaf`                | keyword | Category                     | "Bathroom-Vanity"        |
| `sku_type`            | keyword | Type                         | "Aftermarket Part"       |
| `jan-25` to `dec-25`  | integer | Monthly quantity forecast    | 0–10                     |
| `total_quantity`      | integer | Annual total                 | 46                       |
| `avg_price`           | float   | Avg unit price               | 18142                    |
| `estimated_revenue`   | float   | Total revenue (qty * price)  | 834532                   |

## Usage Examples
- **UI Exploration**: Dashboards > Discover > `rolling_sales_plan- ` > Filter `nov-25 > 0`.
- **Aggregations**: Sum Q4 revenue: `{"aggs": {"q4_rev": {"sum": {"field": "estimated_revenue"}}}}`.
- **Full-Text**: Search descriptions: `{"match": {"fun_code_description": "BRASS"}}`.

## Troubleshooting
- **Auth/Login Error**: Ensure password quoted in `docker-compose.yml`. Restart: `docker compose down && docker compose up -d`.
- **Bulk Parse Error**: Validate NDJSON: `head -n 10 bulk_sample.json` (action before doc). Use `-v` in curl.
- **Index Not Found**: Run PUT mappings first.
- **No Data**: Check logs: `docker compose logs opensearch | tail -20`.
- **Stop/Reset**: `docker compose down -v` (removes volumes/data).
- **Common Curl Flags**: `-k` (ignore certs), `-u` (auth), `?pretty` (format JSON).

## Next Steps
- **Visualize**: In Dashboards, create dashboards for monthly trends by `pgaf`.
- **Extend**: Add Python client (`opensearch-py`) for app integration; ingest pipelines for real-time updates.
- **Production**: Add volumes (`volumes: - data:/usr/share/opensearch/data`), multi-node, HTTPS certs, custom roles.
- **Data Source**: Extend `sample.json` for more entries; re-run bulk_insert.py.

For issues, check OpenSearch docs: [opensearch.org](https://opensearch.org/docs/latest). Built for  -inspired sales forecasting—happy querying! 🚀