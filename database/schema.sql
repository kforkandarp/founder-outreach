
-- Candidate profiles
CREATE TABLE IF NOT EXISTS user_profiles (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name TEXT NOT NULL,
    profile_data JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- Startup database
CREATE TABLE IF NOT EXISTS startups (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    domain TEXT NOT NULL UNIQUE,
    industry TEXT NOT NULL,
    location TEXT,
    description TEXT,
    details JSONB NOT NULL DEFAULT '{}',
    source_url TEXT NOT NULL,
    checked_at DATE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- Founder database
CREATE TABLE IF NOT EXISTS founders (
    id TEXT PRIMARY KEY,
    startup_id TEXT NOT NULL REFERENCES startups(id),
    name TEXT NOT NULL,
    role TEXT NOT NULL,
    background JSONB NOT NULL DEFAULT '{}',
    source_url TEXT NOT NULL,
    checked_at DATE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- Outreach history
CREATE TABLE IF NOT EXISTS outreach (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES user_profiles(id),
    founder_id TEXT NOT NULL REFERENCES founders(id),

    subject TEXT NOT NULL,
    body TEXT NOT NULL,
    match_evidence JSONB NOT NULL DEFAULT '{}',

    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (
            status IN (
                'draft',
                'approved',
                'test_sent',
                'failed'
            )
        ),

    actual_recipient TEXT,
    message_id TEXT,
    error_message TEXT,
    follow_up_notes TEXT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    sent_at TIMESTAMPTZ
);


-- Indexes for foreign key lookups
CREATE INDEX IF NOT EXISTS idx_founders_startup
    ON founders(startup_id);

CREATE INDEX IF NOT EXISTS idx_outreach_user
    ON outreach(user_id);

CREATE INDEX IF NOT EXISTS idx_outreach_founder
    ON outreach(founder_id);
