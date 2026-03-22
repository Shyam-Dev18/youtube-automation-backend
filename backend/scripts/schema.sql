-- Supabase schema for videos table
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TABLE videos (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    drive_file_id VARCHAR(255) NOT NULL,
    title VARCHAR(255),
    description TEXT,
    tags TEXT[],
    status VARCHAR(50) DEFAULT 'pending_review',
    youtube_video_id VARCHAR(50),
    upload_started_at TIMESTAMP WITH TIME ZONE,
    upload_completed_at TIMESTAMP WITH TIME ZONE,
    last_error TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Index for querying by status
CREATE INDEX idx_videos_status ON videos(status);

-- Auto-update updated_at on every row change
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_videos_updated_at
    BEFORE UPDATE ON videos
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Migration for existing tables (run separately if table already exists):
-- ALTER TABLE videos ADD COLUMN IF NOT EXISTS youtube_video_id VARCHAR(50);
-- CREATE TRIGGER IF NOT EXISTS trigger_videos_updated_at ...
