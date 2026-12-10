-- Faculty Task 10. Object validation lives on aircraft.details.
CREATE INDEX IF NOT EXISTS aircraft_details_gin ON aircraft USING gin(details);
SELECT registration,details->>'service' AS service FROM aircraft WHERE details @> '{"service":"domestic"}';
-- Preview an updated document without changing a fleet record.
SELECT registration,jsonb_set(details,'{inspection}',to_jsonb('complete'::text),true) AS updated FROM aircraft;
-- Exercise an actual update in a transaction and restore the original value.
DO $$ BEGIN
 BEGIN UPDATE aircraft SET details=jsonb_set(details,'{inspection}','"complete"') WHERE id=(SELECT min(id) FROM aircraft);
 RAISE EXCEPTION USING ERRCODE='ZJ001'; EXCEPTION WHEN SQLSTATE 'ZJ001' THEN NULL; END;
END $$;
