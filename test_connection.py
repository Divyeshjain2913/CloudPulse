from google.cloud import bigquery

PROJECT_ID = "project-b20eba83-ab88-4e8b-b8e"

try:
    client = bigquery.Client(project=PROJECT_ID)

    print("Google Cloud BigQuery connection successful!")

    datasets = list(client.list_datasets())

    print("Available datasets:", len(datasets))

except Exception as e:
    print("Connection failed:", e)