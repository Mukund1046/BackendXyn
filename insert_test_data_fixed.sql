-- =====================================================
-- TEST DATA WITH PROPERLY FORMATTED UUIDs
-- =====================================================
-- User ID: c0486446-db88-41e7-9e5c-0166b1c58b3b
-- UUID Format: 8-4-4-4-12 characters
-- =====================================================

-- Insert test subjects
INSERT INTO subjects (id, account_owner_id, name, date_of_birth)
VALUES 
  (
    '11111111-1111-1111-1111-111111111111'::uuid,
    'c0486446-db88-41e7-9e5c-0166b1c58b3b'::uuid,
    'John Doe (Test Patient)',
    '1955-03-15'
  ),
  (
    '22222222-2222-2222-2222-222222222222'::uuid,
    'c0486446-db88-41e7-9e5c-0166b1c58b3b'::uuid,
    'Jane Smith (Family Member)',
    '1960-07-22'
  ),
  (
    '33333333-3333-3333-3333-333333333333'::uuid,
    'c0486446-db88-41e7-9e5c-0166b1c58b3b'::uuid,
    'Bob Johnson (Control)',
    '1948-11-08'
  )
ON CONFLICT (id) DO UPDATE SET
  name = EXCLUDED.name,
  date_of_birth = EXCLUDED.date_of_birth;

-- Insert health conditions
INSERT INTO health_conditions (id, subject_id, condition_name, diagnosis_date, severity)
VALUES 
  (
    'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa'::uuid,
    '11111111-1111-1111-1111-111111111111'::uuid,
    'Parkinson''s Disease',
    '2023-06-15',
    'moderate'
  ),
  (
    'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb'::uuid,
    '22222222-2222-2222-2222-222222222222'::uuid,
    'Essential Tremor',
    '2024-01-10',
    'mild'
  )
ON CONFLICT (id) DO UPDATE SET
  condition_name = EXCLUDED.condition_name,
  diagnosis_date = EXCLUDED.diagnosis_date;

-- Insert vowel test results
INSERT INTO vowel_tests (
  id, 
  subject_id, 
  condition_id,
  prediction_label,
  confidence_score,
  probability_parkinsons,
  vocal_features,
  audio_file_name,
  recorded_at
)
VALUES 
  (
    'aaaabbbb-cccc-dddd-eeee-111111111111'::uuid,
    '11111111-1111-1111-1111-111111111111'::uuid,
    'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa'::uuid,
    'Parkinson''s Detected',
    0.87,
    0.87,
    '{"MDVP:Fo(Hz)": 154.228, "MDVP:Fhi(Hz)": 161.469, "MDVP:Flo(Hz)": 147.920, "MDVP:Jitter(%)": 0.00784, "HNR": 21.033, "RPDE": 0.414783, "DFA": 0.815285, "PPE": 0.266482}'::jsonb,
    'john_vowel_test_1.wav',
    NOW() - INTERVAL '5 days'
  ),
  (
    'aaaabbbb-cccc-dddd-eeee-222222222222'::uuid,
    '11111111-1111-1111-1111-111111111111'::uuid,
    'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa'::uuid,
    'Parkinson''s Detected',
    0.82,
    0.82,
    '{"MDVP:Fo(Hz)": 156.340, "MDVP:Fhi(Hz)": 163.200, "MDVP:Flo(Hz)": 149.100, "MDVP:Jitter(%)": 0.00812, "HNR": 20.544, "RPDE": 0.423456, "DFA": 0.809123, "PPE": 0.278901}'::jsonb,
    'john_vowel_test_2.wav',
    NOW() - INTERVAL '2 days'
  ),
  (
    'aaaabbbb-cccc-dddd-eeee-333333333333'::uuid,
    '33333333-3333-3333-3333-333333333333'::uuid,
    NULL,
    'Healthy',
    0.91,
    0.09,
    '{"MDVP:Fo(Hz)": 197.076, "MDVP:Fhi(Hz)": 206.896, "MDVP:Flo(Hz)": 192.055, "MDVP:Jitter(%)": 0.00289, "HNR": 28.199, "RPDE": 0.281517, "DFA": 0.655054, "PPE": 0.174351}'::jsonb,
    'bob_vowel_test_1.wav',
    NOW() - INTERVAL '1 day'
  )
ON CONFLICT (id) DO UPDATE SET
  prediction_label = EXCLUDED.prediction_label,
  confidence_score = EXCLUDED.confidence_score;

-- Verify insertion
SELECT 
  'Subjects' as table_name,
  COUNT(*) as count
FROM subjects
WHERE account_owner_id = 'c0486446-db88-41e7-9e5c-0166b1c58b3b'
UNION ALL
SELECT 
  'Health Conditions' as table_name,
  COUNT(*) as count
FROM health_conditions hc
JOIN subjects s ON s.id = hc.subject_id
WHERE s.account_owner_id = 'c0486446-db88-41e7-9e5c-0166b1c58b3b'
UNION ALL
SELECT 
  'Vowel Tests' as table_name,
  COUNT(*) as count
FROM vowel_tests vt
JOIN subjects s ON s.id = vt.subject_id
WHERE s.account_owner_id = 'c0486446-db88-41e7-9e5c-0166b1c58b3b';

-- View the data
SELECT 
  s.name as subject_name,
  s.date_of_birth,
  COUNT(vt.id) as test_count
FROM subjects s
LEFT JOIN vowel_tests vt ON vt.subject_id = s.id
WHERE s.account_owner_id = 'c0486446-db88-41e7-9e5c-0166b1c58b3b'
GROUP BY s.id, s.name, s.date_of_birth
ORDER BY s.name;
