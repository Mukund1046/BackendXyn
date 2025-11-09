-- =====================================================
-- PARKINSON'S DISEASE DETECTION SYSTEM - DATABASE SCHEMA
-- =====================================================
-- Project: Unified Health App (Xyn.ai)
-- Database: Supabase PostgreSQL
-- Created: November 9, 2025
-- =====================================================

-- Enable UUID extension if not already enabled
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- =====================================================
-- TABLE: subjects
-- Description: Patient/family member profiles that users manage
-- =====================================================
CREATE TABLE IF NOT EXISTS subjects (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    account_owner_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    date_of_birth DATE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    CONSTRAINT subjects_name_check CHECK (char_length(name) >= 1 AND char_length(name) <= 200)
);

-- Index for faster lookups by owner
CREATE INDEX IF NOT EXISTS idx_subjects_owner ON subjects(account_owner_id);
CREATE INDEX IF NOT EXISTS idx_subjects_created_at ON subjects(created_at DESC);

-- Add comment
COMMENT ON TABLE subjects IS 'Patient/family member profiles managed by users';
COMMENT ON COLUMN subjects.account_owner_id IS 'References the Supabase auth.users table';

-- =====================================================
-- TABLE: health_conditions
-- Description: Health conditions/diagnoses for subjects
-- =====================================================
CREATE TABLE IF NOT EXISTS health_conditions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    subject_id UUID NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    condition_name TEXT NOT NULL,
    diagnosis_date DATE,
    severity TEXT CHECK (severity IN ('mild', 'moderate', 'severe')),
    notes TEXT,
    is_screening_record BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    CONSTRAINT health_conditions_name_check CHECK (char_length(condition_name) >= 1 AND char_length(condition_name) <= 200)
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_health_conditions_subject ON health_conditions(subject_id);
CREATE INDEX IF NOT EXISTS idx_health_conditions_created_at ON health_conditions(created_at DESC);

COMMENT ON TABLE health_conditions IS 'Health conditions and diagnoses for subjects';
COMMENT ON COLUMN health_conditions.is_screening_record IS 'True if this is a screening/test result rather than a formal diagnosis';

-- =====================================================
-- TABLE: parkinsons_vowel_tests
-- Description: Results from sustained vowel audio tests
-- =====================================================
CREATE TABLE IF NOT EXISTS parkinsons_vowel_tests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    subject_id UUID NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    condition_id UUID REFERENCES health_conditions(id) ON DELETE SET NULL,
    prediction_label TEXT NOT NULL,
    confidence_score FLOAT NOT NULL CHECK (confidence_score >= 0 AND confidence_score <= 1),
    probability_parkinsons FLOAT NOT NULL CHECK (probability_parkinsons >= 0 AND probability_parkinsons <= 1),
    vocal_features JSONB,
    audio_file_name TEXT,
    recorded_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_vowel_tests_subject ON parkinsons_vowel_tests(subject_id);
CREATE INDEX IF NOT EXISTS idx_vowel_tests_recorded_at ON parkinsons_vowel_tests(recorded_at DESC);
CREATE INDEX IF NOT EXISTS idx_vowel_tests_prediction ON parkinsons_vowel_tests(prediction_label);

COMMENT ON TABLE parkinsons_vowel_tests IS 'Sustained vowel audio test results for Parkinson''s detection';
COMMENT ON COLUMN parkinsons_vowel_tests.vocal_features IS 'JSON object containing 22 acoustic features (jitter, shimmer, HNR, etc.)';

-- =====================================================
-- TABLE: parkinsons_speech_tests
-- Description: Connected speech analysis test results
-- =====================================================
CREATE TABLE IF NOT EXISTS parkinsons_speech_tests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    subject_id UUID NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    condition_id UUID REFERENCES health_conditions(id) ON DELETE SET NULL,
    prediction_label TEXT NOT NULL,
    confidence_score FLOAT NOT NULL CHECK (confidence_score >= 0 AND confidence_score <= 1),
    probability_parkinsons FLOAT NOT NULL CHECK (probability_parkinsons >= 0 AND probability_parkinsons <= 1),
    features JSONB,
    audio_file_name TEXT,
    recorded_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_speech_tests_subject ON parkinsons_speech_tests(subject_id);
