-- Schema v18: /juicio keeps who was held in contempt and what it cost, so the
-- whole ruling can be opened again after the first message.
--
-- Both columns describe the trial, which is generated text about its parties
-- already: nothing new about anybody is stored.

ALTER TABLE trials ADD COLUMN contempt_user_id INTEGER;
ALTER TABLE trials ADD COLUMN contempt_fine INTEGER NOT NULL DEFAULT 0;
