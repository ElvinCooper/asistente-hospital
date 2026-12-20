BEGIN;
CREATE TABLE IF NOT EXISTS demo_hospital.knowledge_embeddings (
  knowledge_id uuid NOT NULL REFERENCES demo_hospital.knowledge(id) ON DELETE CASCADE,
  model text NOT NULL CHECK (length(trim(model)) > 0),
  source_text text NOT NULL,
  embedding extensions.vector NOT NULL CHECK (extensions.vector_norm(embedding) > 0),
  indexed_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (knowledge_id, model)
);
ALTER TABLE demo_hospital.knowledge_embeddings ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON demo_hospital.knowledge_embeddings FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE FUNCTION demo_hospital.match_knowledge(
  query_embedding extensions.vector, model_name text, min_score double precision, max_hits integer
) RETURNS TABLE (item_key text, title text, content text, source_url text, score double precision)
LANGUAGE sql STABLE SECURITY INVOKER SET search_path = pg_catalog AS $$
  WITH candidates AS (
    SELECT k.item_key,k.title,k.content,k.source_url,
      CASE WHEN extensions.vector_dims(e.embedding) = extensions.vector_dims(query_embedding)
           THEN 1 - (e.embedding OPERATOR(extensions.<=>) query_embedding) END AS score
    FROM demo_hospital.knowledge k
    JOIN demo_hospital.knowledge_embeddings e ON e.knowledge_id=k.id
    WHERE k.active AND k.validation_status <> 'pendiente'
      AND e.model=model_name AND e.source_text=k.title || E'\n' || k.content
      AND extensions.vector_norm(query_embedding)>0
  )
  SELECT * FROM candidates WHERE score BETWEEN min_score AND 1.000001 AND min_score BETWEEN 0 AND 1
  ORDER BY score DESC,item_key LIMIT greatest(1,least(max_hits,3))
$$;
REVOKE ALL ON FUNCTION demo_hospital.match_knowledge(extensions.vector,text,double precision,integer) FROM PUBLIC, anon, authenticated;
COMMIT;