CREATE INDEX IF NOT EXISTS idx_speech_tests_recorded_at ON parkinsons_speech_tests(recorded_at DESC);
CREATE INDEX IF NOT EXISTS idx_speech_tests_prediction ON parkinsons_speech_tests(prediction_label);

COMMENT ON TABLE parkinsons_speech_tests IS 'Connected speech test results using Bi-directional LSTM model';
COMMENT ON COLUMN parkinsons_speech_tests.features IS 'JSON object containing speech analysis features';

-- =====================================================
-- TABLE: parkinsons_drawing_tests
-- Description: Spiral drawing analysis test results
-- =====================================================
CREATE TABLE IF NOT EXISTS parkinsons_drawing_tests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    subject_id UUID NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    condition_id UUID REFERENCES health_conditions(id) ON DELETE SET NULL,
    session_id UUID,
    prediction_label TEXT NOT NULL,
    drawing_analysis_score FLOAT NOT NULL CHECK (drawing_analysis_score >= 0 AND drawing_analysis_score <= 100),
    tremor_frequency_hz FLOAT,
    tremor_amplitude FLOAT,
    raw_sensor_data JSONB,
    recorded_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_drawing_tests_subject ON parkinsons_drawing_tests(subject_id);
CREATE INDEX IF NOT EXISTS idx_drawing_tests_recorded_at ON parkinsons_drawing_tests(recorded_at DESC);
CREATE INDEX IF NOT EXISTS idx_drawing_tests_session ON parkinsons_drawing_tests(session_id);

COMMENT ON TABLE parkinsons_drawing_tests IS 'Spiral drawing test results for tremor and motor control analysis';
COMMENT ON COLUMN parkinsons_drawing_tests.raw_sensor_data IS 'JSON array containing X, Y, Z, Pressure, TiltX, TiltY, Timestamp data';

-- =====================================================
-- TABLE: parkinsons_tapping_tests
-- Description: Finger tapping test results
-- =====================================================
CREATE TABLE IF NOT EXISTS parkinsons_tapping_tests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    subject_id UUID NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    condition_id UUID REFERENCES health_conditions(id) ON DELETE SET NULL,
    prediction_label TEXT NOT NULL,
    confidence_score FLOAT NOT NULL CHECK (confidence_score >= 0 AND confidence_score <= 1),
    tapping_speed_taps_sec FLOAT,
    tapping_rhythm_std_dev_s FLOAT,
    tap_count INTEGER CHECK (tap_count >= 0),
    duration_s FLOAT CHECK (duration_s >= 0),
    detailed_features JSONB,
    recorded_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_tapping_tests_subject ON parkinsons_tapping_tests(subject_id);
CREATE INDEX IF NOT EXISTS idx_tapping_tests_recorded_at ON parkinsons_tapping_tests(recorded_at DESC);
CREATE INDEX IF NOT EXISTS idx_tapping_tests_prediction ON parkinsons_tapping_tests(prediction_label);

COMMENT ON TABLE parkinsons_tapping_tests IS 'Finger tapping test results for bradykinesia assessment';
COMMENT ON COLUMN parkinsons_tapping_tests.detailed_features IS 'JSON object containing 13 engineered features (hold times, latency, flight times)';

-- =====================================================
-- ROW LEVEL SECURITY (RLS) POLICIES
-- =====================================================

-- Enable RLS on all tables
ALTER TABLE subjects ENABLE ROW LEVEL SECURITY;
ALTER TABLE health_conditions ENABLE ROW LEVEL SECURITY;
ALTER TABLE parkinsons_vowel_tests ENABLE ROW LEVEL SECURITY;
ALTER TABLE parkinsons_speech_tests ENABLE ROW LEVEL SECURITY;
ALTER TABLE parkinsons_drawing_tests ENABLE ROW LEVEL SECURITY;
ALTER TABLE parkinsons_tapping_tests ENABLE ROW LEVEL SECURITY;

-- =====================================================
-- SUBJECTS TABLE POLICIES
-- =====================================================

-- Policy: Users can view their own subjects
CREATE POLICY "Users can view own subjects"
    ON subjects
    FOR SELECT
    USING (auth.uid() = account_owner_id);

-- Policy: Users can insert their own subjects
CREATE POLICY "Users can insert own subjects"
    ON subjects
    FOR INSERT
    WITH CHECK (auth.uid() = account_owner_id);

