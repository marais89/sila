CREATE TABLE stock (
    lot_id text PRIMARY KEY,
    qty bigint NOT NULL CHECK (qty >= 0),
    version bigint NOT NULL CHECK (version >= 0)
);

CREATE TABLE quote (
    id text NOT NULL,
    version bigint NOT NULL CHECK (version > 0),
    buyer text NOT NULL,
    expires timestamptz NOT NULL,
    lines jsonb NOT NULL CHECK (
        jsonb_typeof(lines) = 'array' AND jsonb_array_length(lines) BETWEEN 1 AND 2
    ),
    PRIMARY KEY (id, version),
    UNIQUE (id, version, buyer, lines)
);

CREATE TABLE consent (
    quote_id text NOT NULL,
    version bigint NOT NULL,
    buyer text NOT NULL,
    lines jsonb NOT NULL,
    accepted timestamptz NOT NULL,
    PRIMARY KEY (quote_id, version, buyer),
    FOREIGN KEY (quote_id, version, buyer, lines)
        REFERENCES quote (id, version, buyer, lines)
);

CREATE FUNCTION valid_consent() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.accepted >= (SELECT expires FROM quote WHERE id = NEW.quote_id AND version = NEW.version) THEN
        RAISE EXCEPTION 'Expired proposal' USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END $$;

CREATE TRIGGER validate_consent BEFORE INSERT ON consent
FOR EACH ROW EXECUTE FUNCTION valid_consent();

CREATE TABLE execution (
    id text PRIMARY KEY,
    buyer text NOT NULL,
    request_key text NOT NULL,
    payload text NOT NULL,
    quote_id text NOT NULL,
    version bigint NOT NULL,
    UNIQUE (buyer, request_key),
    UNIQUE (quote_id, version),
    FOREIGN KEY (quote_id, version, buyer) REFERENCES consent
);

CREATE TABLE reservation (
    id text PRIMARY KEY,
    execution_id text NOT NULL REFERENCES execution,
    lot_id text NOT NULL REFERENCES stock,
    qty bigint NOT NULL CHECK (qty > 0),
    amount bigint NOT NULL CHECK (amount > 0),
    UNIQUE (execution_id, lot_id)
);

CREATE FUNCTION check_coverage() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    eid text;
    plan jsonb;
    reserved jsonb;
BEGIN
    IF TG_TABLE_NAME = 'execution' THEN
        eid := NEW.id;
    ELSE
        eid := NEW.execution_id;
    END IF;
    SELECT c.lines INTO plan FROM execution e JOIN consent c
        USING (quote_id, version, buyer) WHERE e.id = eid;
    IF plan IS NOT NULL THEN
        SELECT jsonb_agg(jsonb_build_object('lot',lot_id,'qty',qty,'amount',amount))
            INTO reserved FROM reservation WHERE execution_id = eid;
        IF reserved IS NULL OR NOT (reserved @> plan AND plan @> reserved)
            OR jsonb_array_length(plan) <> jsonb_array_length(reserved) THEN
            RAISE EXCEPTION 'Incomplete or inconsistent reservations' USING ERRCODE = '23514';
        END IF;
    END IF;
    RETURN NULL;
END $$;

CREATE CONSTRAINT TRIGGER execution_coverage AFTER INSERT ON execution
DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION check_coverage();
CREATE CONSTRAINT TRIGGER line_coverage AFTER INSERT ON reservation
DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION check_coverage();

CREATE TABLE outbox (
    execution_id text PRIMARY KEY REFERENCES execution,
    event text NOT NULL
);

CREATE TABLE transfer (
    id text PRIMARY KEY,
    debit text NOT NULL,
    credit text NOT NULL CHECK (credit <> debit),
    amount bigint NOT NULL CHECK (amount > 0),
    execution_id text REFERENCES execution
);

CREATE VIEW ledger AS
    SELECT id, debit AS account, -amount AS delta, execution_id FROM transfer
    UNION ALL
    SELECT id, credit, amount, execution_id FROM transfer;

CREATE FUNCTION immutable_record() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Append-only record' USING ERRCODE = '23514';
END $$;
CREATE TRIGGER immutable_quote BEFORE UPDATE OR DELETE ON quote
FOR EACH ROW EXECUTE FUNCTION immutable_record();
CREATE TRIGGER immutable_consent BEFORE UPDATE OR DELETE ON consent
FOR EACH ROW EXECUTE FUNCTION immutable_record();
CREATE TRIGGER immutable_execution BEFORE UPDATE OR DELETE ON execution
FOR EACH ROW EXECUTE FUNCTION immutable_record();
CREATE TRIGGER immutable_reservation BEFORE UPDATE OR DELETE ON reservation
FOR EACH ROW EXECUTE FUNCTION immutable_record();
CREATE TRIGGER immutable_transfer BEFORE UPDATE OR DELETE ON transfer
FOR EACH ROW EXECUTE FUNCTION immutable_record();
