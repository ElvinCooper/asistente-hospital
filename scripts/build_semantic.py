"""Build the manual n8n indexer and private semantic retrieval subworkflow."""
import json
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL

ROOT = Path(__file__).resolve().parents[1] / "workflows"
MODEL = "gemini/gemini-embedding-2"
pg = next(n["credentials"] for n in json.loads((ROOT / "hospital-webchat-endpoint.json").read_text())["nodes"]
          if n["name"] == "Search Hospital Knowledge")


def node(name, kind, version, params, credentials=None):
    item = dict(name=name, type="n8n-nodes-base." + kind, typeVersion=version,
                id=str(uuid5(NAMESPACE_URL, "hospital-demo/" + name)), parameters=params)
    if credentials:
        item["credentials"] = credentials
    return item


def sql(name, query, args=None):
    options = {"queryBatching": "independently"}
    if args:
        options["queryReplacement"] = "={{ [" + args + "] }}"
    return node(name, "postgres", 2.6, dict(operation="executeQuery", query=query, options=options), pg)


def embed():
    return node("Embed", "httpRequest", 4.2, dict(
        method="POST", url="http://omniroute:20128/v1/embeddings",
        authentication="genericCredentialType", genericAuthType="httpHeaderAuth",
        sendBody=True, specifyBody="json",
        jsonBody="={{ JSON.stringify({model: $json.model, input: $json.input}) }}",
        options={"timeout": 15000}), {"httpHeaderAuth": {"name": "OmniRoute Hospital Demo", "id": "UNQwykWDQAKyNUQ8"}})


def save(filename, name, nodes):
    edges = {}
    for i, n in enumerate(nodes):
        n["position"] = [240*i, 0]
        if i:
            edges[nodes[i-1]["name"]] = {"main": [[{"node": n["name"], "type": "main", "index": 0}]]}
    settings = dict(executionOrder="v1", saveDataSuccessExecution="none",
                    saveDataErrorExecution="none", saveManualExecutions=False)
    workflow = dict(name="Hospital Demo — " + name, active=False, nodes=nodes, connections=edges, settings=settings)
    (ROOT / filename).write_text(json.dumps(workflow, ensure_ascii=False, indent=2)+"\n")


save("hospital-index.json", "Index knowledge", [
    node("Start", "manualTrigger", 1, {}),
    sql("Documents", f"""SELECT k.id, k.title || E'\\n' || k.content AS input, '{MODEL}' AS model
FROM demo_hospital.knowledge k LEFT JOIN demo_hospital.knowledge_embeddings e
ON e.knowledge_id=k.id AND e.model='{MODEL}'
WHERE k.active AND e.source_text IS DISTINCT FROM (k.title || E'\\n' || k.content)
ORDER BY k.item_key"""),
    embed(),
    sql("Save vector", """INSERT INTO demo_hospital.knowledge_embeddings
(knowledge_id,model,source_text,embedding)
SELECT id,$2,$3,$4::extensions.vector FROM demo_hospital.knowledge
WHERE id=$1::uuid AND active AND title || E'\\n' || content=$3
ON CONFLICT (knowledge_id,model) DO UPDATE SET source_text=excluded.source_text,
embedding=excluded.embedding,indexed_at=now() RETURNING knowledge_id""",
        "$('Documents').item.json.id, $('Documents').item.json.model, $('Documents').item.json.input, JSON.stringify($json.data[0].embedding)")
])

save("hospital-search.json", "Search approved topics", [
    node("Topic", "executeWorkflowTrigger", 1.1, {"workflowInputs":{"values":[{"name":"topic","type":"string"}]}}),
    sql("Approved topic", f"""SELECT topic AS input, '{MODEL}' AS model
FROM (VALUES ('Dirección física, calle y ubicación en La Romana'), ('teléfono institucional'), ('Horario general de consultas de lunes a viernes'),
('Solicitud de cita médica simulada'), ('Correo institucional')) AS approved(topic) WHERE topic=$1""", "$json.topic"),
    embed(),
    sql("Retrieve", """SELECT item_key,title,source_url,score
FROM demo_hospital.match_knowledge($1::extensions.vector,$2,0.60,3)""",
        "JSON.stringify($json.data[0].embedding), $('Approved topic').item.json.model")
])