-- Policy: Users can update their own subjects
CREATE POLICY "Users can update own subjects"
    ON subjects
    FOR UPDATE
    USING (auth.uid() = account_owner_id)
    WITH CHECK (auth.uid() = account_owner_id);

-- Policy: Users can delete their own subjects
CREATE POLICY "Users can delete own subjects"
    ON subjects
    FOR DELETE
    USING (auth.uid() = account_owner_id);

-- =====================================================
-- HEALTH CONDITIONS TABLE POLICIES
-- =====================================================

-- Policy: Users can view conditions for their subjects
CREATE POLICY "Users can view conditions for own subjects"
    ON health_conditions
    FOR SELECT
    USING (EXISTS (
        SELECT 1 FROM subjects 
        WHERE subjects.id = health_conditions.subject_id 
        AND subjects.account_owner_id = auth.uid()
    ));

-- Policy: Users can insert conditions for their subjects
CREATE POLICY "Users can insert conditions for own subjects"
    ON health_conditions
    FOR INSERT
    WITH CHECK (EXISTS (
        SELECT 1 FROM subjects 
        WHERE subjects.id = health_conditions.subject_id 
        AND subjects.account_owner_id = auth.uid()
    ));

-- Policy: Users can update conditions for their subjects
CREATE POLICY "Users can update conditions for own subjects"
    ON health_conditions
    FOR UPDATE
    USING (EXISTS (
        SELECT 1 FROM subjects 
        WHERE subjects.id = health_conditions.subject_id 
        AND subjects.account_owner_id = auth.uid()
    ));

-- Policy: Users can delete conditions for their subjects
CREATE POLICY "Users can delete conditions for own subjects"
    ON health_conditions
    FOR DELETE
    USING (EXISTS (
        SELECT 1 FROM subjects 
        WHERE subjects.id = health_conditions.subject_id 
        AND subjects.account_owner_id = auth.uid()
    ));

-- =====================================================
-- VOWEL TESTS TABLE POLICIES
-- =====================================================

CREATE POLICY "Users can view vowel tests for own subjects"
    ON parkinsons_vowel_tests
    FOR SELECT
    USING (EXISTS (
        SELECT 1 FROM subjects 
        WHERE subjects.id = parkinsons_vowel_tests.subject_id 
        AND subjects.account_owner_id = auth.uid()
    ));

CREATE POLICY "Users can insert vowel tests for own subjects"
    ON parkinsons_vowel_tests
    FOR INSERT
    WITH CHECK (EXISTS (
        SELECT 1 FROM subjects 
        WHERE subjects.id = parkinsons_vowel_tests.subject_id 
        AND subjects.account_owner_id = auth.uid()
    ));

-- =====================================================
-- SPEECH TESTS TABLE POLICIES
-- =====================================================

CREATE POLICY "Users can view speech tests for own subjects"
    ON parkinsons_speech_tests
    FOR SELECT
    USING (EXISTS (
        SELECT 1 FROM subjects 
        WHERE subjects.id = parkinsons_speech_tests.subject_id 
        AND subjects.account_owner_id = auth.uid()
    ));

CREATE POLICY "Users can insert speech tests for own subjects"
    ON parkinsons_speech_tests
    FOR INSERT
    WITH CHECK (EXISTS (
        SELECT 1 FROM subjects 
        WHERE subjects.id = parkinsons_speech_tests.subject_id 
        AND subjects.account_owner_id = auth.uid()
    ));

-- =====================================================
-- DRAWING TESTS TABLE POLICIES
-- =====================================================

CREATE POLICY "Users can view drawing tests for own subjects"
    ON parkinsons_drawing_tests
    FOR SELECT
    USING (EXISTS (
        SELECT 1 FROM subjects 
        WHERE subjects.id = parkinsons_drawing_tests.subject_id 
        AND subjects.account_owner_id = auth.uid()
    ));

CREATE POLICY "Users can insert drawing tests for own subjects"
    ON parkinsons_drawing_tests
    FOR INSERT
    WITH CHECK (EXISTS (
        SELECT 1 FROM subjects 
        WHERE subjects.id = parkinsons_drawing_tests.subject_id 
        AND subjects.account_owner_id = auth.uid()
    ));

-- =====================================================
-- TAPPING TESTS TABLE POLICIES
-- =====================================================

