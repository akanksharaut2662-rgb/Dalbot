-- Schema matching scraped_pages.json structure.
-- Run: mysql -u CSCI5308_4_DEVINT_USER -p CSCI5308_4_DEVINT < database/create_tables.sql

-- Page metadata and main content (url, title, h1, summary, headings, content_for_matching)
CREATE TABLE IF NOT EXISTS WEBSITE_PAGE (
    page_id INT AUTO_INCREMENT PRIMARY KEY,
    url VARCHAR(2048) NOT NULL,
    page_title VARCHAR(512) NOT NULL,
    h1 VARCHAR(512) DEFAULT NULL,
    summary VARCHAR(1024) DEFAULT NULL,
    category VARCHAR(128) NOT NULL,
    last_scraped DATE NOT NULL,
    content_for_matching MEDIUMTEXT DEFAULT NULL,
    headings JSON DEFAULT NULL,
    UNIQUE KEY unique_url (url(191))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Scraped text for retrieval (raw/cleaned same as content_for_matching for compatibility)
CREATE TABLE IF NOT EXISTS SCRAPED_CONTENT (
    page_id INT PRIMARY KEY,
    raw_text MEDIUMTEXT NOT NULL,
    cleaned_text MEDIUMTEXT NOT NULL,
    CONSTRAINT fk_scraped_page FOREIGN KEY (page_id) REFERENCES WEBSITE_PAGE(page_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Links from each page (links[] in JSON: url, text)
CREATE TABLE IF NOT EXISTS PAGE_LINK (
    link_id INT AUTO_INCREMENT PRIMARY KEY,
    page_id INT NOT NULL,
    link_url VARCHAR(2048) NOT NULL,
    link_text VARCHAR(512) DEFAULT NULL,
    CONSTRAINT fk_link_page FOREIGN KEY (page_id) REFERENCES WEBSITE_PAGE(page_id) ON DELETE CASCADE,
    KEY idx_page_links (page_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Contacts from each page (emails and phone numbers)
CREATE TABLE IF NOT EXISTS PAGE_CONTACT (
    contact_id INT AUTO_INCREMENT PRIMARY KEY,
    page_id INT NOT NULL,
    contact_value VARCHAR(256) NOT NULL,
    CONSTRAINT fk_contact_page FOREIGN KEY (page_id) REFERENCES WEBSITE_PAGE(page_id) ON DELETE CASCADE,
    KEY idx_page_contacts (page_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
