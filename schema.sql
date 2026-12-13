CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
);


CREATE TABLE opportunities (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    deadline TEXT,
    deadline_time_zone TEXT,
    application_text TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
);


CREATE TABLE todos (
    id INTEGER PRIMARY KEY,
    opportunity_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    own_deadline TEXT,
    deadline_time_zone TEXT,
    done INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (opportunity_id) REFERENCES opportunities(id)
    ON DELETE CASCADE
);