CREATE POLICY "Users can view tapping tests for own subjects"
    ON parkinsons_tapping_tests
    FOR SELECT
    USING (EXISTS (
        SELECT 1 FROM subjects 
        WHERE subjects.id = parkinsons_tapping_tests.subject_id 
        AND subjects.account_owner_id = auth.uid()
    ));

CREATE POLICY "Users can insert tapping tests for own subjects"
    ON parkinsons_tapping_tests
    FOR INSERT
    WITH CHECK (EXISTS (
        SELECT 1 FROM subjects 
        WHERE subjects.id = parkinsons_tapping_tests.subject_id 
        AND subjects.account_owner_id = auth.uid()
    ));

-- =====================================================
-- FUNCTIONS AND TRIGGERS
-- =====================================================

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Triggers for updated_at
CREATE TRIGGER update_subjects_updated_at
    BEFORE UPDATE ON subjects
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_health_conditions_updated_at
    BEFORE UPDATE ON health_conditions
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- =====================================================
-- TEST DATA INSERTION (Development User)
-- =====================================================
-- Insert a test user ID for development
-- This should match the hardcoded ID in backend: cd2508c0-69ff-4029-aef5-07741cfdaefa

-- Note: This INSERT will only work if the user doesn't exist in auth.users
-- In production, this will be handled by Supabase Auth (Google OAuth)

-- =====================================================
-- VIEWS FOR CONVENIENCE
-- =====================================================

-- View: All tests for a subject (unified view)
CREATE OR REPLACE VIEW subject_test_history AS
SELECT 
    s.id as subject_id,
    s.name as subject_name,
    'vowel' as test_type,
    vt.id as test_id,
    vt.prediction_label,
    vt.confidence_score,
    vt.recorded_at
FROM subjects s
LEFT JOIN parkinsons_vowel_tests vt ON s.id = vt.subject_id

UNION ALL

SELECT 
    s.id as subject_id,
    s.name as subject_name,
    'speech' as test_type,
    st.id as test_id,
    st.prediction_label,
    st.confidence_score,
    st.recorded_at
FROM subjects s
LEFT JOIN parkinsons_speech_tests st ON s.id = st.subject_id

UNION ALL

SELECT 
    s.id as subject_id,
    s.name as subject_name,
    'drawing' as test_type,
    dt.id as test_id,
    dt.prediction_label,
    dt.drawing_analysis_score / 100.0 as confidence_score,
    dt.recorded_at
FROM subjects s
LEFT JOIN parkinsons_drawing_tests dt ON s.id = dt.subject_id

UNION ALL

SELECT 
    s.id as subject_id,
    s.name as subject_name,
    'tapping' as test_type,
    tt.id as test_id,
    tt.prediction_label,
    tt.confidence_score,
    tt.recorded_at
FROM subjects s
LEFT JOIN parkinsons_tapping_tests tt ON s.id = tt.subject_id
ORDER BY recorded_at DESC;

COMMENT ON VIEW subject_test_history IS 'Unified view of all test types for easy querying';

-- =====================================================
-- GRANTS (For service role access)
-- =====================================================

-- Grant necessary permissions to authenticated users
GRANT USAGE ON SCHEMA public TO authenticated;
GRANT ALL ON ALL TABLES IN SCHEMA public TO authenticated;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO authenticated;

-- =====================================================
-- COMPLETION MESSAGE
-- =====================================================

DO $$
BEGIN
    RAISE NOTICE '======================================';
    RAISE NOTICE 'Schema creation completed successfully!';
    RAISE NOTICE '======================================';
    RAISE NOTICE 'Tables created:';
    RAISE NOTICE '  - subjects';
    RAISE NOTICE '  - health_conditions';
    RAISE NOTICE '  - vowel_tests';
    RAISE NOTICE '  - speech_tests';
    RAISE NOTICE '  - parkinsons_drawing_tests';
    RAISE NOTICE '  - parkinsons_tapping_tests';
    RAISE NOTICE '';
    RAISE NOTICE 'Row Level Security: ENABLED';
    RAISE NOTICE 'Views created: subject_test_history';
    RAISE NOTICE '';
    RAISE NOTICE 'Next steps:';
    RAISE NOTICE '  1. Verify tables in Supabase dashboard';
    RAISE NOTICE '  2. Test API endpoints';
    RAISE NOTICE '  3. Build frontend UI components';
    RAISE NOTICE '======================================';
END $$;
