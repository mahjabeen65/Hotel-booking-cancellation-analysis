-- ============================================================
-- Normalized schema for hotel_bookings.csv
-- 4 tables: customers, properties, bookings, reviews
-- ============================================================

CREATE TABLE customers (
    customer_id          INTEGER PRIMARY KEY,
    customer_name        VARCHAR(100) NOT NULL,
    customer_segment      VARCHAR(20)  NOT NULL CHECK (customer_segment IN ('Individual','Group','Corporate')),
    customer_signup_date  DATE         NOT NULL,
    customer_home_city    VARCHAR(50),
    customer_loyalty_tier VARCHAR(10)  NOT NULL DEFAULT 'None'
                           CHECK (customer_loyalty_tier IN ('None','Silver','Gold','Platinum'))
);

CREATE TABLE properties (
    property_id          INTEGER PRIMARY KEY,
    property_name         VARCHAR(100) NOT NULL,
    property_city          VARCHAR(50)  NOT NULL,
    property_star_rating   SMALLINT     NOT NULL CHECK (property_star_rating BETWEEN 1 AND 5),
    property_type          VARCHAR(20)  NOT NULL CHECK (property_type IN ('Budget','Mid-Range','Premium','Luxury')),
    property_total_rooms   INTEGER      NOT NULL CHECK (property_total_rooms > 0),
    -- Footnote 4: property_name repeats across cities with different ids.
    -- Never key on name alone -- enforce uniqueness on the (name, city) pair instead,
    -- and property_id remains the only safe grouping/join key.
    CONSTRAINT uq_property_name_city UNIQUE (property_name, property_city)
);

CREATE TABLE bookings (
    booking_id            INTEGER PRIMARY KEY,
    customer_id            INTEGER NOT NULL REFERENCES customers(customer_id),
    property_id            INTEGER NOT NULL REFERENCES properties(property_id),
    booking_date            DATE    NOT NULL,
    checkin_date            DATE    NOT NULL,
    checkout_date           DATE    NOT NULL,
    room_type               VARCHAR(20) NOT NULL,
    num_rooms               INTEGER NOT NULL CHECK (num_rooms > 0),          -- Footnote 3: num_rooms = 0 rows are errors
    nights                  INTEGER NOT NULL CHECK (nights > 0),
    booking_channel         VARCHAR(20) NOT NULL CHECK (booking_channel IN
                             ('Direct Website','OTA','Travel Agent','Corporate Portal')),
    adr                     DECIMAL(10,2) NOT NULL CHECK (adr >= 0),
    discount_amount         DECIMAL(10,2) NOT NULL DEFAULT 0 CHECK (discount_amount >= 0),
    coupon_code             VARCHAR(20),
    total_amount            DECIMAL(12,2) NOT NULL CHECK (total_amount >= 0),
    payment_method          VARCHAR(20) NOT NULL,
    booking_status          VARCHAR(15) NOT NULL CHECK (booking_status IN ('Completed','Cancelled','No-Show')),
    -- Footnote 1: checkout_date must be strictly after checkin_date
    CONSTRAINT chk_valid_stay CHECK (checkout_date > checkin_date)
    -- Footnote 2 (booking_date < customer.signup_date) is a cross-table check and
    -- is enforced at the application/ETL layer rather than here, since standard
    -- CHECK constraints cannot reference another table's columns.
);

CREATE TABLE reviews (
    review_id              INTEGER PRIMARY KEY,
    booking_id              INTEGER NOT NULL UNIQUE REFERENCES bookings(booking_id),
    review_rating            DECIMAL(3,1) NOT NULL,
    review_date               DATE NOT NULL,
    -- Footnote 6: rating scale is 1-5 for Individual/Group, 1-10 for Corporate.
    -- Store the raw value but record the scale, so all downstream consumers
    -- normalize before averaging across segments.
    rating_scale_max          SMALLINT NOT NULL CHECK (rating_scale_max IN (5,10)),
    CONSTRAINT chk_rating_in_range CHECK (review_rating BETWEEN 1 AND rating_scale_max)
    -- Footnote 5: reviews must never exist on Cancelled bookings. This is a
    -- cross-table rule (review.booking_id -> booking.booking_status != 'Cancelled')
    -- and is enforced via an application-layer trigger / ETL check, not a plain
    -- CHECK constraint, since it depends on another table's row.
);

-- Indexes that matter for the query patterns in Section 3 / the case study:
CREATE INDEX idx_bookings_property ON bookings(property_id);
CREATE INDEX idx_bookings_customer ON bookings(customer_id);
CREATE INDEX idx_bookings_checkin ON bookings(checkin_date);
CREATE INDEX idx_bookings_status ON bookings(booking_status);
-- Composite index supports the A1 case-study slice queries (city x month, channel x lead-time)
CREATE INDEX idx_bookings_status_checkin ON bookings(booking_status, checkin_date);
