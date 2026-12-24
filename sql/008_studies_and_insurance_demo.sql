BEGIN;

INSERT INTO demo_hospital.knowledge
  (category, item_key, title, content, source_url, checked_on, validation_status)
VALUES
  (
    'service',
    'diagnostic_studies',
    'Estudios publicados por el hospital',
    'La página pública de servicios enumera Mamografía, Sonografía, Rayos X y Tomografía. No detalla análisis de laboratorio. Esta lista describe servicios publicados; no confirma disponibilidad inmediata, requisitos, preparación, resultados ni cobertura. Para confirmar un estudio y sus condiciones, contactar al hospital.',
    'https://www.hospitalbuensamaritano.org/',
    '2026-12-24',
    'publicado_no_validado'
  ),
  (
    'faq',
    'insurance_demo_options',
    'ARS de ejemplo para la demo, pendientes de validación',
    'Para fines de demostración se muestran SeNaSa, Primera ARS (conocida como Humano), MAPFRE Salud ARS y ARS Universal, entre las ARS con más afiliados del régimen contributivo según la TSS a enero de 2025. Son opciones ilustrativas pendientes de validación con el hospital: esta lista no confirma que el hospital acepte esas ARS ni garantiza cobertura, copago o disponibilidad para un plan, consulta o estudio. Confirmar con el hospital y la aseguradora.',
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
