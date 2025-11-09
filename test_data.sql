-- =====================================================
-- TEST DATA FOR PARKINSON'S DETECTION SYSTEM
-- =====================================================
-- This script inserts test data to verify the schema works
-- =====================================================

-- Note: You need to create a test user in Supabase Auth first!
-- Go to Authentication → Users → Add User
-- Email: test@example.com
-- Password: Test123456!
-- Make sure to note the UUID generated (or use the hardcoded one below)

-- =====================================================
-- STEP 1: Verify test user exists
-- =====================================================
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM auth.users 
        WHERE id = 'c0486446-db88-41e7-9e5c-0166b1c58b3b'
    ) THEN
        RAISE NOTICE 'WARNING: Test user does not exist!';
        RAISE NOTICE 'Please create a user in Supabase Auth Dashboard:';
        RAISE NOTICE '  1. Go to Authentication → Users';
        RAISE NOTICE '  2. Click "Add user" → "Create new user"';
        RAISE NOTICE '  3. Email: test@example.com';
        RAISE NOTICE '  4. Password: Test123456!';
        RAISE NOTICE '  5. Check "Auto Confirm User"';
    ELSE
        RAISE NOTICE 'Test user found! Proceeding with test data insertion...';
    END IF;
END $$;

-- =====================================================
-- STEP 2: Insert test subjects
-- =====================================================

-- Subject 1: John Doe (Patient)
INSERT INTO subjects (id, account_owner_id, name, date_of_birth)
VALUES (
    '11111111-1111-1111-1111-111111111111',
    'cd2508c0-69ff-4029-aef5-07741cfdaefa',
    'John Doe',
    '1955-03-15'
)
ON CONFLICT (id) DO NOTHING;

-- Subject 2: Jane Smith (Family Member)
INSERT INTO subjects (id, account_owner_id, name, date_of_birth)
VALUES (
    '22222222-2222-2222-2222-222222222222',
    'cd2508c0-69ff-4029-aef5-07741cfdaefa',
    'Jane Smith',
    '1960-07-22'
)
ON CONFLICT (id) DO NOTHING;

-- Subject 3: Bob Johnson (Control)
INSERT INTO subjects (id, account_owner_id, name, date_of_birth)
VALUES (
    '33333333-3333-3333-3333-333333333333',
    'cd2508c0-69ff-4029-aef5-07741cfdaefa',
    'Bob Johnson',
    '1948-11-08'
)
ON CONFLICT (id) DO NOTHING;

-- =====================================================
-- STEP 3: Insert health conditions
-- =====================================================

-- Condition for John Doe
INSERT INTO health_conditions (id, subject_id, condition_name, diagnosis_date, severity)
VALUES (
    'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
    '11111111-1111-1111-1111-111111111111',
    'Parkinson''s Disease',
    '2023-06-15',
    'moderate'
)
ON CONFLICT (id) DO NOTHING;

-- Condition for Jane Smith
INSERT INTO health_conditions (id, subject_id, condition_name, diagnosis_date, severity)
VALUES (
    'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb',
    '22222222-2222-2222-2222-222222222222',
    'Essential Tremor',
    '2024-01-10',
    'mild'
)
ON CONFLICT (id) DO NOTHING;

-- =====================================================
-- STEP 4: Insert sample vowel test results
-- =====================================================

-- Test 1: John Doe - Positive detection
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
VALUES (
    'test1111-1111-1111-1111-111111111111',
    '11111111-1111-1111-1111-111111111111',
    'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
    'Parkinson''s Detected',
    0.87,
    0.87,
    '{"MDVP:Fo(Hz)": 154.228, "MDVP:Fhi(Hz)": 161.469, "MDVP:Flo(Hz)": 147.920, "MDVP:Jitter(%)": 0.00784, "HNR": 21.033, "RPDE": 0.414783, "DFA": 0.815285, "PPE": 0.266482}'::jsonb,
    'john_vowel_test_1.wav',
    NOW() - INTERVAL '5 days'
)
ON CONFLICT (id) DO NOTHING;

-- Test 2: John Doe - Another positive test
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
VALUES (
    'test2222-2222-2222-2222-222222222222',
    '11111111-1111-1111-1111-111111111111',
    'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
    'Parkinson''s Detected',
    0.82,
    0.82,
    '{"MDVP:Fo(Hz)": 156.340, "MDVP:Fhi(Hz)": 163.200, "MDVP:Flo(Hz)": 149.100, "MDVP:Jitter(%)": 0.00812, "HNR": 20.544, "RPDE": 0.423456, "DFA": 0.809123, "PPE": 0.278901}'::jsonb,
    'john_vowel_test_2.wav',
    NOW() - INTERVAL '2 days'
)
ON CONFLICT (id) DO NOTHING;

