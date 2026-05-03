-- 校园二手书智能流转平台 - 数据库初始化脚本
-- 创建数据库
CREATE DATABASE IF NOT EXISTS book_platform DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE book_platform;

-- 专业表
CREATE TABLE IF NOT EXISTS majors (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    code VARCHAR(20) NOT NULL UNIQUE,
    description TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_code (code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 年级表
CREATE TABLE IF NOT EXISTS grades (
    id INT AUTO_INCREMENT PRIMARY KEY,
    year INT NOT NULL UNIQUE,
    name VARCHAR(50) NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_year (year)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 用户表
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    openid VARCHAR(100) NOT NULL,
    unionid VARCHAR(100),
    nickname VARCHAR(100),
    avatar_url VARCHAR(500),
    phone VARCHAR(20),
    email VARCHAR(100),
    student_id VARCHAR(50),
    real_name VARCHAR(50),
    major_id INT,
    grade_id INT,
    balance DECIMAL(10, 2) DEFAULT 0.0,
    credit_score INT DEFAULT 100,
    is_verified BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    last_login_at DATETIME,
    PRIMARY KEY (id),
    UNIQUE KEY uk_openid (openid),
    UNIQUE KEY uk_unionid (unionid),
    UNIQUE KEY uk_student_id (student_id),
    INDEX idx_phone (phone),
    INDEX idx_major_id (major_id),
    INDEX idx_grade_id (grade_id),
    FOREIGN KEY (major_id) REFERENCES majors(id) ON DELETE SET NULL,
    FOREIGN KEY (grade_id) REFERENCES grades(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 课程表
CREATE TABLE IF NOT EXISTS courses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    code VARCHAR(50),
    major_id INT,
    grade_id INT,
    semester VARCHAR(50),
    credit DECIMAL(4, 1),
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_code (code),
    INDEX idx_major_id (major_id),
    INDEX idx_grade_id (grade_id),
    FOREIGN KEY (major_id) REFERENCES majors(id) ON DELETE SET NULL,
    FOREIGN KEY (grade_id) REFERENCES grades(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 书籍表
CREATE TABLE IF NOT EXISTS books (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    subtitle VARCHAR(200),
    author VARCHAR(200),
    publisher VARCHAR(200),
    publish_date VARCHAR(50),
    edition VARCHAR(100),
    isbn VARCHAR(20),
    original_price DECIMAL(10, 2),
    suggested_price DECIMAL(10, 2),
    rental_price DECIMAL(10, 2),
    `condition` ENUM('NEW', 'LIKE_NEW', 'GOOD', 'FAIR', 'POOR') DEFAULT 'GOOD',
    condition_description TEXT,
    cover_image VARCHAR(500),
    images JSON,
    category VARCHAR(100),
    tags JSON,
    description TEXT,
    owner_id INT NOT NULL,
    status ENUM('AVAILABLE', 'LENT', 'RESERVED', 'SOLD', 'REMOVED') DEFAULT 'AVAILABLE',
    view_count INT DEFAULT 0,
    favorite_count INT DEFAULT 0,
    can_sell BOOLEAN DEFAULT TRUE,
    can_rent BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    INDEX idx_title (title),
    INDEX idx_isbn (isbn),
    INDEX idx_owner_id (owner_id),
    INDEX idx_status (status),
    INDEX idx_category (category),
    INDEX idx_created_at (created_at),
    FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 课程书籍关联表
CREATE TABLE IF NOT EXISTS course_books (
    id INT AUTO_INCREMENT PRIMARY KEY,
    course_id INT NOT NULL,
    book_id INT NOT NULL,
    is_required BOOLEAN DEFAULT TRUE,
    priority INT DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_course_book (course_id, book_id),
    INDEX idx_course_id (course_id),
    INDEX idx_book_id (book_id),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 快递柜位置表
CREATE TABLE IF NOT EXISTS locker_locations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    building VARCHAR(200),
    floor VARCHAR(50),
    description TEXT,
    latitude DECIMAL(10, 7),
    longitude DECIMAL(10, 7),
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 快递柜表
CREATE TABLE IF NOT EXISTS lockers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    locker_no VARCHAR(50) NOT NULL,
    location_id INT,
    size VARCHAR(20) DEFAULT 'medium',
    status ENUM('AVAILABLE', 'OCCUPIED', 'MAINTENANCE', 'DISABLED') DEFAULT 'AVAILABLE',
    qr_code VARCHAR(500),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_locker_no (locker_no),
    INDEX idx_location_id (location_id),
    INDEX idx_status (status),
    FOREIGN KEY (location_id) REFERENCES locker_locations(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 交易表
CREATE TABLE IF NOT EXISTS transactions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    transaction_no VARCHAR(50) NOT NULL,
    type ENUM('SALE', 'RENTAL') NOT NULL,
    book_id INT NOT NULL,
    seller_id INT NOT NULL,
    buyer_id INT NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    deposit DECIMAL(10, 2) DEFAULT 0.0,
    rental_days INT,
    rental_start_date DATETIME,
    rental_end_date DATETIME,
    status ENUM('PENDING', 'CONFIRMED', 'PICKUP_READY', 'IN_TRANSIT', 'COMPLETED', 'CANCELLED', 'DISPUTED') DEFAULT 'PENDING',
    locker_usage_id INT,
    seller_confirm_at DATETIME,
    buyer_confirm_at DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    notes TEXT,
    PRIMARY KEY (id),
    UNIQUE KEY uk_transaction_no (transaction_no),
    INDEX idx_book_id (book_id),
    INDEX idx_seller_id (seller_id),
    INDEX idx_buyer_id (buyer_id),
    INDEX idx_status (status),
    INDEX idx_created_at (created_at),
    FOREIGN KEY (book_id) REFERENCES books(id),
    FOREIGN KEY (seller_id) REFERENCES users(id),
    FOREIGN KEY (buyer_id) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 快递柜使用记录表
CREATE TABLE IF NOT EXISTS locker_usages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usage_no VARCHAR(50) NOT NULL,
    locker_id INT NOT NULL,
    user_id INT,
    status ENUM('PENDING', 'IN_USE', 'COMPLETED', 'EXPIRED') DEFAULT 'PENDING',
    deposit_code VARCHAR(20),
    pickup_code VARCHAR(20),
    deposit_time DATETIME,
    pickup_time DATETIME,
    expire_time DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_usage_no (usage_no),
    INDEX idx_locker_id (locker_id),
    INDEX idx_user_id (user_id),
    INDEX idx_status (status),
    FOREIGN KEY (locker_id) REFERENCES lockers(id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 用户书籍历史记录表
CREATE TABLE IF NOT EXISTS user_book_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    book_id INT NOT NULL,
    interaction_type ENUM('VIEW', 'FAVORITE', 'RENT', 'BUY', 'SEARCH') NOT NULL,
    rating DECIMAL(3, 1),
    review TEXT,
    duration INT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    INDEX idx_user_id (user_id),
    INDEX idx_book_id (book_id),
    INDEX idx_interaction_type (interaction_type),
    INDEX idx_user_book_interaction (user_id, book_id, interaction_type),
    INDEX idx_created_at (created_at),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 书籍相似性表
CREATE TABLE IF NOT EXISTS book_similarities (
    id INT AUTO_INCREMENT PRIMARY KEY,
    book_id INT NOT NULL,
    similar_book_id INT NOT NULL,
    similarity_score DECIMAL(5, 4) NOT NULL,
    similarity_type VARCHAR(50),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_book_similarity (book_id, similar_book_id),
    INDEX idx_book_id (book_id),
    INDEX idx_similar_book_id (similar_book_id),
    INDEX idx_book_similarity_score (book_id, similarity_score),
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE,
    FOREIGN KEY (similar_book_id) REFERENCES books(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 插入初始专业数据
INSERT INTO majors (name, code, description) VALUES
('计算机科学与技术', 'CS', '计算机科学与技术专业'),
('软件工程', 'SE', '软件工程专业'),
('电子信息工程', 'EE', '电子信息工程专业'),
('机械工程', 'ME', '机械工程专业'),
('土木工程', 'CE', '土木工程专业');

-- 插入初始年级数据
INSERT INTO grades (year, name) VALUES
(2020, '2020级'),
(2021, '2021级'),
(2022, '2022级'),
(2023, '2023级'),
(2024, '2024级');

-- 插入初始课程数据
INSERT INTO courses (name, code, major_id, grade_id, semester, credit, description) VALUES
('数据结构', 'CS101', 1, 3, '2024-2025-1', 4.0, '数据结构基础课程'),
('算法设计与分析', 'CS102', 1, 3, '2024-2025-1', 3.0, '高级算法设计课程'),
('计算机网络', 'CS201', 1, 4, '2024-2025-1', 3.5, '计算机网络原理课程'),
('操作系统', 'CS202', 1, 4, '2024-2025-2', 4.0, '操作系统原理课程'),
('数据库原理', 'CS301', 1, 5, '2024-2025-1', 3.0, '数据库系统原理课程');

-- 插入快递柜位置数据
INSERT INTO locker_locations (name, building, floor, description, latitude, longitude) VALUES
('图书馆快递柜', '图书馆', '1楼大厅', '靠近图书馆正门', 39.9042, 116.4074),
('教学楼A快递柜', '教学楼A', '1楼', '靠近教学楼入口', 39.9045, 116.4078),
('宿舍楼1号楼快递柜', '宿舍楼1号楼', '1楼大厅', '男生宿舍楼', 39.9038, 116.4070);

-- 插入快递柜数据
INSERT INTO lockers (locker_no, location_id, size, status) VALUES
('LIB001', 1, 'medium', 'AVAILABLE'),
('LIB002', 1, 'medium', 'AVAILABLE'),
('LIB003', 1, 'medium', 'AVAILABLE'),
('LIB004', 1, 'medium', 'AVAILABLE'),
('LIB005', 1, 'large', 'AVAILABLE'),
('LIB006', 1, 'large', 'AVAILABLE'),
('TEA001', 2, 'medium', 'AVAILABLE'),
('TEA002', 2, 'medium', 'AVAILABLE'),
('TEA003', 2, 'medium', 'AVAILABLE'),
('DOR001', 3, 'medium', 'AVAILABLE'),
('DOR002', 3, 'medium', 'AVAILABLE'),
('DOR003', 3, 'medium', 'AVAILABLE');
