-- ================================
-- URL REGISTRY
-- ================================
CREATE TABLE urls (
    url_id INT PRIMARY KEY AUTO_INCREMENT,
    url TEXT NOT NULL,
    content_type VARCHAR(20),   -- page / pdf / doc / other
    http_status INT,
    is_active BOOLEAN DEFAULT TRUE,
    discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_checked TIMESTAMP NULL
);

-- ================================
-- PAGES (CRAWLED HTML CONTENT)
-- ================================
CREATE TABLE pages (
    page_id INT PRIMARY KEY AUTO_INCREMENT,
    url_id INT UNIQUE,

    title TEXT,
    headings LONGTEXT,          -- stores headings list (JSON/text)
    main_content LONGTEXT,      -- main extracted content (paragraphs)
    links LONGTEXT,             -- internal/external links (JSON/text)

    raw_html LONGTEXT,
    cleaned_text LONGTEXT,

    last_scraped TIMESTAMP NULL,
    scrape_status VARCHAR(20),

    FOREIGN KEY (url_id) REFERENCES urls(url_id)
);

-- ================================
-- FILES (PDF, DOC, ETC)
-- ================================
CREATE TABLE files (
    file_id INT PRIMARY KEY AUTO_INCREMENT,
    url_id INT UNIQUE,
    file_name TEXT,
    file_type VARCHAR(20),
    file_size BIGINT,
    extracted_text LONGTEXT,
    last_processed TIMESTAMP NULL,
    process_status VARCHAR(20),
    FOREIGN KEY (url_id) REFERENCES urls(url_id)
);

-- ================================
-- AI CONTENT CHUNKS
-- ================================
CREATE TABLE content_chunks (
    chunk_id INT PRIMARY KEY AUTO_INCREMENT,
    source_type VARCHAR(10),   -- page / file
    source_id INT,             -- page_id or file_id
    chunk_text TEXT,
    chunk_index INT,
    token_count INT
);

-- ================================
-- SEARCH INDEX (NO VECTOR DB)
-- ================================
CREATE TABLE search_index (
    index_id INT PRIMARY KEY AUTO_INCREMENT,
    chunk_id INT,
    term VARCHAR(100),
    weight FLOAT,
    FOREIGN KEY (chunk_id) REFERENCES content_chunks(chunk_id)
);

-- ================================
-- CHAT SESSIONS
-- ================================
CREATE TABLE chat_sessions (
    session_id VARCHAR(100) PRIMARY KEY,
    user_type VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ================================
-- CHAT MESSAGES (USER + AI RESPONSES)
-- ================================
CREATE TABLE chat_messages (
    message_id INT PRIMARY KEY AUTO_INCREMENT,
    session_id VARCHAR(100),
    sender VARCHAR(10),   -- user / bot
    message TEXT,         -- stores BOTH user messages and AI responses
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES chat_sessions(session_id)
);