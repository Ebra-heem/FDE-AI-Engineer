CREATE TABLE IF NOT EXISTS return_requests (
    message_id   text PRIMARY KEY,
    order_id     text CHECK (order_id ~ '^SD-[0-9]{5}$'),
    product      text,
    quantity     integer CHECK (quantity BETWEEN 1 AND 100),
    action       text CHECK (action IN ('refund', 'exchange', 'repair')),
    reason       text NOT NULL CHECK (reason IN
                 ('damaged', 'wrong_item', 'not_as_described', 'changed_mind', 'other')),
    delivered_on date,
    quote        text NOT NULL,
    model        text NOT NULL,
    status       text NOT NULL DEFAULT 'waiting_for_staff',
    created_at   timestamptz NOT NULL DEFAULT now()
);
