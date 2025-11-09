-- SQL Migration for Parkinson's Test Tables
-- Run this in Supabase SQL Editor

-- Table for Speech Tests
CREATE TABLE IF NOT EXISTS public.speech_tests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    subject_id UUID NOT NULL REFERENCES public.subjects(id) ON DELETE CASCADE,
    condition_id UUID REFERENCES public.health_conditions(id) ON DELETE SET NULL,
    sentence TEXT NOT NULL,
    prediction_label TEXT NOT NULL,
    confidence_score FLOAT NOT NULL,
    probability_parkinsons FLOAT NOT NULL,
    metrics JSONB,
    audio_file_name TEXT,
    recorded_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Table for Drawing Tests
CREATE TABLE IF NOT EXISTS public.drawing_tests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    subject_id UUID NOT NULL REFERENCES public.subjects(id) ON DELETE CASCADE,
    condition_id UUID REFERENCES public.health_conditions(id) ON DELETE SET NULL,
    pattern TEXT NOT NULL,
    input_type TEXT NOT NULL,
    prediction_label TEXT NOT NULL,
    confidence_score FLOAT NOT NULL,
    probability_parkinsons FLOAT NOT NULL,
    features JSONB,
    recorded_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Table for Tapping Tests
CREATE TABLE IF NOT EXISTS public.tapping_tests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    subject_id UUID NOT NULL REFERENCES public.subjects(id) ON DELETE CASCADE,
    condition_id UUID REFERENCES public.health_conditions(id) ON DELETE SET NULL,
    hand TEXT NOT NULL,
    prediction_label TEXT NOT NULL,
    confidence_score FLOAT NOT NULL,
    probability_parkinsons FLOAT NOT NULL,
    features JSONB,
    metrics JSONB,
    tap_count INT NOT NULL,
    duration_ms FLOAT NOT NULL,
    recorded_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_speech_tests_subject_id ON public.speech_tests(subject_id);
CREATE INDEX IF NOT EXISTS idx_speech_tests_recorded_at ON public.speech_tests(recorded_at DESC);

CREATE INDEX IF NOT EXISTS idx_drawing_tests_subject_id ON public.drawing_tests(subject_id);
CREATE INDEX IF NOT EXISTS idx_drawing_tests_recorded_at ON public.drawing_tests(recorded_at DESC);

CREATE INDEX IF NOT EXISTS idx_tapping_tests_subject_id ON public.tapping_tests(subject_id);
CREATE INDEX IF NOT EXISTS idx_tapping_tests_recorded_at ON public.tapping_tests(recorded_at DESC);

-- Enable Row Level Security (RLS)
ALTER TABLE public.speech_tests ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.drawing_tests ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.tapping_tests ENABLE ROW LEVEL SECURITY;

-- Create RLS policies for speech_tests
CREATE POLICY "Users can view their own speech tests"
    ON public.speech_tests
    FOR SELECT
    USING (
        subject_id IN (
            SELECT id FROM public.subjects WHERE account_owner_id = auth.uid()::text
        )
    );

CREATE POLICY "Users can insert their own speech tests"
    ON public.speech_tests
    FOR INSERT
    WITH CHECK (
        subject_id IN (
            SELECT id FROM public.subjects WHERE account_owner_id = auth.uid()::text
        )
    );

-- Create RLS policies for drawing_tests
CREATE POLICY "Users can view their own drawing tests"
    ON public.drawing_tests
    FOR SELECT
    USING (
        subject_id IN (
            SELECT id FROM public.subjects WHERE account_owner_id = auth.uid()::text
        )
    );

CREATE POLICY "Users can insert their own drawing tests"
    ON public.drawing_tests
    FOR INSERT
    WITH CHECK (
        subject_id IN (
            SELECT id FROM public.subjects WHERE account_owner_id = auth.uid()::text
        )
    );

-- Create RLS policies for tapping_tests
CREATE POLICY "Users can view their own tapping tests"
    ON public.tapping_tests
    FOR SELECT
    USING (
        subject_id IN (
            SELECT id FROM public.subjects WHERE account_owner_id = auth.uid()::text
        )
    );

CREATE POLICY "Users can insert their own tapping tests"
    ON public.tapping_tests
    FOR INSERT
    WITH CHECK (
        subject_id IN (
            SELECT id FROM public.subjects WHERE account_owner_id = auth.uid()::text
        )
    );

-- Grant necessary permissions
GRANT SELECT, INSERT ON public.speech_tests TO authenticated;
GRANT SELECT, INSERT ON public.drawing_tests TO authenticated;
GRANT SELECT, INSERT ON public.tapping_tests TO authenticated;

-- Create a view for test history (optional - useful for dashboards)
CREATE OR REPLACE VIEW public.test_history AS
SELECT 
    'vowel' as test_type,
    id,
    subject_id,
    prediction_label,
    confidence_score,
    probability_parkinsons,
    recorded_at
FROM public.vowel_tests
UNION ALL
SELECT 
    'speech' as test_type,
    id,
    subject_id,
    prediction_label,
    confidence_score,
    probability_parkinsons,
    recorded_at
FROM public.speech_tests
UNION ALL
SELECT 
    'drawing' as test_type,
    id,
    subject_id,
    prediction_label,
    confidence_score,
    probability_parkinsons,
    recorded_at
FROM public.drawing_tests
UNION ALL
SELECT 
    'tapping' as test_type,
    id,
    subject_id,
    prediction_label,
    confidence_score,
    probability_parkinsons,
    recorded_at
FROM public.tapping_tests
ORDER BY recorded_at DESC;

-- Grant access to the view
GRANT SELECT ON public.test_history TO authenticated;
