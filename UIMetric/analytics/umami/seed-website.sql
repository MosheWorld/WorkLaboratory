\getenv website_id WEBSITE_ID

INSERT INTO website (website_id, name, domain, user_id, created_by)
SELECT :'website_id'::uuid, 'moshe-umami', 'localhost', user_id, user_id
FROM "user"
WHERE username = 'admin'
ON CONFLICT (website_id) DO NOTHING;

SELECT EXISTS (
    SELECT FROM website WHERE website_id = :'website_id'::uuid AND deleted_at IS NULL
) AS website_ready \gset
\if :website_ready
\else
    DO $$ BEGIN RAISE EXCEPTION 'Could not register the React app in Umami'; END $$;
\endif
