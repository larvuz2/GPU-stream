-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- A library entry's status in one vocabulary (`moody/control/approval.py`):
-- `metadata.status` is `approved` (the project is built from it), `proposed`
-- (an option still open), or `rejected` (an option not chosen). The control
-- plane writes only these words from now on; this rewrites what entries kept
-- before in the words skills used then, as the control plane reads them
-- (`approval.SYNONYMS`, `approval.settled_metadata`):
--
-- - `selected`, `chosen`, `picked`, `locked`, and `kept` are `approved`;
--   `candidate` and `option` are `proposed`; the three words in any case or
--   with spaces round them are themselves.
-- - An entry with no status and `approved: true` is `approved`.
-- - Where an entry has both, the older `approved` flag follows the status.
--
-- A status that is none of these is left alone: it is another skill's. No
-- table changes shape, and running it twice changes nothing the second time.

update public.assets
set metadata = jsonb_set(
  metadata,
  '{status}',
  to_jsonb(
    case lower(btrim(metadata ->> 'status'))
      when 'selected' then 'approved'
      when 'chosen' then 'approved'
      when 'picked' then 'approved'
      when 'locked' then 'approved'
      when 'kept' then 'approved'
      when 'candidate' then 'proposed'
      when 'option' then 'proposed'
      else lower(btrim(metadata ->> 'status'))
    end
  )
)
where jsonb_typeof(metadata -> 'status') = 'string'
  and lower(btrim(metadata ->> 'status')) in
    ('approved', 'proposed', 'rejected', 'selected', 'chosen', 'picked', 'locked', 'kept', 'candidate', 'option')
  and metadata ->> 'status' not in ('approved', 'proposed', 'rejected');

update public.assets
set metadata = metadata || '{"status": "approved"}'::jsonb
where metadata -> 'approved' = 'true'::jsonb
  and not metadata ? 'status';

update public.assets
set metadata = jsonb_set(metadata, '{approved}', to_jsonb(metadata ->> 'status' = 'approved'))
where metadata ? 'approved'
  and metadata ->> 'status' in ('approved', 'proposed', 'rejected')
  and metadata -> 'approved' is distinct from to_jsonb(metadata ->> 'status' = 'approved');