-- Test 3: Bob Johnson - Healthy result
INSERT INTO vowel_tests (
    id, 
    subject_id,
    prediction_label,
    confidence_score,
    probability_parkinsons,
    vocal_features,
    audio_file_name,
    recorded_at
)
VALUES (
    'test3333-3333-3333-3333-333333333333',
    '33333333-3333-3333-3333-333333333333',
    'Healthy',
    0.91,
    0.09,
    '{"MDVP:Fo(Hz)": 197.076, "MDVP:Fhi(Hz)": 206.896, "MDVP:Flo(Hz)": 192.055, "MDVP:Jitter(%)": 0.00289, "HNR": 28.199, "RPDE": 0.281517, "DFA": 0.655054, "PPE": 0.174351}'::jsonb,
    'bob_vowel_test_1.wav',
    NOW() - INTERVAL '1 day'
)
ON CONFLICT (id) DO NOTHING;

-- =====================================================
-- STEP 5: Insert sample speech test results
-- =====================================================

INSERT INTO speech_tests (
    id,
    subject_id,
    condition_id,
    prediction_label,
    confidence_score,
    probability_parkinsons,
    features,
    audio_file_name,
    recorded_at
)
VALUES (
    'speech11-1111-1111-1111-111111111111',
    '11111111-1111-1111-1111-111111111111',
    'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
    'Likely Parkinson''s Speech',
    0.73,
    0.73,
    '{"jitter_local": 0.00512, "shimmer_local": 0.0234, "f0_mean_hz": 152.4, "speech_rate_wps": 2.1, "pause_frequency": 0.45}'::jsonb,
    'john_speech_test_1.wav',
    NOW() - INTERVAL '3 days'
)
ON CONFLICT (id) DO NOTHING;

-- =====================================================
-- STEP 6: Insert sample tapping test results
-- =====================================================

INSERT INTO parkinsons_tapping_tests (
    id,
    subject_id,
    condition_id,
    prediction_label,
    confidence_score,
    tapping_speed_taps_sec,
    tapping_rhythm_std_dev_s,
    tap_count,
    duration_s,
    detailed_features,
    recorded_at
)
VALUES (
    'tapping1-1111-1111-1111-111111111111',
    '11111111-1111-1111-1111-111111111111',
    'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
    'Likely Parkinson''s',
    0.79,
    3.2,
    0.156,
    96,
    30.0,
    '{"mean_Hold_time": 145.2, "std_Hold_time": 23.4, "mean_Latency_time": 312.5, "std_Latency_time": 45.6, "mean_Flight_time": 167.3, "std_Flight_time": 34.2}'::jsonb,
    NOW() - INTERVAL '4 days'
)
ON CONFLICT (id) DO NOTHING;

-- =====================================================
-- STEP 7: Verify data insertion
-- =====================================================

DO $$
DECLARE
    subject_count INTEGER;
    condition_count INTEGER;
    vowel_test_count INTEGER;
    speech_test_count INTEGER;
    tapping_test_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO subject_count FROM subjects;
    SELECT COUNT(*) INTO condition_count FROM health_conditions;
    SELECT COUNT(*) INTO vowel_test_count FROM vowel_tests;
    SELECT COUNT(*) INTO speech_test_count FROM speech_tests;
    SELECT COUNT(*) INTO tapping_test_count FROM parkinsons_tapping_tests;
    
    RAISE NOTICE '========================================';
    RAISE NOTICE 'TEST DATA INSERTION COMPLETE!';
    RAISE NOTICE '========================================';
    RAISE NOTICE 'Subjects created: %', subject_count;
    RAISE NOTICE 'Health conditions: %', condition_count;
    RAISE NOTICE 'Vowel tests: %', vowel_test_count;
    RAISE NOTICE 'Speech tests: %', speech_test_count;
    RAISE NOTICE 'Tapping tests: %', tapping_test_count;
    RAISE NOTICE '========================================';
    RAISE NOTICE 'You can now test the API endpoints!';
    RAISE NOTICE 'Try: GET http://localhost:8000/api/subjects/me';
    RAISE NOTICE '========================================';
END $$;

-- =====================================================
-- STEP 8: Query to view all test data
-- =====================================================

-- View all subjects
SELECT 
    id,
    name,
    date_of_birth,
    created_at
FROM subjects
ORDER BY created_at DESC;

-- View unified test history
SELECT 
    subject_name,
    test_type,
    prediction_label,
    confidence_score,
    recorded_at
FROM subject_test_history
ORDER BY recorded_at DESC;
