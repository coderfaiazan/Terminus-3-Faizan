CREATE TABLE queue (
    flight_id TEXT PRIMARY KEY,
    ac_class TEXT NOT NULL,
    offblock_min INTEGER NOT NULL,
    taxi_min INTEGER NOT NULL,
    fluid_need TEXT NOT NULL
);

INSERT INTO queue (flight_id, ac_class, offblock_min, taxi_min, fluid_need) VALUES
    ('KL9', 'WB', 28, 10, 'IV'),
    ('SK3', 'RJ', 30, 3, 'I'),
    ('EZY19', 'NB', 0, 7, 'IV'),
    ('IB60', 'NB', 62, 8, 'IV'),
    ('DL441', 'WB', 4, 10, 'I'),
    ('UA5', 'NB', 30, 4, 'I'),
    ('LH902', 'NB', 8, 8, 'IV'),
    ('QF2', 'WB', 41, 12, 'IV'),
    ('BA14', 'RJ', 18, 6, 'IV'),
    ('RY8', 'RJ', 66, 5, 'I'),
    ('AF77', 'NB', 21, 4, 'I'),
    ('TP7', 'RJ', 80, 4, 'IV');
