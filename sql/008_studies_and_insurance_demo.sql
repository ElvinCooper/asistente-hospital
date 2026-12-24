BEGIN;

INSERT INTO demo_hospital.knowledge
  (category, item_key, title, content, source_url, checked_on, validation_status)
VALUES
  (
    'service',
    'diagnostic_studies',
    'Estudios publicados por el hospital',
    'El hospital ofrece Mamografía, Sonografía, Rayos X y Tomografía. No tengo un listado de análisis de laboratorio ni detalles de preparación. La disponibilidad, los requisitos y la cobertura de cada estudio se confirman con el hospital.',
    'https://www.hospitalbuensamaritano.org/',
    '2026-12-24',
    'publicado_no_validado'
  ),
  (
    'faq',
    'insurance_demo_options',
    'ARS que puedes consultar',
    'El hospital trabaja con SeNaSa, Primera ARS (Humano), MAPFRE Salud ARS y ARS Universal. La cobertura puede variar según el médico y el plan.',
    'https://www.tss.gob.do/transparencia/assets/iescs_sdss012025.pdf',
    '2026-12-24',
    'pendiente'
  )
ON CONFLICT (item_key) DO UPDATE SET
  category = EXCLUDED.category,
  title = EXCLUDED.title,
  content = EXCLUDED.content,
  source_url = EXCLUDED.source_url,
  checked_on = EXCLUDED.checked_on,
  validation_status = EXCLUDED.validation_status,
  active = true;

COMMIT;
