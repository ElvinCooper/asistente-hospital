BEGIN;
INSERT INTO demo_hospital.knowledge_embeddings(knowledge_id,model,source_text,embedding)
SELECT id,'test:rollback',title || E'\n' || content,'[1,0]' FROM demo_hospital.knowledge WHERE item_key='address';
DO $$
BEGIN
 IF (SELECT count(*) FROM demo_hospital.match_knowledge('[1,0]','test:rollback',0.9,1))<>1
 OR EXISTS(SELECT FROM demo_hospital.match_knowledge('[1,0,0]','test:rollback',0.9,1))
 OR EXISTS(SELECT FROM demo_hospital.match_knowledge('[0,1]','test:rollback',0.9,1))
 OR EXISTS(SELECT FROM demo_hospital.match_knowledge('[1,0]','test:other',0.9,1))
 THEN RAISE EXCEPTION 'unexpected similarity result'; END IF;
 UPDATE demo_hospital.knowledge_embeddings SET source_text='stale' WHERE model='test:rollback';
 IF EXISTS(SELECT FROM demo_hospital.match_knowledge('[1,0]','test:rollback',0.9,1))
 THEN RAISE EXCEPTION 'stale match'; END IF;
END $$;
ROLLBACK;
