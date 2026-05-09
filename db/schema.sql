-- Таблица сотрудников
CREATE TABLE IF NOT EXISTS employees (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    role TEXT CHECK(role IN ('admin', 'operator', 'electrician', 'mechanic')),
    equipment_assigned TEXT,
    node_type_assigned TEXT
);

-- Таблица оборудования
CREATE TABLE IF NOT EXISTS equipment (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT
);

-- Таблица узлов оборудования
CREATE TABLE IF NOT EXISTS equipment_nodes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    equipment_id INTEGER,
    name TEXT NOT NULL,
    FOREIGN KEY (equipment_id) REFERENCES equipment(id)
);

-- Инструкции
CREATE TABLE IF NOT EXISTS instructions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    category TEXT CHECK(category IN ('Настройка оборудования', 'ТО узлов', 'Механика', 'Электрика')),
    equipment_id INTEGER,
    node_id INTEGER,
    file_path TEXT,
    keywords TEXT,
    FOREIGN KEY (equipment_id) REFERENCES equipment(id),
    FOREIGN KEY (node_id) REFERENCES equipment_nodes(id)
);

-- Графики ТО и настройки
CREATE TABLE IF NOT EXISTS maintenance_schedule (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT CHECK(type IN ('По графику', 'По наработке', 'Настройка')),
    equipment_id INTEGER,
    node_id INTEGER,
    scheduled_time DATETIME,
    responsible_id INTEGER,
    notification_hours_before INTEGER,
    FOREIGN KEY (equipment_id) REFERENCES equipment(id),
    FOREIGN KEY (node_id) REFERENCES equipment_nodes(id),
    FOREIGN KEY (responsible_id) REFERENCES employees(id)
);

-- Несоответствия и способы устранения
CREATE TABLE IF NOT EXISTS issues (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    node_id INTEGER,
    description TEXT,
    solution TEXT,
    FOREIGN KEY (node_id) REFERENCES equipment_nodes(id)
);

-- История событий
CREATE TABLE IF NOT EXISTS equipment_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    equipment_id INTEGER,
    node_id INTEGER,
    event_type TEXT,
    description TEXT,
    performed_by INTEGER,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (equipment_id) REFERENCES equipment(id),
    FOREIGN KEY (node_id) REFERENCES equipment_nodes(id),
    FOREIGN KEY (performed_by) REFERENCES employees(id)
);