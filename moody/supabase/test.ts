/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the migrations, on a Postgres that runs in this process (PGlite).
 *
 * The migrations' functions are where credits move, sessions change state, and
 * a project's agent turn is claimed and released, so this applies every
 * migration in order to an empty database made to look like a Supabase project
 * (the `auth.users` table, the three roles a project has, and Storage's bucket
 * table) and calls every function: what a new profile gets, what is refused and
 * by which name, how a minute is charged and that a balance never goes below
 * zero, that a payment delivered twice is credited once, that a charge takes
 * the exact fraction of a credit it names and records it under its item with
 * its cost and project, never below zero and once per reference, that a
 * machine's minutes at a rate of a fraction of a credit are charged exactly,
 * that an item's margin is a percent between 0 and 100, that a chosen model is the
 * default's or the builder's, one each, and only the service writes it, that the operator's settings for the
 * agent are kept as versions the service may only add to, that an engine starts
 * only in its user's project and a seat-capped app stops at its seats, that a
 * project's agent has one workspace however often it asks, counted in a pool of
 * its own, charged its minutes under `compute` at the rate it was asked for, and
 * refused new to an account whose credits do not pay a minute of it, that a
 * project runs one turn at a time and a dead turn does not hold it, that a
 * message sent while a turn runs is queued under it and one the turn never
 * read starts the next turn, unless the person stopped the turn first, that the
 * agent's transcript is kept in the order written with a batch sent twice kept
 * once, that a turn's message keeps the card it locks in and the files it
 * attaches, as a queued message and the turn queued messages start keep theirs,
 * that an approval is answered once and "always" is remembered, that a
 * session asks for its person while the agent waits on them and is done when
 * a turn ends with nothing waiting, without moving the sidebar's order, that a
 * request to an engine in the person's browser is claimed once and answered
 * once per project, that an
 * account's limits of a turn are unset until it sets them and are never zero,
 * that an account has no name and has changed no setting until it does,
 * that a profile starts with no plan and no Stripe customer, two profiles
 * never share one, and a plan's credits are a reason the ledger takes,
 * that it has brought no Anthropic key of its own, and that the sealed key it
 * brings is out of the reach of a browser's keys, whose profile it is or not,
 * that a ChatGPT plan is connected once per account, refreshed under one lease of one token set at a time, and out
 * of a browser's reach like the key,
 * that an address is invited only by a row of the list, however it is
 * capitalized, and its account starts on the credits that row names,
 * that a call to a connected service is counted against its machine and its
 * account's day and refused past either, and that a thing an account made
 * there has that account as its owner, whoever records it later, that a voice an account made is named once in it,
 * outlives its project and its entry, and is left to be deleted at its service when the account is deleted,
 * that a project links at most eight repositories, none twice in any letter
 * case, the first kept as its one repository whichever column a writer sets,
 * that a shared game's link is one id of its shape that no two projects hold,
 * that an Unreal project's web build is a record in one of its states whose build ids never name a path,
 * that a social is its project's, one per webhook and network there is, and named, its server unnamed unless Discord
 * named it, and goes with its project, and that one connected before it was its project's moves to its account's most
 * recently updated project, or goes where the account has none, that a project holds one Instagram, TikTok,
 * YouTube, and X account each, through Upload-Post and with no credential, where a Discord social holds its webhook,
 * that a project has one Pipeboard user and connects each Meta Ads and Google Ads account once, apart from its
 * socials, both going with it, one it forgot staying as a mark without a name,
 * that a project's ads plan, log of changes, and readings keep to their bounds and go with it,
 * that a signed-out visitor's first reply is admitted under its caps per network and on the day's dollars and claimed
 * once, only by its secret and into its account's project, that the sign-up credits are granted once per inbox and to
 * a few inboxes a day per network, an invite's credits still winning, and every account from before keeping what it
 * has, that an account's acceptance of a license is kept once per version, of a license Moody asks for and a dated
 * version, which not even the service role changes or removes, while removing the account takes them with it, and
 * that the ready-made catalog is found by its words and their starts and listed by pack without them, its files in a
 * public bucket, that a guest reply and a project keep the video style chosen for them as a catalog id, that an
 * account's memory starts on and empty, its notes and skills held to their kinds, shapes, and sizes and to 200 notes
 * and 30 skills by the functions that write them, a change answering what it replaced, a note whose text the account
 * keeps answering that note rather than adding one, a project's outside-content mark kept once set, a note outliving
 * its project and both going with the account, that an account keeps one sign-up source, held to its bounds and going with
 * it, and that the keys a browser holds reach no row and no function, that work for a person who is away is claimed once
 * it is due, one at a time within their daily limit and the deployment's brake, and charged once, never past what it
 * held, with its message, or not at all, that a scheduled slot is claimed once into a turn whose message is not the
 * person's, its social posted to once, and a repeating task paused after three failures, and that a channel's growth
 * claims its readings and its day's run once, holds a run to its plan's posts and credits, marks its message as not the
 * person's, and goes with its project. Two writes of one account
 * at once are not run here (PGlite has one connection); the profile's row lock the functions take is what holds the caps
 * there. The migrations also
 * apply to a database with no Storage at all, as the first did, moving to the
 * GitHub App drops the OAuth App's grants a database already held, and moving
 * to the agent's loop keeps a project's events while its replayed conversation
 * goes, and moving to several repositories keeps a project's one as its list.
 * `npm test` runs it; it exits non-zero on a failure.
 * @module
 */
import { PGlite, types } from '@electric-sql/pglite';
import fs from 'node:fs';

const MIGRATIONS = new URL('./migrations/', import.meta.url);
/** Every migration's file name, in the order Supabase applies them. */
const names = fs.readdirSync(MIGRATIONS).filter((name) => name.endsWith('.sql')).sort();
/** Every migration's SQL, in that order. */
const migrations = names.map((name) => fs.readFileSync(new URL(name, MIGRATIONS), 'utf8'));

/**
 * Where a migration stands in the order, by the name after its timestamp.
 * @param name The migration's name, as `github_app`.
 * @returns Its index in `migrations`.
 * @throws Where no migration has the name: a check of an upgrade would otherwise test nothing.
 */
const migration = (name: string): number => {
  const index = names.findIndex((file) => file.endsWith(`_${name}.sql`));
  if (index < 0) throw new Error(`no migration is named ${name}`);
  return index;
};

/** A row as a query returns it. */
type Row = Record<string, unknown>;

// What a Supabase project has before any migration of ours runs: the service role past row-level security, and every
// table a migration makes granted to the three roles, which a migration revokes where it keeps a role out.
const SUPABASE = `
  create schema auth;
  create table auth.users (id uuid primary key, email text);
  create role anon; create role authenticated; create role service_role bypassrls;
  alter default privileges in schema public grant all on tables to anon, authenticated, service_role;
`;
/**
 * A database in this process that reads a `numeric` as a number, as the Data API's JSON does.
 * @returns The empty database.
 */
const database = (): PGlite => new PGlite({ parsers: { [types.NUMERIC]: Number } });
const db = database();
await db.exec(SUPABASE);
await db.exec("create schema storage; create table storage.buckets (id text primary key, name text not null, public boolean default false)");
for (const sql of migrations) await db.exec(sql);

let failures = 0;

/**
 * Records one check and prints it.
 * @param name What is being held.
 * @param ok Whether it held.
 * @param got What was there instead, printed when it did not.
 */
const check = (name: string, ok: boolean, got?: unknown): void => {
  if (!ok) failures += 1;
  console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${ok ? '' : ` -> ${JSON.stringify(got)}`}`);
};

/**
 * The first row of a query.
 * @param sql The statement.
 * @param params Its parameters.
 * @returns The row, which a statement that returns none leaves empty.
 */
const one = async (sql: string, params: unknown[] = []): Promise<Row> =>
  (await db.query<Row>(sql, params)).rows[0] ?? {};

/**
 * Runs a statement that is expected to be refused.
 * @param sql The statement.
 * @param params Its parameters.
 * @returns The refusal's message, or `null` where the statement went through.
 */
const refused = async (sql: string, params: unknown[] = []): Promise<string | null> => {
  try {
    await db.query(sql, params);
    return null;
  } catch (error) {
    return error instanceof Error ? error.message : String(error);
  }
};

const A = "00000000-0000-0000-0000-00000000000a", B = "00000000-0000-0000-0000-00000000000b", C = "00000000-0000-0000-0000-00000000000c";
await db.exec(`insert into auth.users values ('${A}','a@x.test'),('${B}','b@x.test'),('${C}','c@x.test')`);

let p = await one("select * from moody_ensure_profile($1,$2,$3)", [A, "a@x.test", 60]);
check("a new profile gets its sign-up credits and no cap on its machines", p.credits === 60 && p.max_sessions === null, p);
p = await one("select * from moody_ensure_profile($1,$2,$3)", [A, "a@x.test", 60]);
check("asking again grants nothing more", p.credits === 60, p);
check("one ledger row for the sign-up", (await one("select count(*)::int n from credit_ledger where user_id=$1", [A])).n === 1);
check("a profile has set no limit of a turn, which is the deployment's default", p.turn_budget_usd === null && p.turn_limit === null, p);
await db.exec(`update profiles set turn_budget_usd = 40.5, turn_limit = 350 where id='${A}'`);
p = await one("select * from moody_ensure_profile($1,$2,$3)", [A, "a@x.test", 60]);
check("its own limits come back with it", Number(p.turn_budget_usd) === 40.5 && p.turn_limit === 350, p);
check("a limit is never zero or less", /check/.test(await refused(`update profiles set turn_budget_usd = 0 where id='${A}'`) ?? "")
  && /check/.test(await refused(`update profiles set turn_limit = -1 where id='${A}'`) ?? ""));
await db.exec(`update profiles set turn_budget_usd = null, turn_limit = null where id='${A}'`);
check("a profile has no name and has changed no setting", p.name === "" && JSON.stringify(p.settings) === "{}", p);
await db.exec(`update profiles set name = 'Mara', settings = '{"video_hyperframes": true}' where id='${A}'`);
p = await one("select * from moody_ensure_profile($1,$2,$3)", [A, "a@x.test", 60]);
check("what it changed comes back with it", p.name === "Mara" && JSON.stringify(p.settings) === '{"video_hyperframes":true}', p);
check("settings are an object", /check/.test(await refused(`update profiles set settings = '[]' where id='${A}'`) ?? ""));
check("a profile starts without its own Anthropic key", p.anthropic_key_encrypted === null && p.anthropic_key_hint === null, p);
await db.exec(`update profiles set name = '', settings = '{}' where id='${A}'`);
check("a profile starts with no plan and no Stripe customer",
  p.plan === null && p.plan_status === null && p.plan_renews_at === null && p.plan_ends === false
    && p.stripe_customer === null && p.stripe_subscription === null, p);
await db.exec(`update profiles set stripe_customer = 'cus_1', plan = 'plus', plan_status = 'active' where id='${A}'`);
p = await one("select * from moody_ensure_profile($1,$2,$3)", [A, "a@x.test", 60]);
check("its plan comes back with it", p.plan === "plus" && p.plan_status === "active" && p.stripe_customer === "cus_1", p);
check("a plan's credits go in the ledger as a plan's",
  (await refused("select moody_add_credits($1,0,'plan','in_check')", [A])) === null);
await db.exec(`update profiles set stripe_customer = null, plan = null, plan_status = null where id='${A}'; delete from credit_ledger where reference = 'in_check'`);

const D = "00000000-0000-0000-0000-00000000000d";
await db.exec(`insert into auth.users values ('${D}','Dee@X.test'); insert into invites (email, credits) values ('dee@x.test', 300), ('b@x.test', null)`);
check("an address is invited by a row of the list and by nothing else",
  (await one("select moody_invited($1,$2) ok", [A, "a@x.test"])).ok === false && (await one("select moody_invited($1,$2) ok", [B, "b@x.test"])).ok === true);
check("however the person's sign-in capitalizes it", (await one("select moody_invited($1,$2) ok", [D, "Dee@X.test"])).ok === true);
check("the list keeps an address in lowercase", /check/.test(await refused("insert into invites (email) values ('Mixed@x.test')") ?? ""));
p = await one("select * from moody_ensure_profile($1,$2,$3)", [D, "Dee@X.test", 60]);
check("an invite's credits are what its account starts with",
  p.credits === 300 && (await one("select delta from credit_ledger where user_id=$1 and reason='signup'", [D])).delta === 300, p);
await db.exec("update invites set credits = 900 where email='dee@x.test'");
p = await one("select * from moody_ensure_profile($1,$2,$3)", [D, "Dee@X.test", 60]);
check("and changing the invite later moves no balance", p.credits === 300, p);
check("an API key names no address, so its account is invited by its profile's",
  (await one("select moody_invited($1,'') ok", [D])).ok === true && (await one("select moody_invited($1,'') ok", [A])).ok === false);
p = await one("select * from moody_ensure_profile($1,$2,$3)", [B, "b@x.test", 60]);
check("an invite that names no credits starts its account on the sign-up credits", p.credits === 60, p);
await one("select * from moody_ensure_profile($1,$2,$3)", [C, "c@x.test", 0]);
await db.exec(`update profiles set stripe_customer = 'cus_b' where id='${B}'`);
check("two profiles cannot share a Stripe customer",
  /duplicate key|unique/.test(await refused(`update profiles set stripe_customer = 'cus_b' where id='${C}'`) ?? ""));
await db.exec(`update profiles set stripe_customer = null where id='${B}'`);

check("no credits, no session", (await refused("select * from moody_request_session($1,'blender','cpu','auto',1,2)", [C])) === "insufficient_credits");
check("no profile, no session", (await refused("select * from moody_request_session($1,'blender','cpu','auto',1,2)", ["00000000-0000-0000-0000-0000000000ff"])) === "no_profile");

const s1 = await one("select * from moody_request_session($1,'blender','cpu','auto',1,1)", [A]);
check("the first session starts, and says when it was claimed", s1.status === "starting" && s1.claimed_at !== null, s1);
// What follows counts on A's one session, so the second machine and the refusals are rolled back
await db.exec("begin");
const beside = await one("select * from moody_request_session($1,'blender','cpu','auto',1,5)", [A]);
check("a second machine of the same user starts beside the first", beside.user_id === A && beside.id !== s1.id, beside);
await db.exec(`update profiles set credits = 2 where id='${A}'; savepoint short`);
check("but not past a first minute of every machine open",
  (await refused("select * from moody_request_session($1,'blender','cpu','auto',1,5)", [A])) === "credits_committed");
await db.exec(`rollback to savepoint short; update profiles set credits = 60, max_sessions = 2 where id='${A}'; savepoint capped`);
check("nor past a cap an operator put on the account",
  (await refused("select * from moody_request_session($1,'blender','cpu','auto',1,5)", [A])) === "session_limit");
await db.exec("rollback");
const s2 = await one("select * from moody_request_session($1,'blender','t4','eu',3,1)", [B]);
check("past capacity, another user's session queues unclaimed", s2.status === "queued" && s2.claimed_at === null, s2);
check("its queue position is 1", (await one("select moody_queue_position($1) n", [s2.id])).n === 1);
check("a session that is not queued has no position", (await one("select moody_queue_position($1) n", [s1.id])).n === 0);
check("nothing is claimed while capacity is full", (await db.query("select * from moody_claim_queued(1)")).rows.length === 0);

const started = await one("select * from moody_session_started($1,'sb-1')", [s1.id]);
check("a started session runs", started.status === "running" && started.sandbox_id === "sb-1" && started.charged_until !== null, started);
check("starting it twice changes nothing", (await one("select * from moody_session_started($1,'sb-2')", [s1.id])).id === null);

check("under a minute, nothing is charged", (await one("select moody_charge_session($1,false) n", [s1.id])).n === 60);
await db.exec(`update sessions set charged_until = now() - interval '3 minutes 30 seconds' where id='${s1.id}'`);
check("three whole minutes are charged", (await one("select moody_charge_session($1,false) n", [s1.id])).n === 57);
check("charging again at once charges nothing", (await one("select moody_charge_session($1,false) n", [s1.id])).n === 57);
const ended = await one("select * from moody_end_session($1,'idle',false)", [s1.id]);
check("ending charges the minute in progress", ended.status === "ended" && ended.credits_used === 4 && ended.end_reason === "idle", ended);
check("the user has 56 left", (await one("select credits from profiles where id=$1", [A])).credits === 56);
check("ending twice changes nothing", (await one("select * from moody_end_session($1,'again',false)", [s1.id])).end_reason === "idle");
check("a machine's minutes are in the ledger as compute", (await one("select sum(delta)::int n from credit_ledger where user_id=$1 and reason='compute'", [A])).n === -4);

const claimed = (await db.query<Row>("select * from moody_claim_queued(1)")).rows;
const first = claimed[0] ?? {};
check("room again: the queued session is claimed", claimed.length === 1 && first.id === s2.id && first.status === "starting" && first.claimed_at !== null, claimed);
const failed = await one("select * from moody_end_session($1,'start_failed',true)", [s2.id]);
check("a session that never ran fails uncharged", failed.status === "failed" && failed.credits_used === 0, failed);

// A user who runs out: charged to zero and no further.
await db.exec(`update profiles set credits = 5 where id='${B}'`);
const s3 = await one("select * from moody_request_session($1,'blender','t4','auto',3,5)", [B]);
await one("select * from moody_session_started($1,'sb-3')", [s3.id]);
await db.exec(`update sessions set charged_until = now() - interval '10 minutes' where id='${s3.id}'`);
check("charged to zero, never below", (await one("select moody_charge_session($1,false) n", [s3.id])).n === 0);
check("only what was there was taken", (await one("select credits_used from sessions where id=$1", [s3.id])).credits_used === 5);
await one("select * from moody_end_session($1,'out_of_credits',false)", [s3.id]);

check("a purchase adds credits", (await one("select moody_add_credits($1,1000,'purchase','cs_1') n", [B])).n === 1000);
check("the same payment again adds nothing", (await one("select moody_add_credits($1,1000,'purchase','cs_1') n", [B])).n === 1000);

await db.exec(`insert into api_keys (user_id,name,prefix,key_hash) values ('${A}','laptop','moody_ab','h1'),('${A}','old','moody_cd','h2')`);
await db.exec(`update api_keys set revoked_at = now() where key_hash='h2'`);
check("a key names its user", (await one("select moody_use_api_key('h1') u")).u === A);
check("and is marked used", (await one("select last_used_at from api_keys where key_hash='h1'")).last_used_at !== null);
check("a revoked key names nobody", (await one("select moody_use_api_key('h2') u")).u === null);
check("an unknown key names nobody", (await one("select moody_use_api_key('nope') u")).u === null);

// Projects, and the engines started in them.
const pa = await one(`insert into projects (user_id,name,discipline,format,library_sections) values ($1,'Mara','media','Film & TV','["Characters"]') returning *`, [A]);
const pb = await one("insert into projects (user_id,name,discipline) values ($1,'Other','music') returning *", [B]);
check("a project starts with an empty plan and no turn", JSON.stringify(pa.plan) === "[]" && pa.turn_id === null && pa.pinned === false, pa);
check("an engine in another user's project is refused", (await refused("select * from moody_request_session($1,'filmcraft','cpu','auto',1,5,$2)", [A, pb.id])) === "no_project");
const e1 = await one("select * from moody_request_session($1,'filmcraft','cpu','auto',1,5,$2)", [A, pa.id]);
check("an engine in the user's own project records it", e1.project_id === pa.id && e1.status === "starting", e1);
await one("select * from moody_end_session($1,'stopped',false)", [e1.id]);

// What a thing cost plus its margin, charged in fractions of a credit; rolled back, so B keeps its balance.
await db.exec("begin");
const charge = "select moody_charge($1,$2,$3,$4,$5,$6) n";
check("a charge takes the exact fraction of a credit it names", (await one(charge, [B, 12.3456, "images", 0.088183, pb.id, null])).n === 987.654);
const charged = await one("select delta, reason, cost_usd, project_id from credit_ledger where user_id=$1 and reason='images'", [B]);
check("and writes its debit with its item, its cost, and its project",
  charged.delta === -12.346 && charged.cost_usd === 0.088183 && charged.project_id === pb.id, charged);
check("a charge whose reference is new is taken", (await one(charge, [B, 2.5, "agent", 0.02, pb.id, "turn-1"])).n === 985.154);
check("and one whose reference is in the ledger takes nothing", (await one(charge, [B, 2.5, "agent", 0.02, pb.id, "turn-1"])).n === 985.154
  && (await one("select count(*)::int n from credit_ledger where reference='turn-1'")).n === 1);
check("a charge of nothing takes nothing and writes nothing", (await one(charge, [B, 0, "agent", 0, null, null])).n === 985.154
  && (await one("select count(*)::int n from credit_ledger where user_id=$1 and reason='agent'", [B])).n === 1);
const fractional = await one("select * from moody_request_session($1,'blender','cpu','auto',0.8167,5)", [B]);
await one("select * from moody_session_started($1,'sb-f')", [fractional.id]);
await db.exec(`update sessions set charged_until = now() - interval '3 minutes 10 seconds' where id='${fractional.id}'`);
check("a machine's minutes at a fractional rate are charged exactly", (await one("select moody_charge_session($1,false) n", [fractional.id])).n === 982.704
  && (await one("select credits_used from sessions where id=$1", [fractional.id])).credits_used === 2.45);
await one("select * from moody_end_session($1,'stopped',true)", [fractional.id]);
check("a charge past the balance takes the balance and no more", (await one(charge, [B, 5000, "videos", 40, null, null])).n === 0
  && (await one("select delta from credit_ledger where user_id=$1 and reason='videos'", [B])).delta === -982.704);
check("and with nothing left, a charge takes nothing", (await one(charge, [B, 1, "sound", 0.0077, null, null])).n === 0);
await db.exec("rollback");
check("an item's margin is a percent between 0 and 100",
  /check/.test(await refused("insert into margins (item, percent) values ('images', 100.5)") ?? "")
  && /check/.test(await refused("insert into margins (item, percent) values ('images', -1)") ?? "")
  && (await refused("insert into margins (item, percent) values ('images', 0), ('videos', 100)")) === null);
await db.exec("delete from margins");
check("a chosen model is the default's or the builder's, one each, and names a model",
  /check/.test(await refused("insert into agent_models (role, model) values ('light', 'claude-opus-5-6')") ?? "")
  && /check/.test(await refused("insert into agent_models (role, model) values ('default', '')") ?? "")
  && (await refused("insert into agent_models (role, model) values ('default', 'claude-opus-5-6'), ('balanced', 'claude-sonnet-5-6')")) === null
  && /duplicate/.test(await refused("insert into agent_models (role, model) values ('default', 'claude-opus-5-5')") ?? ""));
check("the operator's settings for the agent are an object, each save a version of its own",
  /check/.test(await refused("insert into agent_controls (controls) values ('[]')") ?? "")
  && /check/.test(await refused("insert into agent_controls (controls, note) values ('{}', repeat('x', 201))") ?? "")
  && (await refused(`insert into agent_controls (controls, note) values ('{"dials": {"effort": "max"}}', 'Think harder'), ('{}', '')`)) === null
  && (await one("select count(distinct id)::int n from agent_controls")).n === 2);
await db.exec("set role service_role");
check("and even the service cannot change or delete a saved version",
  /permission denied/.test(await refused("update agent_controls set note = 'x'") ?? "")
  && /permission denied/.test(await refused("delete from agent_controls") ?? "")
  && (await refused("insert into agent_controls (controls) values ('{}')")) === null);
await db.exec("reset role");

// An app licensed per seat: no more open at once than its seats, across users.
const n1 = await one("select * from moody_request_session($1,'nuke','cpu','auto',1,5,null,1)", [A]);
check("a seat-capped app takes its seat", n1.status === "starting", n1);
check("past its seats the next is refused, whoever asks", (await refused("select * from moody_request_session($1,'nuke','cpu','auto',1,5,null,1)", [B])) === "no_seats");
const other = await one("select * from moody_request_session($1,'blender','cpu','auto',1,5,null,null)", [B]);
check("another app is not held by those seats", other.status === "starting", other);
await one("select * from moody_end_session($1,'stopped',false)", [n1.id]);
await one("select * from moody_end_session($1,'stopped',false)", [other.id]);
check("a freed seat can be taken again", (await refused("select * from moody_request_session($1,'nuke','cpu','auto',1,5,null,1)", [B])) === null);
await db.exec("update sessions set status = 'ended' where status in ('queued','starting','running')");

// The agent's workspace: one per project, a pool of its own, and charged at the rate it is asked for.
const W1 = "00000000-0000-0000-0000-0000000000e1", W2 = "00000000-0000-0000-0000-0000000000e2";
const wc = await one("insert into projects (user_id,name,discipline) values ($1,'Work','media') returning *", [C]);
const ask = "select * from moody_request_session($1,'workspace','cpu','auto',0,$2,$3,null,$4,$5)";
const w1 = await one(ask, [C, 1, wc.id, 2, W1]);
check("a workspace at no rate starts for an account with no credits, under the id its asker named", w1.status === "starting" && w1.id === W1 && w1.credits_per_minute === 0, w1);
const again = await one(ask, [C, 1, wc.id, 2, W2]);
check("asking again for the project's workspace is given the same one", again.id === W1 && (await one("select count(*)::int n from sessions where project_id=$1", [wc.id])).n === 1, again);
check("a second open workspace of a project is refused whoever writes it",
  /duplicate key/.test(await refused(`insert into sessions (user_id,app,tier,status,credits_per_minute,project_id) values ('${C}','workspace','cpu','queued',0,'${wc.id}')`) ?? ""));
check("a workspace belongs to a project", (await refused("select * from moody_request_session($1,'workspace','cpu','auto',0,5,null,null,2)", [C])) === "no_project");
const app1 = await one("select * from moody_request_session($1,'blender','cpu','auto',1,1)", [A]);
check("an app's machine starts beside a workspace at an apps' capacity of one", app1.status === "starting", app1);
const wd = await one("insert into projects (user_id,name,discipline) values ($1,'Work 2','media') returning *", [C]);
const w2 = await one(ask, [C, 1, wd.id, 2, null]);
check("and a workspace past the workspaces' capacity queues, whatever the apps run", w2.status === "queued" && w2.id !== W1, w2);
check("its queue position counts the workspaces waiting alone", (await one("select moody_queue_position($1) n", [w2.id])).n === 1);
const we = await one("insert into projects (user_id,name,discipline) values ($1,'Work 3','media') returning *", [C]);
check("an account has no more workspaces open than its seats", (await refused(ask, [C, 1, we.id, 2, null])) === "account_seats");
await db.exec(`update profiles set max_sessions = 1 where id='${A}'`);
const wa = await one("insert into projects (user_id,name,discipline) values ($1,'Mine','media') returning *", [A]);
const w3 = await one(ask, [A, 5, wa.id, 2, null]);
check("an operator's cap on an account's machines leaves its workspaces out", w3.status === "starting", w3);
check("and its workspaces leave that cap to its machines",
  (await refused("select * from moody_request_session($1,'blender','cpu','auto',1,5)", [A])) === "session_limit");
await db.exec(`update profiles set max_sessions = null where id='${A}'`);
await one("select * from moody_end_session($1,'idle',false)", [w3.id]);
await one("select * from moody_session_started($1,'sb-w1')", [W1]);
await db.exec(`update sessions set charged_until = now() - interval '10 minutes' where id='${W1}'`);
check("a workspace's minutes at no rate cost nothing", (await one("select moody_charge_session($1,false) n", [W1])).n === 0
  && (await one("select credits_used from sessions where id=$1", [W1])).credits_used === 0);
const queuedApp = await one("select * from moody_request_session($1,'blender','cpu','auto',1,1)", [B]);
check("past the apps' capacity an app's machine queues", queuedApp.status === "queued", queuedApp);
check("a claim that names no workspaces' capacity leaves a waiting workspace queued",
  (await db.query<Row>("select * from moody_claim_queued(5)")).rows.every((row) => row.app !== "workspace"));
await one("select * from moody_end_session($1,'idle',false)", [W1]);
const freed = (await db.query<Row>("select * from moody_claim_queued(0,1)")).rows;
check("a place freed in the workspaces' pool goes to the workspace waiting, not to an app",
  freed.length === 1 && freed[0]?.id === w2.id && freed[0]?.status === "starting", freed);
await db.exec("update sessions set status = 'ended' where status in ('queued','starting','running')");
const wr = await one("insert into projects (user_id,name,discipline) values ($1,'Rated','media') returning *", [C]);
const rated = "select * from moody_request_session($1,'workspace','cpu','auto',0.5,5,$2)";
await db.exec(`update profiles set credits = 0.4 where id='${C}'`);
check("a workspace at a rate is refused new where the credits do not pay a minute of it",
  (await refused(rated, [C, wr.id])) === "insufficient_credits");
await db.exec(`update profiles set credits = 10 where id='${C}'`);
const w4 = await one(rated, [C, wr.id]);
await one("select * from moody_session_started($1,'sb-w4')", [w4.id]);
await db.exec(`update sessions set charged_until = now() - interval '4 minutes 30 seconds' where id='${w4.id}'`);
check("a workspace at a rate is charged its minutes under compute",
  (await one("select moody_charge_session($1,false) n", [w4.id])).n === 8
  && (await one("select sum(delta)::float n from credit_ledger where user_id=$1 and reason='compute'", [C])).n === -2, w4);
await db.exec(`update profiles set credits = 0 where id='${C}'`);
check("and the project's open workspace is still answered with at a balance of nothing", (await one(rated, [C, wr.id])).id === w4.id);
await db.exec("update sessions set status = 'ended' where status in ('queued','starting','running')");

// The connector relay: each call counted against its machine and its account's day, and what an account made kept its own.
const reserve = "select moody_connector_reserve($1,$2,$3,$4,$5,$6,$7) r";
const first_call = (await one(reserve, [A, "fal", s1.id, 1, null, 3, null])).r as Row;
check("a call within the limits is allowed and counted on its machine and its account's day",
  first_call.allowed === true && first_call.calls === 1 && first_call.day_calls === 1, first_call);
const over = (await one(reserve, [A, "fal", s1.id, 1, null, 3, null])).r as Row;
check("a machine's call past its limit is refused and not counted", over.allowed === false && over.calls === 1 && over.day_calls === 1, over);
const agents = (await one(reserve, [A, "fal", null, 1, null, 3, null])).r as Row;
check("the agent's own call counts against the day alone", agents.allowed === true && agents.calls === 0 && agents.day_calls === 2, agents);
await one(reserve, [A, "fal", null, 1, null, 3, null]);
check("the day's limit holds for the agent too", ((await one(reserve, [A, "fal", null, 1, null, 3, null])).r as Row).allowed === false);
check("another account's day is its own", ((await one(reserve, [B, "fal", null, 1, null, 3, null])).r as Row).day_calls === 1);
await one("select moody_connector_spent($1,'treg',$2,18000)", [A, s1.id]);
await one("select moody_connector_spent($1,'treg',$2,-500)", [A, s1.id]);
const spent = (await one("select moody_connector_totals($1,'treg',$2) r", [A, s1.id])).r as Row;
check("a cost is added to the machine and the day, a refund counts as nothing, and reading counts no call",
  spent.spend_micro === 18000 && spent.day_spend_micro === 18000 && spent.calls === 0, spent);
check("a machine that spent its limit is refused", ((await one(reserve, [A, "treg", s1.id, 10, 18000, 10, null])).r as Row).allowed === false
  && ((await one(reserve, [A, "treg", s1.id, 10, 18001, 10, null])).r as Row).allowed === true);
check("the first account to record a thing made keeps it", (await one("select moody_connector_own('elevenlabs','v-1',$1,$2,'voice') o", [A, pa.id])).o === A
  && (await one("select moody_connector_own('elevenlabs','v-1',$1,null,'voice') o", [B])).o === A);
const owners = (await db.query<Row>("select * from moody_connector_owners('elevenlabs', array['v-1','premade'])")).rows;
check("only the things an account made have an owner", owners.length === 1 && owners[0]?.resource_id === "v-1" && owners[0]?.user_id === A, owners);

// A person's own voice: named once per account, kept past its project and its entry, and orphaned with its account.
const V = "00000000-0000-0000-0000-0000000000f5";
await db.exec(`insert into auth.users values ('${V}','v@x.test')`);
await one("select * from moody_ensure_profile($1,$2,$3)", [V, "v@x.test", 0]);
const pv = await one("insert into projects (user_id,name,discipline) values ($1,'Narrated','media') returning *", [V]);
const voiceEntry = await one("insert into assets (project_id,section,name,tag) values ($1,'Voices','Vee','@vee-voice') returning *", [pv.id]);
await one("select moody_connector_own('treg','fish-v',$1,$2,'voice') o", [V, pv.id]);
await db.exec(`update connector_resources set name = 'Vee', asset_id = '${voiceEntry.id}' where resource_id = 'fish-v'`);
await one("select moody_connector_own('treg','fish-w',$1,$2,'voice') o", [V, pv.id]);
check("an account names one voice by a name, whatever its case",
  /duplicate key/.test(await refused("update connector_resources set name = 'VEE' where resource_id = 'fish-w'") ?? ""));
check("another account may give its voice the same name",
  (await refused("update connector_resources set name = 'Vee' where connector = 'elevenlabs' and resource_id = 'v-1'")) === null);
await db.query("delete from projects where id = $1", [pv.id]);
const keptVoice = await one("select project_id, asset_id, name from connector_resources where resource_id = 'fish-v'");
check("deleting the project keeps the voice and its name, without its entry",
  keptVoice.project_id === null && keptVoice.asset_id === null && keptVoice.name === "Vee", keptVoice);
await db.exec(`delete from auth.users where id = '${V}'`);
const orphans = (await db.query<Row>("select connector, resource_id, kind from connector_orphans order by resource_id")).rows;
check("deleting the account leaves its voices to be deleted at their service, and nothing else",
  orphans.length === 2 && orphans[0]?.resource_id === "fish-v" && orphans[1]?.resource_id === "fish-w" && orphans[0]?.connector === "treg"
  && (await one("select count(*)::int n from connector_resources where user_id = $1", [V])).n === 0, orphans);
const orphanOwners = (await db.query<Row>("select * from moody_connector_owners('treg', array['fish-v'])")).rows;
check("a voice waiting to be deleted at its service is no account's to use, rather than anyone's",
  orphanOwners.length === 1 && orphanOwners[0]?.user_id === "00000000-0000-0000-0000-000000000000", orphanOwners);

// One agent turn at a time per project.
/**
 * The events of one turn, in order.
 * @param turn The turn's ID.
 * @returns Each event's kind and data.
 */
const turnEvents = async (turn: unknown): Promise<Row[]> =>
  (await db.query<Row>("select kind, data from project_events where turn_id=$1 order by id", [turn])).rows;
const t1 = (await one("select moody_begin_turn($1,$2,'hello',120) t", [pa.id, A])).t;
const opening = (await turnEvents(t1))[0] ?? {};
check("a turn starts with its message as its first event", opening.kind === "user_message" && (opening.data as Row).text === "hello", opening);
check("a second turn while one is alive is refused", (await refused("select moody_begin_turn($1,$2,'again',120)", [pa.id, A])) === "turn_running");
check("another user cannot start a turn on the project", (await refused("select moody_begin_turn($1,$2,'mine',120)", [pa.id, B])) === "no_project");
check("the running turn is alive", (await one("select moody_turn_alive($1,$2) ok", [pa.id, t1])).ok === true);
check("another user cannot stop it", (await one("select moody_stop_turn($1,$2,120) ok", [pa.id, B])).ok === false);
check("its user can", (await one("select moody_stop_turn($1,$2,120) ok", [pa.id, A])).ok === true);
check("a turn asked to stop is told so at its heartbeat", (await one("select moody_turn_alive($1,$2) ok", [pa.id, t1])).ok === false);
check("ending it frees the project", (await one("select moody_end_turn($1,$2) ok", [pa.id, t1])).ok === true
  && (await one("select turn_id from projects where id=$1", [pa.id])).turn_id === null);
check("ending it again writes nothing", (await one("select moody_end_turn($1,$2) ok", [pa.id, t1])).ok === false
  && (await turnEvents(t1)).map((e) => e.kind).join() === "user_message,turn_end");
const t2 = (await one("select moody_begin_turn($1,$2,'second',120) t", [pa.id, A])).t;
await db.exec(`update projects set turn_seen_at = now() - interval '10 minutes' where id='${pa.id}'`);
const t3 = (await one("select moody_begin_turn($1,$2,'third',120) t", [pa.id, A])).t;
check("a turn whose worker died is closed by the next message", t3 !== t2 && (await turnEvents(t2)).map((e) => e.kind).join() === "user_message,error,turn_end");
check("and is no longer alive", (await one("select moody_turn_alive($1,$2) ok", [pa.id, t2])).ok === false);
await db.exec(`update projects set turn_seen_at = now() - interval '10 minutes' where id='${pa.id}'`);
check("stopping a dead turn ends it at once", (await one("select moody_stop_turn($1,$2,120) ok", [pa.id, A])).ok === true
  && (await one("select turn_id from projects where id=$1", [pa.id])).turn_id === null
  && (await turnEvents(t3)).map((e) => e.kind).join() === "user_message,turn_end");
check("with no turn running there is nothing to stop", (await one("select moody_stop_turn($1,$2,120) ok", [pa.id, A])).ok === false);
const t4 = (await one("select moody_begin_turn($1,$2,'this one',120,$3) t", [pa.id, A, { ui_id: "card-1", value: { pick: 2 } }])).t;
const locked = ((await turnEvents(t4))[0] ?? {}).data as Row;
check("a turn's message keeps the card it locks in", locked.text === "this one" && JSON.stringify(locked.ui) === '{"ui_id":"card-1","value":{"pick":2}}', locked);
check("every kind of event the agent writes is taken", (await refused(
  `insert into project_events (project_id,turn_id,kind) select '${pa.id}','${String(t4)}',kind from unnest(array[
    'thinking','screen','preview','agent','ui','usage','message_read','artifact','game','unreal_handover','memory']) kind`)) === null);
check("a kind nothing writes is refused", /project_events_kind_check/.test(await refused(
  `insert into project_events (project_id,turn_id,kind) values ('${pa.id}','${String(t4)}','note')`) ?? ""));

// An approval: answered once, whoever is first, and "always" is remembered for its tool.
await db.exec(`insert into project_events (project_id,turn_id,kind,data) values
  ('${pa.id}','${String(t4)}','approval','{"approval_id":"ap-1","tool":"engine_start","agent_id":"sub-1"}'),
  ('${pa.id}','${String(t4)}','approval','{"approval_id":"ap-2","tool":"generate_video"}')`);
check("a project starts with nothing approved for good", JSON.stringify((await one("select permissions from projects where id=$1", [pa.id])).permissions) === "{}");
check("an approval the project does not have is refused", (await refused("select moody_resolve_approval($1,'nope','once')", [pa.id])) === "no_approval"
  && (await refused("select moody_resolve_approval($1,'ap-1','once')", [pb.id])) === "no_approval");
check("an answer is recorded", (await one("select moody_resolve_approval($1,'ap-1','once') d", [pa.id])).d === "once");
check("a second answer changes nothing and is told the first", (await one("select moody_resolve_approval($1,'ap-1','always') d", [pa.id])).d === "once"
  && JSON.stringify((await one("select permissions from projects where id=$1", [pa.id])).permissions) === "{}");
const answered = (await turnEvents(t4)).filter((e) => e.kind === "approval_result").map((e) => e.data as Row);
check("as one event, in the turn that asked, marked as its subagent's", answered.length === 1
  && answered[0]?.approval_id === "ap-1" && answered[0]?.decision === "once" && answered[0]?.agent_id === "sub-1", answered);
check("always is kept for the tool", (await one("select moody_resolve_approval($1,'ap-2','always') d", [pa.id])).d === "always"
  && JSON.stringify((await one("select permissions from projects where id=$1", [pa.id])).permissions) === '{"generate_video":"always"}');
check("permissions are an object", /check/.test(await refused(`update projects set permissions='[]' where id='${pa.id}'`) ?? ""));

// Which sessions need the person: kept by the log's trigger, with the sidebar's order left alone.
const pn = await one(`insert into projects (user_id,name,discipline) values ($1,'Nudge','media') returning *`, [A]);
/**
 * What a project asks of its person now, and when it last changed.
 * @returns The project's `attention` and `updated_at`.
 */
const attention = async (): Promise<Row> => one("select attention, updated_at from projects where id=$1", [pn.id]);
check("a new project asks nothing of its person", (await attention()).attention === null);
const tn = (await one("select moody_begin_turn($1,$2,'make it',120) t", [pn.id, A])).t;
const opened = await attention();
await db.exec(`insert into project_events (project_id,turn_id,kind,data) values ('${pn.id}','${String(tn)}','ui','{"ui_id":"c1","waits":false}')`);
check("a card that does not wait asks nothing", (await attention()).attention === null);
await db.exec(`insert into project_events (project_id,turn_id,kind,data) values ('${pn.id}','${String(tn)}','ask','{"question":"Day or night?","options":[]}')`);
await one("select moody_end_turn($1,$2)", [pn.id, tn]);
const asked = await attention();
check("a question waits on the person through the turn's end, and the order of the list is left alone",
  asked.attention === "input" && String(asked.updated_at) === String(opened.updated_at), asked);
const tm = (await one("select moody_begin_turn($1,$2,'night',120) t", [pn.id, A])).t;
check("their answer clears it", (await attention()).attention === null);
await db.exec(`insert into project_events (project_id,turn_id,kind,data) values ('${pn.id}','${String(tm)}','approval','{"approval_id":"ap-n","tool":"engine_start"}')`);
check("an approval waits on them", (await attention()).attention === "input");
await one("select moody_resolve_approval($1,'ap-n','once')", [pn.id]);
check("until it is answered", (await attention()).attention === null);
await db.exec(`insert into project_events (project_id,turn_id,kind,data) values ('${pn.id}','${String(tm)}','ui','{"ui_id":"c2","waits":true}')`);
check("a card that waits waits on them", (await attention()).attention === "input");
await one("select moody_end_turn($1,$2)", [pn.id, tm]);
check("a card that waits outlives its turn", (await attention()).attention === "input");
const ts = (await one("select moody_begin_turn($1,$2,'go on',120) t", [pn.id, A])).t;
await db.exec(`insert into project_events (project_id,turn_id,kind,data) values ('${pn.id}','${String(ts)}','approval','{"approval_id":"ap-s","tool":"engine_start"}')`);
await one("select moody_end_turn($1,$2)", [pn.id, ts]);
check("an approval left open when its turn ends asks nothing more, and the turn is done, unseen",
  (await attention()).attention === "done");
check("attention is input, done, or nothing", /check/.test(await refused(`update projects set attention='later' where id='${pn.id}'`) ?? ""));

// An engine in the person's browser: a request is claimed once and answered once, whichever page is first.
/**
 * Writes one event of a request to a page.
 * @param project The project whose log it goes to.
 * @param kind The event's kind.
 * @param data The event's data, as JSON.
 * @returns The refusal's message, or `null` where the event was taken.
 */
const browserEvent = (project: unknown, kind: string, data: Row): Promise<string | null> =>
  refused("insert into project_events (project_id,turn_id,kind,data) values ($1,$2,$3,$4)", [project, t4, kind, data]);
check("the events of an engine in the browser are taken",
  (await browserEvent(pa.id, "browser_request", { request: "r-1", app: "filmcraft", op: "call", method: "project.inspect", params: {} })) === null
  && (await browserEvent(pa.id, "browser_request", { request: "r-2", app: "filmcraft", op: "open" })) === null
  && (await browserEvent(pa.id, "browser_state", { app: "filmcraft", state: "ready" })) === null
  && (await browserEvent(pa.id, "browser_state", { app: "filmcraft", state: "closed" })) === null);
check("the first page to claim a request holds it", (await browserEvent(pa.id, "browser_claim", { request: "r-1", client: "tab-1" })) === null);
check("a second claim of it is refused, the same page's too",
  /project_events_browser_claim/.test(await browserEvent(pa.id, "browser_claim", { request: "r-1", client: "tab-2" }) ?? "")
  && /project_events_browser_claim/.test(await browserEvent(pa.id, "browser_claim", { request: "r-1", client: "tab-1" }) ?? ""));
check("another request, and another project's request of the same id, are claimed on their own",
  (await browserEvent(pa.id, "browser_claim", { request: "r-2", client: "tab-2" })) === null
  && (await browserEvent(pb.id, "browser_claim", { request: "r-1", client: "tab-9" })) === null);
check("a request is answered once", (await browserEvent(pa.id, "browser_result", { request: "r-1", ok: true, result: { result: {} } })) === null
  && /project_events_browser_result/.test(await browserEvent(pa.id, "browser_result", { request: "r-1", ok: false, error: "late" }) ?? ""));
check("and its claim and its answer are two events, not one in the other's way",
  (await one("select count(*)::int n from project_events where project_id=$1 and data->>'request'='r-1'", [pa.id])).n === 3);
await one("select moody_end_turn($1,$2)", [pa.id, t4]);

// A message sent while a turn runs: queued under it, and what the turn never read starts the next turn.
/**
 * Sends the person's message to the first project as the control plane does.
 * @param text The message.
 * @param priority How soon it is to be read while a turn runs.
 * @param attachments The library entries it attaches, by ID, or none.
 * @returns What the function answered: the turn, and whether the message was queued under it.
 */
const send = async (text: string, priority = "next", attachments: string[] | null = null): Promise<Row> =>
  (await one("select moody_send_message($1,$2,$3,120,null,$4,$5) s", [pa.id, A, text, priority, attachments])).s as Row;
/**
 * The IDs of a turn's messages, in order.
 * @param turn The turn's ID.
 * @returns Each `user_message` event's ID.
 */
const messageIds = async (turn: unknown): Promise<number[]> =>
  (await db.query<Row>("select id::int id from project_events where turn_id=$1 and kind='user_message' order by id", [turn])).rows
    .map((row) => Number(row.id));
/**
 * Records that a turn's worker handed a message to the model.
 * @param turn The turn that read it.
 * @param id The message's event.
 */
const read = async (turn: unknown, id: number | undefined): Promise<void> => {
  await db.query("insert into project_events (project_id,turn_id,kind,data) values ($1,$2,'message_read',$3)", [pa.id, turn, { event_id: id }]);
};
const begun = await send("make a film");
const t5 = begun.turn_id;
check("a message with no turn running starts one", begun.queued === false
  && (await turnEvents(t5)).map((e) => e.kind).join() === "user_message", begun);
const queuedNext = await send("make it blue"), queuedNow = await send("no, red", "now");
check("one sent while it runs is queued under it", queuedNext.queued === true && queuedNext.turn_id === t5
  && queuedNow.queued === true && queuedNow.turn_id === t5, [queuedNext, queuedNow]);
const sent = (await turnEvents(t5)).map((e) => e.data as Row);
check("marked queued, with how soon it is to be read", JSON.stringify(sent.slice(1)) === JSON.stringify([
  { text: "make it blue", queued: true, priority: "next" }, { text: "no, red", queued: true, priority: "now" }]), sent);
check("a card is not locked in while a turn runs", (await refused("select moody_send_message($1,$2,'x',120,$3)",
  [pa.id, A, { ui_id: "card-1", value: 1 }])) === "turn_running");
check("another user's message is neither queued nor starts a turn",
  (await refused("select moody_send_message($1,$2,'x',120)", [pa.id, B])) === "no_project");
const [, blue, red] = await messageIds(t5);
await read(t5, blue);
const t6 = (await one("select moody_next_turn($1,$2) t", [pa.id, t5])).t;
const handed = ((await turnEvents(t6))[0] ?? {}).data as Row;
check("a turn that ends with a message it never read starts the next turn", typeof t6 === "string" && t6 !== t5
  && (await turnEvents(t5)).at(-1)?.kind === "turn_end" && (await one("select turn_id from projects where id=$1", [pa.id])).turn_id === t6);
check("which opens with that message alone, naming the event it was", handed.text === "no, red"
  && JSON.stringify(handed.messages) === JSON.stringify([red]), handed);
const [opening6] = await messageIds(t6);
await send("one");
await send("two");
await read(t6, opening6);
const t7 = (await one("select moody_next_turn($1,$2) t", [pa.id, t6])).t;
const [, one6, two6] = await messageIds(t6);
check("several unread open the next turn as one message, a blank line apart",
  JSON.stringify(((await turnEvents(t7))[0] ?? {}).data) === JSON.stringify({ text: "one\n\ntwo", messages: [one6, two6] }));
await send("dropped");
await one("select moody_stop_turn($1,$2,120)", [pa.id, A]);
await send("after the stop");
const t8 = (await one("select moody_next_turn($1,$2) t", [pa.id, t7])).t;
check("a stopped turn hands on only what was sent after the stop", JSON.stringify(((await turnEvents(t8))[0] ?? {}).data) ===
  JSON.stringify({ text: "after the stop", messages: [(await messageIds(t7)).at(-1)] })
  && ((await turnEvents(t7)).find((e) => (e.data as Row).text === "after the stop")?.data as Row).after_stop === true);
check("a turn that read everything ends with none after it", (await one("select moody_next_turn($1,$2) t", [pa.id, t8])).t === null
  && (await one("select turn_id from projects where id=$1", [pa.id])).turn_id === null
  && (await turnEvents(t8)).at(-1)?.kind === "turn_end");
check("ending a turn that is no longer the project's starts nothing and writes nothing",
  (await one("select moody_next_turn($1,$2) t", [pa.id, t8])).t === null && (await turnEvents(t8)).filter((e) => e.kind === "turn_end").length === 1);
const t9 = (await send("look at these", "next", ["a-1"])).turn_id;
check("a message that starts a turn keeps the files it attaches",
  JSON.stringify(((await turnEvents(t9))[0] ?? {}).data) === JSON.stringify({ text: "look at these", attachments: ["a-1"] }));
await send("and these", "next", ["a-2", "a-1"]);
await send("and this", "now", ["a-3"]);
await send("words alone", "next", []);
const queuedFiles = (await turnEvents(t9)).slice(1).map((e) => e.data as Row);
check("a queued message keeps the files it attaches, and one that attaches none keeps no list",
  JSON.stringify(queuedFiles.map((data) => data.attachments ?? null)) === JSON.stringify([["a-2", "a-1"], ["a-3"], null]), queuedFiles);
const t10 = (await one("select moody_next_turn($1,$2) t", [pa.id, t9])).t;
const carried = ((await turnEvents(t10))[0] ?? {}).data as Row;
check("the turn unread messages start keeps their files, each once, in the order attached",
  carried.text === "and these\n\nand this\n\nwords alone" && JSON.stringify(carried.attachments) === '["a-2","a-1","a-3"]', carried);
await read(t10, (await messageIds(t10))[0]);
check("and ends with none after it once read", (await one("select moody_next_turn($1,$2) t", [pa.id, t10])).t === null);

// Where on an edit's timeline the person was looking: kept on the message, and carried by the turn it starts.
/**
 * Sends the person's message to the first project with where its Screen's playhead stood.
 * @param text The message.
 * @param screen The edit, the playhead in seconds, and the shot under it.
 * @returns What the function answered: the turn, and whether the message was queued under it.
 */
const sendLooking = async (text: string, screen: Row): Promise<Row> =>
  (await one("select moody_send_message($1,$2,$3,120,null,'next',null,$4) s", [pa.id, A, text, screen])).s as Row;
// In the order jsonb keeps an object's keys (shortest first), so a screen read back compares as written
const at43 = { at: 43.2, shot: "c7", timeline: "movie" }, at50 = { at: 50, shot: null, timeline: "movie" };
const t11 = (await sendLooking("replace this one", at43)).turn_id;
check("a message that starts a turn keeps where the person was looking",
  JSON.stringify(((await turnEvents(t11))[0] ?? {}).data) === JSON.stringify({ text: "replace this one", screen: at43 }),
  ((await turnEvents(t11))[0] ?? {}).data);
await sendLooking("and this", at43);
await sendLooking("no, here", at50);
await send("words alone");
const queuedScreens = (await turnEvents(t11)).slice(1).map((e) => (e.data as Row).screen ?? null);
check("a queued message keeps it too, and one without keeps none",
  JSON.stringify(queuedScreens) === JSON.stringify([at43, at50, null]), queuedScreens);
const t12 = (await one("select moody_next_turn($1,$2) t", [pa.id, t11])).t;
const looked = ((await turnEvents(t12))[0] ?? {}).data as Row;
check("the turn unread messages start keeps where the person was looking last", JSON.stringify(looked.screen) === JSON.stringify(at50), looked);
await read(t12, (await messageIds(t12))[0]);
await one("select moody_next_turn($1,$2) t", [pa.id, t12]);

// The agent's transcript: entries in the order written, a batch sent twice kept once.
/**
 * A transcript's entries, in order.
 * @param key The project key it was written under.
 * @param subpath Empty for the session's own transcript, a subagent's path otherwise.
 * @returns Each entry's `n`.
 */
const transcript = async (key: string, subpath = ""): Promise<unknown[]> =>
  (await db.query<Row>("select entry from agent_transcripts where project_id=$1 and project_key=$2 and session_id='s-1' and subpath=$3 order by id",
    [pa.id, key, subpath])).rows.map((row) => (row.entry as Row).n);
const batch = [{ uuid: "u-1", n: 1 }, { uuid: "u-2", n: 2 }, { n: 3 }];
check("a batch is written whole", (await one("select moody_append_transcript($1,'-work','s-1','',$2) n", [pa.id, batch])).n === 3);
check("sent again, only its entries without an id are written", (await one("select moody_append_transcript($1,'-work','s-1','',$2) n", [pa.id, batch])).n === 1);
await one("select moody_append_transcript($1,'-work','s-1','',$2)", [pa.id, [{ uuid: "u-4", n: 4 }]]);
check("in the order written", (await transcript("-work")).join() === "1,2,3,3,4", await transcript("-work"));
await one("select moody_append_transcript($1,'-work','s-1','subagents/agent-7',$2)", [pa.id, [{ uuid: "u-1", n: 7 }]]);
await one("select moody_append_transcript($1,'-other','s-1','',$2)", [pa.id, [{ uuid: "u-1", n: 9 }]]);
check("a subagent's transcript and another key's are their own", (await transcript("-work", "subagents/agent-7")).join() === "7"
  && (await transcript("-other")).join() === "9" && (await transcript("-work")).length === 5);
const listed = (await db.query<Row>("select * from moody_transcript_sessions($1,'-work')", [pa.id])).rows;
check("a key lists its sessions and when each was written", listed.length === 1 && listed[0]?.session_id === "s-1" && Number(listed[0]?.mtime) > 1e12, listed);
const under = (await db.query<Row>("select * from moody_transcript_subkeys($1,'-work','s-1')", [pa.id])).rows;
check("a session lists its subagents' transcripts", under.length === 1 && under[0]?.subpath === "subagents/agent-7", under);
check("another project sees none of it", (await db.query("select * from moody_transcript_sessions($1,'-work')", [pb.id])).rows.length === 0);

// The library, the transcript, and the GitHub connection, and what deleting a project takes with it.
await db.exec(`insert into assets (project_id,section,name,tag) values ('${pa.id}','Characters','Mara','@mara')`);
check("a tag names one entry of a project", /duplicate key/.test(await refused(`insert into assets (project_id,section,name,tag) values ('${pa.id}','Props','Mara again','@mara')`) ?? ""));
check("the same tag in another project is its own", (await refused(`insert into assets (project_id,section,name,tag) values ('${pb.id}','Songs','Mara','@mara')`)) === null);
check("untagged entries do not collide", (await refused(`insert into assets (project_id,section,name) values ('${pa.id}','Props','Cup'),('${pa.id}','Props','Plate')`)) === null);
await db.exec(`insert into github_connections (user_id,login,token_encrypted,refresh_token_encrypted,token_expires_at,github_id,name)
  values ('${A}','mara-films','gAAAA-sealed','gAAAA-refresh',now() + interval '8 hours',1001,'Mara')`);
await db.exec(`insert into epic_connections (user_id,login,token_encrypted,scope) values ('${A}','mara-films','gAAAA-epic','read:packages')`);
check("a project names no branch until it chooses one", (await one("select github_branch from projects where id=$1", [pa.id])).github_branch === null);
// A project's repositories: the list, its first kept as `github_repo` for every writer, and what the list may hold.
/**
 * A project's repositories as the database holds them.
 * @param id The project's id.
 * @returns Its list, and the one repository the column from before names.
 */
const repos = async (id: unknown): Promise<string> => {
  const row = await one("select github_repos, github_repo from projects where id=$1", [id]);
  return `${JSON.stringify(row.github_repos)} ${String(row.github_repo)}`;
};
check("a project links no repository until it links one", await repos(pa.id) === "[] null", await repos(pa.id));
await db.exec(`update projects set github_repos='{alice-gh/film,alice-gh/art,studio/sound}' where id='${pa.id}'`);
check("the first of the list is the project's one repository", await repos(pa.id) === '["alice-gh/film","alice-gh/art","studio/sound"] alice-gh/film', await repos(pa.id));
await db.exec(`update projects set github_repos='{alice-gh/art,studio/sound}' where id='${pa.id}'`);
check("removing the first makes the next the main one", await repos(pa.id) === '["alice-gh/art","studio/sound"] alice-gh/art', await repos(pa.id));
await db.exec(`update projects set github_repo='alice-gh/film' where id='${pa.id}'`);
check("a writer of the one column alone links that repository alone, as the control plane from before does", await repos(pa.id) === '["alice-gh/film"] alice-gh/film', await repos(pa.id));
await db.exec(`update projects set github_repo=null where id='${pa.id}'`);
check("and unlinking it there unlinks every one", await repos(pa.id) === "[] null", await repos(pa.id));
const pr = await one("insert into projects (user_id,name,discipline,github_repo) values ($1,'Imported','games','studio/game') returning id", [A]);
check("a project made with one repository has it as its list", await repos(pr.id) === '["studio/game"] studio/game', await repos(pr.id));
const nine = Array.from({ length: 9 }, (_, n) => `alice-gh/r${n}`);
check("a project links at most eight repositories", /check/.test(await refused("update projects set github_repos=$1 where id=$2", [nine, pr.id]) ?? "")
  && (await refused("update projects set github_repos=$1 where id=$2", [nine.slice(1), pr.id])) === null);
check("a repository is linked once, in any letter case", /check/.test(await refused("update projects set github_repos=$1 where id=$2", [["studio/game", "Studio/Game"], pr.id]) ?? ""));
check("each is owner/name, and none is missing", /check/.test(await refused("update projects set github_repos=$1 where id=$2", [["studio/game", "no name"], pr.id]) ?? "")
  && /check/.test(await refused("update projects set github_repos=$1 where id=$2", [["studio/game", null], pr.id]) ?? ""));
await db.exec(`delete from projects where id='${pr.id}'`);

// A shared game's link: none until shared, one shape, never two projects', and found by the index.
const link = "Ab3_-x9QzRt7LmN2pK8wYv";
check("a project's game starts unshared", (await one("select game_share from projects where id=$1", [pa.id])).game_share === null
  && (await one("select game_share from projects where id=$1", [pb.id])).game_share === null);
check("a link's id is 22 characters of URL-safe base64, and nothing shorter or stranger",
  /check/.test(await refused("update projects set game_share='short' where id=$1", [pa.id]) ?? "")
  && /check/.test(await refused("update projects set game_share='Ab3_-x9QzRt7LmN2pK8wY/' where id=$1", [pa.id]) ?? ""));
check("a link is shared", (await refused("update projects set game_share=$1 where id=$2", [link, pa.id])) === null
  && (await one("select id from projects where game_share=$1", [link])).id === pa.id);
check("no two projects share one link", /duplicate key/.test(await refused("update projects set game_share=$1 where id=$2", [link, pb.id]) ?? ""));
check("stopping it leaves no link, as every unshared project has none", (await refused("update projects set game_share=null where id=$1", [pa.id])) === null
  && (await one("select count(*)::int n from projects where game_share is not null")).n === 0);
// An Unreal project's web build: none until published, a record of its states, and a build id that names no other folder.
const live = { state: "live", id: "20261206-181500", at: "2026-12-06T18:18:32Z", started: "2026-12-06T18:15:00Z", seconds: 212.4, bytes: 310123456 };
check("a project starts with nothing published", (await one("select web_build from projects where id=$1", [pa.id])).web_build === null);
check("a publish's record is kept as it is written", (await refused("update projects set web_build=$1 where id=$2", [live, pa.id])) === null
  && (await one("select web_build->>'id' id from projects where id=$1", [pa.id])).id === live.id
  && (await refused("update projects set web_build=$1 where id=$2", [{ ...live, state: "failed", error: "It did not build." }, pa.id])) === null);
check("a record is in one of its three states", /check/.test(await refused("update projects set web_build=$1 where id=$2", [{ ...live, state: "done" }, pa.id]) ?? "")
  && /check/.test(await refused("update projects set web_build='[]' where id=$1", [pa.id]) ?? ""));
check("a build id is a time of its shape, and never a path", /check/.test(await refused("update projects set web_build=$1 where id=$2", [{ ...live, id: "../../other" }, pa.id]) ?? "")
  && /check/.test(await refused("update projects set web_build=$1 where id=$2", [{ ...live, previous: "../../other" }, pa.id]) ?? "")
  && (await refused("update projects set web_build=$1 where id=$2", [{ ...live, previous: "20261206-170000" }, pa.id])) === null
  && (await refused("update projects set web_build=$1 where id=$2", [{ ...live, state: "building", id: null }, pa.id])) === null);
await db.exec(`update projects set web_build=null where id='${pa.id}'`);
// An Unreal project's switch of machines: none until its first, a record of its steps, toward one of two pictures.
const handover = { state: "saving", to: "stream", from_engine_id: "e-1", engine_id: null, tier: "t4", started: "2026-12-11T19:00:00Z", ended: null, error: null };
check("a project starts with no switch of machines", (await one("select unreal_handover from projects where id=$1", [pa.id])).unreal_handover === null);
check("a switch's record is kept as it is written, through to its end",
  (await refused("update projects set unreal_handover=$1 where id=$2", [handover, pa.id])) === null
  && (await one("select unreal_handover->>'state' state from projects where id=$1", [pa.id])).state === "saving"
  && (await refused("update projects set unreal_handover=$1 where id=$2", [{ ...handover, state: "done", engine_id: "e-2", ended: "2026-12-11T19:02:00Z" }, pa.id])) === null
  && (await refused("update projects set unreal_handover=$1 where id=$2", [{ ...handover, to: "board", state: "failed", error: "It did not stop." }, pa.id])) === null);
check("a switch is in one of its six states, toward a stream or a board, and an object",
  /check/.test(await refused("update projects set unreal_handover=$1 where id=$2", [{ ...handover, state: "paused" }, pa.id]) ?? "")
  && /check/.test(await refused("update projects set unreal_handover=$1 where id=$2", [{ ...handover, to: "desktop" }, pa.id]) ?? "")
  && /check/.test(await refused("update projects set unreal_handover='[]' where id=$1", [pa.id]) ?? "")
  && /check/.test(await refused("update projects set unreal_handover=$1 where id=$2", [{ state: "saving" }, pa.id]) ?? "")
  && /check/.test(await refused("update projects set unreal_handover=$1 where id=$2", [{ to: "stream" }, pa.id]) ?? ""));
await db.exec(`update projects set unreal_handover=null where id='${pa.id}'`);
// A project's brand kit: none until the agent reads one, an object with its site and name, and bounded in size.
const kit = { domain: "acme.com", title: "Acme", tag: "@brand", colors: [{ hex: "#533afd", name: "Violet", role: "accent", source: "site" }],
  fonts: { headings: { family: "Inter", weight: 700 } }, mode: "light", logos: [{ file: "logo-light.svg", kind: "logo", mode: "light", width: 60, height: 25 }],
  backdrops: [], fetched_at: "2026-12-14T10:00:00+00:00" };
check("a project starts with no brand kit", (await one("select brand from projects where id=$1", [pa.id])).brand === null);
check("a brand kit is kept as it is written, and cleared",
  (await refused("update projects set brand=$1 where id=$2", [kit, pa.id])) === null
  && (await one("select brand->>'domain' domain from projects where id=$1", [pa.id])).domain === "acme.com"
  && (await refused("update projects set brand=null where id=$1", [pa.id])) === null);
check("a brand kit is an object with its site and name, within its size",
  /check/.test(await refused("update projects set brand='[]' where id=$1", [pa.id]) ?? "")
  && /check/.test(await refused("update projects set brand=$1 where id=$2", [{ title: "Acme" }, pa.id]) ?? "")
  && /check/.test(await refused("update projects set brand=$1 where id=$2", [{ ...kit, domain: 7 }, pa.id]) ?? "")
  && /check/.test(await refused("update projects set brand=$1 where id=$2", [{ ...kit, title: "x".repeat(40000) }, pa.id]) ?? ""));
check("one Epic connection per user", /duplicate key/.test(await refused(`insert into epic_connections (user_id,login,token_encrypted) values ('${A}','x','y')`) ?? ""));
const pc = await one("insert into projects (user_id,name,discipline) values ($1,'Gone','media') returning *", [A]);
const ec = await one("select * from moody_request_session($1,'blender','cpu','auto',1,5,$2)", [A, pc.id]);
await db.exec(`insert into assets (project_id,section,name) values ('${pc.id}','Props','Hat')`);
await one("select moody_append_transcript($1,'-work','s-2','',$2)", [pc.id, [{ uuid: "u-1", n: 1 }]]);
const tc = (await one("select moody_begin_turn($1,$2,'bye',120,null,$3) t", [pc.id, A, ["asset-2", "asset-1"]])).t;
const attaching = ((await turnEvents(tc))[0] ?? {}).data as Row;
check("a turn's message keeps the files it attaches, in their order", attaching.text === "bye"
  && JSON.stringify(attaching.attachments) === '["asset-2","asset-1"]' && !("ui" in attaching), attaching);
check("and one that attaches none keeps no list", !("attachments" in locked), locked);
await db.exec(`delete from projects where id='${pc.id}'`);
check("deleting a project deletes its library, events, and transcript", (await one(
  "select ((select count(*) from assets where project_id=$1) + (select count(*) from project_events where project_id=$1) + (select count(*) from agent_transcripts where project_id=$1))::int n",
  [pc.id])).n === 0);
check("and keeps its engines' sessions, unlinked", (await one("select project_id from sessions where id=$1", [ec.id])).project_id === null);
await one("select * from moody_end_session($1,'stopped',false)", [ec.id]);

const bucket = await one("select * from storage.buckets where id='library'");
check("the library bucket exists and is private", bucket.public === false, bucket);
const upgraded = database();
await upgraded.exec(SUPABASE);
for (const sql of migrations.slice(0, migration("github_app"))) await upgraded.exec(sql);
await upgraded.exec(`insert into auth.users values ('${A}','a@x.test'); select moody_ensure_profile('${A}','a@x.test',60)`);
await upgraded.exec(`insert into github_connections (user_id,login,token_encrypted,scope) values ('${A}','mara-films','gAAAA-oauth','repo,read:packages')`);
await upgraded.exec(migrations[migration("github_app")] ?? "");
check("moving to the GitHub App drops the OAuth App's grants", ((await upgraded.query<Row>("select count(*)::int n from github_connections")).rows[0] ?? {}).n === 0);
// A project that talked to the agent before its loop changed: its events stay, the replayed conversation goes.
const old = (await upgraded.query<Row>(`insert into projects (user_id,name,discipline) values ('${A}','Before','media') returning id`)).rows[0] ?? {};
const before = ((await upgraded.query<Row>("select moody_begin_turn($1,$2,'hello',120) t", [old.id, A])).rows[0] ?? {}).t;
await upgraded.exec(`insert into agent_messages (project_id,role,content) values ('${String(old.id)}','user','"hello"');
  insert into project_events (project_id,turn_id,kind,data) values ('${String(old.id)}','${String(before)}','text','{"text":"Hi."}')`);
await upgraded.exec(migrations[migration("agent_loop")] ?? "");
const kept = (await upgraded.query<Row>("select agent_session, permissions, turn_id from projects where id=$1", [old.id])).rows[0] ?? {};
check("moving to the agent's loop keeps a project's events and its running turn, with no session yet",
  ((await upgraded.query<Row>("select count(*)::int n from project_events where project_id=$1", [old.id])).rows[0] ?? {}).n === 2
  && kept.agent_session === null && JSON.stringify(kept.permissions) === "{}" && kept.turn_id === before, kept);
check("and the conversation it replayed is gone", ((await upgraded.query<Row>("select to_regclass('public.agent_messages') t")).rows[0] ?? {}).t === null);
await upgraded.exec(migrations[migration("limits")] ?? "");
const earlier = (await upgraded.query<Row>("select * from moody_ensure_profile($1,$2,$3)", [A, "a@x.test", 60])).rows[0] ?? {};
check("an account from before limits were its own has set none", earlier.credits === 60 && earlier.turn_budget_usd === null && earlier.turn_limit === null, earlier);
await upgraded.exec(migrations[migration("settings")] ?? "");
const unnamed = (await upgraded.query<Row>("select * from moody_ensure_profile($1,$2,$3)", [A, "a@x.test", 60])).rows[0] ?? {};
check("nor a name or a setting, once it can", unnamed.credits === 60 && unnamed.name === "" && JSON.stringify(unnamed.settings) === "{}", unnamed);
await upgraded.exec(migrations[migration("invites")] ?? "");
const uninvited = (await upgraded.query<Row>("select p.credits, moody_invited(p.id, p.email) ok from moody_ensure_profile($1,$2,$3) p", [A, "a@x.test", 60])).rows[0] ?? {};
check("an account from before there was a list keeps what it has, and is on no list", uninvited.credits === 60 && uninvited.ok === false, uninvited);
const linkedBefore = (await upgraded.query<Row>(`insert into projects (user_id,name,discipline,github_repo,github_branch) values ('${A}','Linked','games','studio/game','release') returning id`)).rows[0] ?? {};
for (const sql of migrations.slice(migration("invites") + 1, migration("social_project"))) await upgraded.exec(sql);
// Socials from when they were their account's: two of A's, which has two projects, and one of B's, which has none.
await upgraded.exec(`insert into auth.users values ('${B}','b@x.test'); select moody_ensure_profile('${B}','b@x.test',60);
  update projects set updated_at = now() - interval '1 day' where id = '${String(old.id)}';
  update projects set updated_at = now() where id = '${String(linkedBefore.id)}';
  insert into social_accounts (user_id, network, name, via, external_id, credential_encrypted) values
    ('${A}','discord','#renders','webhook','111','gAAAA-hook'), ('${A}','discord','#daily','oauth','222','gAAAA-hook'),
    ('${B}','discord','#lonely','webhook','111','gAAAA-hook')`);
await upgraded.exec(migrations[migration("social_project")] ?? "");
const moved = (await upgraded.query<Row>("select user_id, project_id, external_id from social_accounts order by external_id")).rows;
check("moving socials to projects gives an account's to its most recently updated project, and drops one of an account with none",
  moved.length === 2 && moved.every((row) => row.user_id === A && row.project_id === linkedBefore.id), moved);
for (const sql of migrations.slice(migration("social_project") + 1, migration("fixed_price_promotions"))) await upgraded.exec(sql);
// A percent promotion and its Coupon from before fixed prices: both read as they were, with no plan and no amount off.
await upgraded.exec(`insert into promotions (id, name, headline, percent_off, intervals, months, starts_at, ends_at)
    values ('00000000-0000-0000-0000-0000000000f0','w','w',25,'{month}',2,now(),now()+interval '1 day');
  insert into promotion_coupons (stripe_coupon, promotion_id, interval) values ('moody-promo-w-month','00000000-0000-0000-0000-0000000000f0','month')`);
await upgraded.exec(migrations[migration("fixed_price_promotions")] ?? "");
for (const sql of migrations.slice(migration("fixed_price_promotions") + 1, migration("weekly_allowance"))) await upgraded.exec(sql);
// A subscriber whose invoices granted credits before the weekly allowance: its version and its first grant.
await upgraded.exec(`update profiles set plan = 'plus', plan_status = 'active', plan_version = 1 where id = '${A}';
  insert into credit_ledger (user_id, delta, reason, reference, created_at) values
    ('${A}', 10500, 'plan', 'in_before', now() - interval '20 days'), ('${A}', 10500, 'plan', 'in_later', now() - interval '1 day');
  insert into plan_versions (plan_id, version, monthly_cents, credits, effective_at, month_lookup_key, year_lookup_key)
    values ('plus', 9, 3000, 13000, now() - interval '1 day', 'u-m9', 'u-y9')`);
await upgraded.exec(migrations[migration("weekly_allowance")] ?? "");
for (const sql of migrations.slice(migration("weekly_allowance") + 1)) await upgraded.exec(sql);
const startedBefore = (await upgraded.query<Row>("select plan_started_at, week_credits, credits from profiles where id = $1", [A])).rows[0] ?? {};
const firstGrant = (await upgraded.query<Row>("select created_at from credit_ledger where reference = 'in_before'")).rows[0] ?? {};
check("moving to the weekly allowance dates a subscriber's plan from its first grant and keeps every credit it has",
  String(startedBefore.plan_started_at) === String(firstGrant.created_at) && startedBefore.week_credits === 0
  && startedBefore.credits === 60, startedBefore);
const versionBefore = (await upgraded.query<Row>("select week_credits from plan_versions where plan_id = 'plus' and version = 9")).rows[0] ?? {};
check("and gives each version written before it the weekly share of its monthly credits", versionBefore.week_credits === 3000, versionBefore);
const percentBefore = (await upgraded.query<Row>(`select p.percent_off::int pct, p.prices, c.plan_id, c.amount_off
  from promotions p join promotion_coupons c on c.promotion_id = p.id`)).rows[0] ?? {};
check("a percent promotion and its Coupon from before fixed prices keep their percent, with no prices, plan, or amount off",
  percentBefore.pct === 25 && percentBefore.prices === null && percentBefore.plan_id === null && percentBefore.amount_off === null, percentBefore);
const decided = (await upgraded.query<Row>("select bool_and(signup_decided) ok, sum(credits)::int n from profiles")).rows[0] ?? {};
check("every account from before the sign-up grant is decided already and keeps what it has", decided.ok === true && decided.n === 120, decided);
const listedNow = (await upgraded.query<Row>("select github_repos, github_repo, github_branch from projects where id=$1", [linkedBefore.id])).rows[0] ?? {};
check("moving to several repositories makes a project's one repository its list, with its branch",
  JSON.stringify(listedNow.github_repos) === '["studio/game"]' && listedNow.github_repo === "studio/game" && listedNow.github_branch === "release", listedNow);
const bare = database();
await bare.exec(SUPABASE);
check("the migrations apply where there is no Storage", await (async () => {
  try {
    for (const sql of migrations) await bare.exec(sql);
    return true;
  } catch {
    return false;
  }
})());

// A social is its project's, one per webhook and network there is, and named.
const pa2 = await one("insert into projects (user_id,name,discipline) values ($1,'Second','media') returning *", [A]);
const social = "insert into social_accounts (user_id, project_id, network, name, via, external_id, credential_encrypted) values ($1,$2,$3,$4,$5,$6,'gAAAA-hook')";
check("a project connects a Discord channel by its webhook", (await refused(social, [A, pa.id, "discord", "#renders", "webhook", "111"])) === null);
check("the same webhook is connected once per project",
  /duplicate key/.test(await refused(social, [A, pa.id, "discord", "#again", "oauth", "111"]) ?? ""));
check("another project of the account may connect the same webhook as its own",
  (await refused(social, [A, pa2.id, "discord", "#renders", "webhook", "111"])) === null);
check("another account's project may connect the same webhook", (await refused(social, [B, pb.id, "discord", "#renders", "webhook", "111"])) === null);
check("a social belongs to a project", /null value|not-null/.test(await refused(social, [A, null, "discord", "#x", "webhook", "999"]) ?? ""));
check("a social is of a network there is", /check constraint/.test(await refused(social, [A, pa.id, "myspace", "#x", "webhook", "222"]) ?? ""));
check("a social has a name of at most 80 characters", /check constraint/.test(await refused(social, [A, pa.id, "discord", "", "webhook", "333"]) ?? "")
  && /check constraint/.test(await refused(social, [A, pa.id, "discord", "x".repeat(81), "webhook", "333"]) ?? ""));
check("a social is connected one of two ways", /check constraint/.test(await refused(social, [A, pa.id, "discord", "#x", "bot", "444"]) ?? ""));
const server = "insert into social_accounts (user_id, project_id, network, name, via, external_id, credential_encrypted, guild_name) values ($1,$2,'discord','#x','oauth',$3,'gAAAA-hook',$4)";
check("a social's server is unnamed unless Discord's page named it, in at most 100 characters",
  (await one("select guild_name from social_accounts where project_id = $1 and external_id = '111'", [pa.id])).guild_name === ""
  && (await refused(server, [A, pa.id, "555", "x".repeat(100)])) === null
  && /check constraint/.test(await refused(server, [A, pa.id, "556", "x".repeat(101)]) ?? ""));
await db.query("delete from projects where id = $1", [pa2.id]);
check("a project's socials go with it, and no other project's",
  (await one("select count(*)::int n from social_accounts where project_id = $1", [pa2.id])).n === 0
  && (await one("select count(*)::int n from social_accounts where project_id = $1", [pa.id])).n === 2);
const uploadPost = "insert into social_accounts (user_id, project_id, network, name, via, external_id, credential_encrypted, handle) values ($1,$2,$3,$4,$5,$6,$7,$8)";
check("a project connects an Instagram, a TikTok, and a YouTube account through Upload-Post, holding no credential",
  (await refused(uploadPost, [A, pa.id, "instagram", "Mara", "upload-post", "17841400000", "", "mara.films"])) === null
  && (await refused(uploadPost, [A, pa.id, "tiktok", "Mara", "upload-post", "tt-1", "", ""])) === null
  && (await refused(uploadPost, [A, pa.id, "youtube", "Mara", "upload-post", "UC123", "", ""])) === null
  && (await one("select needs_reconnect from social_accounts where project_id = $1 and network = 'instagram'", [pa.id])).needs_reconnect === false);
check("a project has one account of each network Upload-Post connects",
  /duplicate key/.test(await refused(uploadPost, [A, pa.id, "instagram", "Other", "upload-post", "17841400001", "", ""]) ?? ""));
check("an Upload-Post social holds no credential, and a Discord one holds its webhook",
  /check constraint/.test(await refused(uploadPost, [A, pb.id, "tiktok", "x", "upload-post", "tt-2", "gAAAA-hook", ""]) ?? "")
  && /check constraint/.test(await refused(uploadPost, [A, pb.id, "discord", "x", "webhook", "777", "", ""]) ?? ""));
check("Discord is connected by a webhook and the others through Upload-Post alone",
  /check constraint/.test(await refused(uploadPost, [A, pb.id, "discord", "x", "upload-post", "778", "", ""]) ?? "")
  && /check constraint/.test(await refused(uploadPost, [A, pb.id, "youtube", "x", "oauth", "UC9", "gAAAA-hook", ""]) ?? ""));
check("a handle has at most 100 characters",
  /check constraint/.test(await refused(uploadPost, [A, pb.id, "youtube", "x", "upload-post", "UC8", "", "x".repeat(101)]) ?? ""));
check("a project connects one X account through Upload-Post, holding no credential, and never by a webhook",
  (await refused(uploadPost, [A, pa.id, "x", "Mara", "upload-post", "1446000000", "", "marafilms"])) === null
  && /duplicate key/.test(await refused(uploadPost, [A, pa.id, "x", "Other", "upload-post", "1446000001", "", ""]) ?? "")
  && /check constraint/.test(await refused(uploadPost, [A, pb.id, "x", "Mara", "webhook", "1446000002", "gAAAA-hook", ""]) ?? "")
  && /check constraint/.test(await refused(uploadPost, [A, pb.id, "x", "Mara", "upload-post", "1446000003", "gAAAA-hook", ""]) ?? ""));
check("twitter is no network there is: X is called x",
  /check constraint/.test(await refused(uploadPost, [A, pb.id, "twitter", "Mara", "upload-post", "1446000004", "", ""]) ?? ""));

// A project's ad accounts, through its one Pipeboard user, apart from its socials.
const pa3 = await one("insert into projects (user_id,name,discipline) values ($1,'Ads','media') returning *", [A]);
const adProfile = "insert into ad_profiles (project_id, user_id, provider_user_id) values ($1,$2,$3)";
check("a project has one Pipeboard user, named",
  (await refused(adProfile, [pa3.id, A, "pbu_1"])) === null
  && /duplicate key/.test(await refused(adProfile, [pa3.id, A, "pbu_2"]) ?? "")
  && /check constraint/.test(await refused(adProfile, [pa.id, A, ""]) ?? ""));
const ad = "insert into ad_accounts (project_id, user_id, platform, external_id, name, currency) values ($1,$2,$3,$4,$5,$6)";
check("a project connects Meta Ads and Google Ads accounts through Pipeboard, needing no reconnect at first",
  (await refused(ad, [pa3.id, A, "meta", "act_1", "Mara Films", "USD"])) === null
  && (await refused(ad, [pa3.id, A, "meta", "act_2", "", ""])) === null
  && (await refused(ad, [pa3.id, A, "google", "123", "Search", "GBP"])) === null
  && (await one("select via, needs_reconnect from ad_accounts where external_id = 'act_1'")).via === "pipeboard"
  && (await one("select needs_reconnect from ad_accounts where external_id = 'act_1'")).needs_reconnect === false);
check("an ad account is connected once per project and platform, and may be in another project too",
  /duplicate key/.test(await refused(ad, [pa3.id, A, "meta", "act_1", "Again", "USD"]) ?? "")
  && (await refused(ad, [pa.id, A, "meta", "act_1", "Mara Films", "USD"])) === null);
check("an ad account is of a platform there is, through Pipeboard alone, and has an id",
  /check constraint/.test(await refused(ad, [pa3.id, A, "tiktok", "t1", "", ""]) ?? "")
  && /check constraint/.test(await refused(ad, [pa3.id, A, "meta", "", "", ""]) ?? "")
  && /check constraint/.test(await refused(
    "insert into ad_accounts (project_id, user_id, platform, external_id, via) values ($1,$2,'meta','act_5','upload-post')", [pa3.id, A]) ?? ""));
const forget = "update ad_accounts set state = 'forgotten', name = '', currency = '' where project_id = $1 and external_id = 'act_2' returning state";
check("an ad account is active until it is forgotten, and in no other state",
  (await one("select count(*)::int n from ad_accounts where state = 'active'")).n === 4
  && (await one(forget, [pa3.id])).state === "forgotten"
  && /check constraint/.test(await refused("update ad_accounts set state = 'gone' where project_id = $1", [pa3.id]) ?? ""));
check("a forgotten ad account keeps its place, so it is not connected twice, and holds no name or currency",
  /duplicate key/.test(await refused(ad, [pa3.id, A, "meta", "act_2", "Again", "USD"]) ?? "")
  && /check constraint/.test(await refused("update ad_accounts set name = 'Shop' where project_id = $1 and external_id = 'act_2'", [pa3.id]) ?? ""));
check("an ad account belongs to a project", /null value|not-null/.test(await refused(ad, [null, A, "meta", "act_6", "", ""]) ?? ""));
check("no ad account is a social", (await one("select count(*)::int n from social_accounts where external_id in ('act_1', '123')")).n === 0);
await db.query("delete from projects where id = $1", [pa3.id]);
check("a project's ad accounts and Pipeboard user go with it, and no other project's",
  (await one("select count(*)::int n from ad_accounts where project_id = $1", [pa3.id])).n === 0
  && (await one("select count(*)::int n from ad_profiles where project_id = $1", [pa3.id])).n === 0
  && (await one("select count(*)::int n from ad_accounts where project_id = $1", [pa.id])).n === 1);

// A project's ads department: its plan, the log of changes, and the readings, all kept within the bounds and going with it.
const department = migrations[migration("ads_department")];
const pa5 = await one("insert into projects (user_id,name,discipline) values ($1,'Department','media') returning *", [A]);
const setPlan = `insert into ads_plans (project_id, objective, budget, currency, period, kpis) values ($1,$2,$3,$4,$5,$6)
  on conflict (project_id) do update set budget = excluded.budget`;
const adsPlan = [pa5.id, "Sell the spring line", "1500", "USD", "month", ["cost_per_result", "spend"]];
const adsPlanWith = (at: number, value: unknown): unknown[] => adsPlan.map((field, index) => (index === at ? value : field));
const decisionMade = "insert into ads_decisions (project_id, platform, tool, summary, outcome) values ($1,$2,'update_adset',$3,$4)";
const readingKept = "insert into ads_snapshots (project_id, platform, account, currency, since, until, campaigns) values ($1,'meta','act_1','USD',$2,$3,$4::jsonb)";
const campaignsRead = JSON.stringify([{ campaign: "c1", spend: 412.5 }]);
check("a project keeps one ads plan, a decision, and a reading",
  (await refused(setPlan, adsPlan)) === null
  && (await refused(setPlan, adsPlanWith(2, "2000"))) === null
  && (await refused(decisionMade, [pa5.id, "meta", "It costs more", "declined"])) === null
  && (await refused(readingKept, [pa5.id, "2027-01-01", "2027-01-19", campaignsRead])) === null
  && (await one("select decided_by from ads_decisions where project_id = $1", [pa5.id])).decided_by === "person");
await db.exec(department);
check("applying the ads department's migration again changes nothing",
  Number((await one("select budget from ads_plans where project_id = $1", [pa5.id])).budget) === 2000
  && (await one("select count(*)::int n from ads_decisions where project_id = $1", [pa5.id])).n === 1
  && (await one("select count(*)::int n from ads_snapshots where project_id = $1", [pa5.id])).n === 1);
for (const [at, value, said] of [[1, "", "no objective"], [2, "0", "no budget"], [2, "NaN", "a budget that is no number"], [3, "usd", "no currency code"],
  [4, "day", "another period"], [5, [], "no metric"], [5, ["reach"], "an unknown metric"], [5, ["spend", "clicks", "ctr", "cpc", "cpm"], "five metrics"]] as const) {
  check(`an ads plan with ${said} is refused`, /check constraint/.test(await refused(setPlan, adsPlanWith(at, value)) ?? ""));
}
check("a decision has a platform, a reason, and an outcome there are",
  /check constraint/.test(await refused(decisionMade, [pa5.id, "tiktok", "Why", "done"]) ?? "")
  && /check constraint/.test(await refused(decisionMade, [pa5.id, "meta", "", "done"]) ?? "")
  && /check constraint/.test(await refused(decisionMade, [pa5.id, "meta", "Why", "pending"]) ?? ""));
check("a reading is of a span that does not end before it begins, and holds a list of campaigns",
  /check constraint/.test(await refused(readingKept, [pa5.id, "2027-01-19", "2027-01-01", campaignsRead]) ?? "")
  && await refused(readingKept, [pa5.id, "2027-01-01", "2027-01-19", "{}"]) !== null);
const adsConstraints = "select count(*)::int n from pg_constraint where conrelid in ('ads_snapshots'::regclass, 'ads_decisions'::regclass)";
const adsConstrained = (await one(adsConstraints)).n;
await db.exec(migrations[migration("ads_empty_reading")]);
check("a reading may hold no campaigns and at most 200, and applying its migration again changes nothing",
  (await one(adsConstraints)).n === adsConstrained
  && (await refused(readingKept, [pa5.id, "2027-01-01", "2027-01-19", "[]"])) === null
  && (await refused(readingKept, [pa5.id, "2027-01-01", "2027-01-19", JSON.stringify(Array(200).fill({}))])) === null
  && /check constraint/.test(await refused(readingKept, [pa5.id, "2027-01-01", "2027-01-19", JSON.stringify(Array(201).fill({}))]) ?? "")
  && (await one("select count(*)::int n from ads_decisions where project_id = $1", [pa5.id])).n === 1);
const changed = "update ads_decisions set change = $2 where project_id = $1";
check("a decision says nothing of what it changed where nothing was kept, and else at most 500 characters",
  (await one("select change from ads_decisions where project_id = $1", [pa5.id])).change === ""
  && (await refused(changed, [pa5.id, "x".repeat(500)])) === null
  && /check constraint/.test(await refused(changed, [pa5.id, "x".repeat(501)]) ?? ""));
await db.query("delete from projects where id = $1", [pa5.id]);
check("a project's ads plan, decisions, and readings go with it",
  (await one("select (select count(*) from ads_plans)::int + (select count(*) from ads_decisions)::int + (select count(*) from ads_snapshots)::int n")).n === 0);

// What was sent to fal for a generated file: one record per run, an object of bounded size, going with its project.
const pa4 = await one("insert into projects (user_id,name,discipline) values ($1,'Made with','media') returning *", [A]);
const inputs = "insert into generation_inputs (project_id, call_id, record) values ($1,$2,$3::jsonb) returning *";
const record = await one(inputs, [pa4.id, "toolu_1", JSON.stringify({ v: 1, tool: "generate_image", prompt: "A lamp" })]);
check("a run's record is kept under its project and call, with an id of its own", typeof record.id === "string" && record.call_id === "toolu_1");
check("a record is an object", /check constraint/.test(await refused(inputs, [pa4.id, "toolu_2", "[]"]) ?? ""));
check("a record is at most 32 KB", /check constraint/.test(await refused(inputs, [pa4.id, "toolu_3", JSON.stringify({ v: 1, other: "x".repeat(40000) })]) ?? ""));
check("a record names its call and its project", /check constraint/.test(await refused(inputs, [pa4.id, "", "{}"]) ?? "")
  && /null value|not-null/.test(await refused(inputs, [null, "toolu_4", "{}"]) ?? ""));
check("no policy opens a record to anyone, so only the control plane reads it",
  (await one("select relrowsecurity guarded from pg_class where relname = 'generation_inputs'")).guarded === true
  && (await one("select count(*)::int n from pg_policies where schemaname = 'public' and tablename = 'generation_inputs'")).n === 0);
await db.query("delete from projects where id = $1", [pa4.id]);
check("a project's records go with it", (await one("select count(*)::int n from generation_inputs where project_id = $1", [pa4.id])).n === 0);
// Kept, so the browsers' keys below are shown to read no row where there is one
await db.query(inputs, [pa.id, "toolu_5", JSON.stringify({ v: 1, prompt: "A boat" })]);

// A signed-out visitor's first reply: admitted under the caps, claimed once into its account's project.
const admit = "select * from moody_guest_admit($1,'h-secret',$2,'media','',$3,$4,$5,$6)";
const g1 = await one(admit, ["net-1", "a lighthouse", 2, 3, 1, 0.3]);
check("a guest reply is admitted as one being written, for an hour",
  g1.status === "writing" && g1.reply === "" && (await one("select (expires_at - created_at) = interval '1 hour' ok from guest_replies where id=$1", [g1.id])).ok === true, g1);
await one(admit, ["net-1", "a radio", 2, 3, 1, 0.3]);
check("a network's replies an hour are capped", /guest_network_hour/.test(await refused(admit, ["net-1", "a third", 2, 3, 1, 0.3]) ?? ""));
await db.exec("update guest_admissions set admitted_at = now() - interval '2 hours' where network = 'net-1'");
await one(admit, ["net-1", "a third", 2, 3, 1, 0.3]);
check("and its replies a day, the hour's room or not", /guest_network_day/.test(await refused(admit, ["net-1", "a fourth", 9, 3, 1, 0.3]) ?? ""));
check("the day's dollars across every network count each reply at its reserve",
  /guest_day_spend/.test(await refused(admit, ["net-2", "another", 9, 9, 1, 0.3]) ?? ""));
await db.query("select moody_guest_spent($1, 0.01)", [g1.id]);
check("a reply settled to what it cost makes room under the day's dollars", (await refused(admit, ["net-2", "another", 9, 9, 1, 0.3])) === null);
check("a prompt is at most 2000 characters", /check/.test(await refused(admit, ["net-3", "x".repeat(2001), 9, 9, 99, 0]) ?? ""));
const pg = await one("insert into projects (user_id,name,discipline) values ($1,'Untitled','') returning *", [B]);
const claim = "select * from moody_claim_guest_reply($1,$2,$3,$4)";
check("a reply still being written is not claimed", /guest_reply_writing/.test(await refused(claim, [g1.id, "h-secret", B, pg.id]) ?? ""));
await db.query("update guest_replies set reply = 'A keeper and a radio.', status = 'done' where id = $1", [g1.id]);
check("nor one under another secret, or into another account's project",
  /guest_reply_gone/.test(await refused(claim, [g1.id, "h-other", B, pg.id]) ?? "")
  && /guest_reply_gone/.test(await refused(claim, [g1.id, "h-secret", A, pg.id]) ?? ""));
const took = await one(claim, [g1.id, "h-secret", B, pg.id]);
const firsts = (await db.query<Row>("select kind, data, turn_id from project_events where project_id = $1 order by id", [pg.id])).rows;
check("a claim writes the words and the reply as the project's first events, with no turn",
  took.prompt === "a lighthouse" && JSON.stringify(firsts) === JSON.stringify([
    { kind: "user_message", data: { text: "a lighthouse" }, turn_id: null }, { kind: "text", data: { text: "A keeper and a radio." }, turn_id: null }]), firsts);
check("and is made once", /guest_reply_gone/.test(await refused(claim, [g1.id, "h-secret", B, pg.id]) ?? ""));
await db.exec("update guest_replies set expires_at = now() - interval '1 second', status = 'done'");
check("a reply past its hour is gone", /guest_reply_gone/.test(await refused(claim, [g1.id, "h-secret", B, pg.id]) ?? ""));
await db.exec("update guest_admissions set admitted_at = now() - interval '3 days' where network = 'net-2'");
check("the upkeep deletes replies past their hour and admissions past their day",
  Number((await one("select moody_guest_purge() n")).n) >= 3 && (await one("select count(*)::int n from guest_replies")).n === 0
  && (await one("select count(*)::int n from guest_admissions where network = 'net-2'")).n === 0);

// A video style chosen on the landing page: kept with a guest reply and by a project, in the catalog's id shape alone.
const styled = await one("select * from moody_guest_admit($1,'h-styled','a storm','animation','Short',9,9,99,0,$2)", ["net-4", "cf-503"]);
check("a guest reply keeps the video style it was asked with, and none where it was asked without",
  styled.video_style === "cf-503" && (await one(admit, ["net-5", "unstyled", 9, 9, 99, 0])).video_style === null, styled);
check("a video style is a catalog id, on a guest reply and on a project",
  /check constraint/.test(await refused("select * from moody_guest_admit('net-6','h','p','','',9,9,99,0,'Not A Style')") ?? "")
  && (await refused("update projects set video_style = 'mo-map' where id = $1", [pg.id])) === null
  && /check constraint/.test(await refused("update projects set video_style = '../cf-1' where id = $1", [pg.id]) ?? ""));

// The sign-up credits, decided once per person.
const [G1, G2, G3, G4] = ["f1", "f2", "f3", "f4"].map((n) => `00000000-0000-0000-0000-0000000000${n}`);
await db.exec(`insert into auth.users values ('${G1}','g1@x.test'),('${G2}','g2@x.test'),('${G3}','g3@x.test'),('${G4}','dee2@x.test')`);
const grant = "select * from moody_signup_grant($1,$2,$3,300,2)";
let g = await one("select * from moody_ensure_profile($1,$2,0)", [G1, "g1@x.test"]);
check("a new profile starts with nothing, its sign-up credits undecided", g.credits === 0 && g.signup_decided === false && g.plan_free === false, g);
g = await one(grant, [G1, "inbox-1", "net-a"]);
check("its first decision grants the sign-up credits, in the ledger", g.credits === 300 && g.signup_decided === true
  && (await one("select count(*)::int n from credit_ledger where user_id=$1 and reason='signup'", [G1])).n === 1, g);
check("and deciding again grants nothing", (await one(grant, [G1, "inbox-1", "net-a"])).credits === 300);
await one("select * from moody_ensure_profile($1,$2,0)", [G2, "g2@x.test"]);
check("an inbox granted once is granted nothing on another account", (await one(grant, [G2, "inbox-1", "net-b"])).credits === 0);
await one("select * from moody_ensure_profile($1,$2,0)", [G3, "g3@x.test"]);
await one(grant, [G3, "inbox-3", "net-a"]);
await one("select * from moody_ensure_profile($1,$2,0)", [G4, "dee2@x.test"]);
check("a network grants a few inboxes a day", (await one(grant, [G4, "inbox-4", "net-a"])).credits === 0);
await db.exec("insert into invites (email, credits) values ('inv@x.test', 900)");
const GI = "00000000-0000-0000-0000-0000000000f5";
await db.exec(`insert into auth.users values ('${GI}','inv@x.test')`);
await one("select * from moody_ensure_profile($1,$2,0)", [GI, "inv@x.test"]);
check("an invite's credits still win, and nothing is added to them", (await one(grant, [GI, "inbox-inv", "net-c"])).credits === 900);

// An acceptance of a license: one per account, license, and version, recorded by the service role and never changed.
const accept = "insert into license_acceptances (user_id, license, version) values ($1, $2, $3) returning *";
await db.exec("set role service_role");
const accepted = await one(accept, [G1, "unreal", "2026-12-10"]);
check("the service role records an acceptance with its license, version, and when", accepted.license === "unreal"
  && accepted.version === "2026-12-10" && accepted.accepted_at instanceof Date, accepted);
check("agreeing again to the same version keeps the first row and adds none",
  /unique/.test(await refused(accept, [G1, "unreal", "2026-12-10"]) ?? "")
  && (await one("select count(*)::int n from license_acceptances where user_id=$1", [G1])).n === 1);
check("a new version is a row of its own", (await refused(accept, [G1, "unreal", "2027-06-01"])) === null);
check("only a license Moody asks for, at a dated version, is taken",
  /check constraint/.test(await refused(accept, [G2, "other", "2026-12-10"]) ?? "")
  && /check constraint/.test(await refused(accept, [G2, "unreal", "latest"]) ?? ""));
check("not even the service role changes or removes an acceptance",
  /permission denied/.test(await refused("update license_acceptances set version = '2026-01-01' where user_id=$1", [G1]) ?? "")
  && /permission denied/.test(await refused("delete from license_acceptances where user_id=$1", [G1]) ?? "")
  && /permission denied/.test(await refused("truncate license_acceptances") ?? ""));
await one(accept, [G4, "unreal", "2026-12-10"]);
await db.exec(`delete from profiles where id='${G4}'`);
check("an account's acceptances go with it", (await one("select count(*)::int n from license_acceptances where user_id=$1", [G4])).n === 0);
await db.exec("reset role");

// The ready-made catalog: found by its words and their starts, ranked, listed by pack then name without words.
await db.exec(`insert into catalog_packs (id, source, name, theme, license, source_url, author, fetched) values
  ('kenney/city-kit', 'kenney', 'City Kit', 'city', 'CC0-1.0', 'https://kenney.nl', 'Kenney', '2026-12-11'),
  ('kaykit/forest', 'kaykit', 'Forest Pack', 'nature', 'CC0-1.0', 'https://kaylousberg.com', 'KayKit', '2026-12-11')`);
await db.exec(`insert into catalog_assets (id, pack, pack_name, kind, name, tags, file, thumb, bytes, triangles, size) values
  ('kenney/city-kit/building-a', 'kenney/city-kit', 'City Kit', 'model', 'Building A', '{building,city}', 'a.glb', 'a.webp', 10, 12, '{2,3,2}'),
  ('kaykit/forest/tree-oak', 'kaykit/forest', 'Forest Pack', 'model', 'Tree Oak', '{tree,oak}', 'b.glb', 'b.webp', 10, 12, '{1,2,1}'),
  ('kaykit/forest/tree-pine', 'kaykit/forest', 'Forest Pack', 'model', 'Tree Pine', '{tree,pine}', 'c.glb', 'c.webp', 10, 12, '{1,2,1}')`);
/**
 * The ids a catalog search answers, in its order, and its total.
 * @param query The words.
 * @param pack The pack it is narrowed to, if any.
 * @returns The ids joined by spaces, then the total after a bar.
 */
const shelf = async (query: string, pack: string | null = null): Promise<string> => {
  const { found } = await one("select moody_catalog_search($1, null, $2, 60, 0) found", [query, pack]);
  const page = found as { items: { id: string }[]; total: number };
  return `${page.items.map((item) => item.id).join(" ")} | ${page.total}`;
};
check("no words lists every piece by its pack's name, then its own",
  (await shelf("")) === "kenney/city-kit/building-a kaykit/forest/tree-oak kaykit/forest/tree-pine | 3", await shelf(""));
check("a plural finds its stem and a word's start finds the word",
  (await shelf("trees")) === "kaykit/forest/tree-oak kaykit/forest/tree-pine | 2"
  && (await shelf("buildi")) === "kenney/city-kit/building-a | 1"
  && (await shelf("tree pin")) === "kaykit/forest/tree-pine | 1", [await shelf("trees"), await shelf("buildi"), await shelf("tree pin")]);
check("words that match nothing, or are no words, find nothing",
  (await shelf("spaceship")) === " | 0" && (await shelf("the")) === " | 0" && (await shelf("!!!")) === " | 0");
const counted = (await one("select moody_catalog_search('tree', null, 'kenney/city-kit', 60, 0) found")).found as { packs: Row[] };
check("a pack narrows the pieces while the packs count every match", (await shelf("tree", "kenney/city-kit")) === " | 0"
  && JSON.stringify(counted.packs.map((pack) => [pack.id, pack.count])) === '[["kaykit/forest",2]]', counted);
const shelfBucket = await one("select public from storage.buckets where id = 'catalog'");
check("the catalog's files are in a public bucket", shelfBucket.public === true, shelfBucket);
check("a piece's pack must be one of its source's", /check/.test(await refused(
  "insert into catalog_packs (id, source, name, license, source_url, author, fetched) values ('other/x', 'kenney', 'X', 'CC0-1.0', 'https://x', 'X', '2026-12-11')") ?? ""));

// Offers: the seed is the catalog's plans on their legacy Prices, a version's money is frozen, an annual invoice is
// planned once into a month now and eleven rows, and a perk's room is capped and given only to a plan it covers.
const O = "00000000-0000-0000-0000-0000000000a0";
await db.exec(`insert into auth.users values ('${O}','o@x.test')`);
await one("select * from moody_ensure_profile($1,$2,$3)", [O, "o@x.test", 0]);
const seeded = (await db.query<Row>("select plan_id, version, monthly_cents, credits, month_lookup_key from plan_versions order by plan_id")).rows;
check("the seed is the catalog's three plans at version 1 on their legacy lookup keys",
  JSON.stringify(seeded) === JSON.stringify([
    { plan_id: "lite", version: 1, monthly_cents: 2000, credits: 2000, month_lookup_key: "moody-plan-lite-2000-usd-month" },
    { plan_id: "plus", version: 1, monthly_cents: 10000, credits: 10500, month_lookup_key: "moody-plan-plus-10000-usd-month" },
    { plan_id: "ultra", version: 1, monthly_cents: 20000, credits: 22000, month_lookup_key: "moody-plan-ultra-20000-usd-month" },
  ]), seeded);
check("an effective version's price, credits, and keys never change, and it is never deleted",
  /plan_version_frozen/.test(await refused("update plan_versions set monthly_cents = 1500 where plan_id = 'lite'") ?? "")
  && /plan_version_frozen/.test(await refused("update plan_versions set credits = 1 where plan_id = 'lite'") ?? "")
  && /plan_version_frozen/.test(await refused("delete from plan_versions where plan_id = 'lite'") ?? ""));
check("its annual price and its Stripe Prices are set once each, from nothing",
  (await refused("update plan_versions set annual_cents = 12000, stripe_price_month = 'price_1' where plan_id = 'lite'")) === null
  && /plan_version_frozen/.test(await refused("update plan_versions set annual_cents = 13000 where plan_id = 'lite'") ?? "")
  && /plan_version_frozen/.test(await refused("update plan_versions set stripe_price_month = 'price_2' where plan_id = 'lite'") ?? ""));
check("an annual price is below twelve months of the monthly one",
  /check/.test(await refused("insert into plan_versions (plan_id, version, monthly_cents, annual_cents, credits, month_lookup_key, year_lookup_key) values ('plus', 2, 10000, 120000, 10500, 'k-m', 'k-y')") ?? ""));
check("a version not yet effective may be withdrawn",
  (await refused("insert into plan_versions (plan_id, version, monthly_cents, credits, effective_at, month_lookup_key, year_lookup_key) values ('plus', 2, 12000, 12000, now() + interval '1 day', 'k-m', 'k-y')")) === null
  && (await refused("delete from plan_versions where plan_id = 'plus' and version = 2")) === null);
check("a promotion ends within 90 days and names its months exactly when it discounts monthly billing",
  /check/.test(await refused("insert into promotions (name, headline, percent_off, intervals, months, starts_at, ends_at) values ('x','x',20,'{month}',null,now(),now()+interval '1 day')") ?? "")
  && /check/.test(await refused("insert into promotions (name, headline, percent_off, intervals, months, starts_at, ends_at) values ('x','x',20,'{year}',null,now(),now()+interval '91 days')") ?? "")
  && /check/.test(await refused("insert into promotions (name, headline, percent_off, intervals, months, starts_at, ends_at) values ('x','x',95,'{year}',null,now(),now()+interval '1 day')") ?? ""));
/**
 * Inserts a promotion with the discount given, on monthly billing for three months unless said otherwise.
 * @param percent Its percent off, as SQL (`null` for none).
 * @param prices Its prices, as SQL (`null` for none).
 * @param plans Its plan ids, as SQL.
 * @param intervals Its intervals, as SQL.
 * @param months Its discounted months, as SQL.
 * @returns The database's refusal, or `null` where the row was written.
 */
const promotionOf = (percent: string, prices: string, plans = "'{lite,plus}'", intervals = "'{month}'", months = "3") =>
  refused(`insert into promotions (name, headline, percent_off, prices, plan_ids, intervals, months, starts_at, ends_at)
    values ('f','f',${percent},${prices},${plans},${intervals},${months},now(),now()+interval '1 day')`);
const fixedPrices = `'{"lite": 2000, "plus": 10000}'`;
check("a promotion sets each plan's monthly price, exactly the plans it covers, in whole cents of at least a dollar",
  (await promotionOf("null", fixedPrices)) === null
  && (await promotionOf("null", fixedPrices, "'{plus,lite,lite}'")) === null
  && /check/.test(await promotionOf("null", fixedPrices, "'{lite}'") ?? "")
  && /check/.test(await promotionOf("null", fixedPrices, "null") ?? "")
  && /check/.test(await promotionOf("null", `'{"lite": 2000.5, "plus": 10000}'`) ?? "")
  && /check/.test(await promotionOf("null", `'{"lite": "2000", "plus": 10000}'`) ?? "")
  && /check/.test(await promotionOf("null", `'{"lite": 99, "plus": 10000}'`) ?? "")
  && /check/.test(await promotionOf("null", `'[2000, 10000]'`) ?? ""));
check("a promotion has a percent off or prices, never both or neither",
  /check/.test(await promotionOf("20", fixedPrices) ?? "") && /check/.test(await promotionOf("null", "null") ?? "")
  && (await promotionOf("20", "null")) === null);
check("a promotion with prices discounts the first months of monthly billing alone",
  /check/.test(await promotionOf("null", fixedPrices, "'{lite,plus}'", "'{month,year}'") ?? "")
  && /check/.test(await promotionOf("null", fixedPrices, "'{lite,plus}'", "'{year}'", "null") ?? ""));
const fixedPromotion = (await one("select id from promotions where prices is not null limit 1")).id;
check("a fixed-price promotion's Coupon names its plan and the amount it takes off, and a percent one's neither",
  (await refused("insert into promotion_coupons (stripe_coupon, promotion_id, interval, plan_id, amount_off) values ('c-1',$1,'month','lite',1000)", [fixedPromotion])) === null
  && /check/.test(await refused("insert into promotion_coupons (stripe_coupon, promotion_id, interval, plan_id) values ('c-2',$1,'month','lite')", [fixedPromotion]) ?? "")
  && /check/.test(await refused("insert into promotion_coupons (stripe_coupon, promotion_id, interval, plan_id, amount_off) values ('c-3',$1,'month','lite',0)", [fixedPromotion]) ?? ""));
await db.exec("delete from promotion_coupons; delete from promotions");
const dues = "array[now(), now() + interval '1 month', now() + interval '2 months']::timestamptz[]";
const planned = await one(`select moody_plan_invoice($1,'sub_o','in_o1',31500,10500,${dues},'plus',2) n`, [O]);
check("an annual invoice grants its first month now and writes the rest as rows",
  planned.n === 10500 && (await one("select credits from profiles where id=$1", [O])).credits === 10500
  && (await one("select count(*)::int n, sum(credits)::int c from plan_grants where invoice='in_o1'")).c === 21000, planned);
check("the same invoice is planned once", (await one(`select moody_plan_invoice($1,'sub_o','in_o1',31500,10500,${dues},'plus',2) n`, [O])).n === null);
const replanned = await one(`select moody_plan_invoice($1,'sub_o','in_o2',23500,22000,${dues},'ultra',2) n`, [O]);
check("a new invoice of the subscription voids its pending rows into its pool, the shortfall off the first month",
  replanned.n === 500 && (await one("select count(*)::int n from plan_grants where invoice='in_o1' and voided_at is not null")).n === 2
  && (await one("select string_agg(credits::int::text, ',' order by month) s from plan_grants where invoice='in_o2'")).s === "22000,22000", replanned);
await db.exec("update plan_grants set due_at = now() - interval '1 minute' where invoice = 'in_o2' and month = 1");
const dueRow = (await one("select id from plan_grants where invoice='in_o2' and month=1")).id;
check("a due row is granted once, under the invoice and its month",
  (await one("select moody_grant_plan_row($1) n", [dueRow])).n === 22000 && (await one("select moody_grant_plan_row($1) n", [dueRow])).n === 0
  && (await one("select count(*)::int n from credit_ledger where reference='in_o2:1'")).n === 1);
check("a row not yet due is not granted",
  (await one("select moody_grant_plan_row(id) n from plan_grants where invoice='in_o2' and month=2")).n === 0);
const perk = (await one(`insert into perks (name, headline, model, model_label, endpoints, unit, plan_ids, days, day_cap, period_cap, starts_at, ends_at, unit_usd)
  values ('p','p','m','M','{fal-ai/m}','image','{plus}',30,2,3,now()-interval '1 minute',now()+interval '1 day',0.1) returning id`)).id;
const roomOf = async (endpoint: string) => (await one("select moody_perk_room($1,$2) r", [O, endpoint])).r as Row | null;
const planless = await roomOf("fal-ai/m");
await db.exec(`update profiles set plan='lite', plan_status='active' where id='${O}'`);
check("a perk gives no room to an account without a plan, or on another plan", planless === null && (await roomOf("fal-ai/m")) === null, planless);
await db.exec(`update profiles set plan='plus', plan_status='active' where id='${O}'`);
check("an endpoint's room is read in one call, with its perk and unit",
  JSON.stringify(await roomOf("fal-ai/m")) === JSON.stringify({ perk, room: 2, unit: "image" }) && (await roomOf("fal-ai/other")) === null,
  await roomOf("fal-ai/m"));
const hold = async (units: string, cost: number, reference: string) =>
  (await one("select moody_perk_hold($1,'fal-ai/m',$2::jsonb,$3,$4) r", [O, units, cost, reference])).r as Row | null;
const firstHold = await hold('{"image": 2}', 0.2, "h-1");
const secondHold = await hold('{"image": 1}', 0.1, "h-2");
check("a call holds room before it runs, and a second call meanwhile finds none left",
  firstHold?.held === 2 && firstHold?.wanted === 2 && secondHold?.held === 0 && (await roomOf("fal-ai/m"))?.room === 0
  && (await one("select count(*)::int n from perk_holds")).n === 1, [firstHold, secondHold]);
await one("select moody_perk_release('h-1') r");
check("a call that ends uncharged gives its room back", (await roomOf("fal-ai/m"))?.room === 2);
check("a call takes room by its cost over the perk's unit cost where that is more",
  (await hold('{"image": 1}', 0.25, "h-3"))?.wanted === 2.5 && (await one("select moody_perk_release('h-3') r")) !== null);
const perkBefore = (await one("select credits from profiles where id=$1", [O])).credits as number;
await hold('{"image": 1}', 0.1, "g-1");
const freeCharge = await one(`select moody_perk_charge($1,'fal-ai/m','{"image": 1}'::jsonb,14,'images',0.1,null,'g-1') r`, [O]);
check("a covered generation within the room is free, recorded with what it cost, and takes its hold",
  (freeCharge.r as Row).charged === 0 && (freeCharge.r as Row).free_units === 1 && (freeCharge.r as Row).perk === perk
  && (await one("select credits from perk_usage where reference='g-1'")).credits === 14
  && (await one("select count(*)::int n from perk_holds")).n === 0, freeCharge);
const split = await one(`select moody_perk_charge($1,'fal-ai/m','{"image": 3}'::jsonb,42,'images',0.3,null,'g-2') r`, [O]);
check("past the day's cap the rest of the call is charged at its share",
  (split.r as Row).free_units === 1 && (split.r as Row).charged === 28
  && (await one("select credits from profiles where id=$1", [O])).credits === perkBefore - 28, split);
check("a charge retried under its reference is taken once",
  ((await one(`select moody_perk_charge($1,'fal-ai/m','{"image": 3}'::jsonb,42,'images',0.3,null,'g-2') r`, [O])).r as Row).charged === 0
  && (await one("select credits from profiles where id=$1", [O])).credits === perkBefore - 28);
check("another endpoint is never free",
  ((await one(`select moody_perk_charge($1,'fal-ai/other','{"image": 1}'::jsonb,14,'images',0.1,null,'g-3') r`, [O])).r as Row).charged === 14);
await db.exec(`insert into perks (name, headline, model, model_label, endpoints, unit, plan_ids, days, day_cap, period_cap, starts_at, ends_at, unit_usd)
  values ('q','q','n','N','{fal-ai/n}','image','{plus}',30,3,3,now()-interval '1 minute',now()+interval '1 day',0.1)`);
const dear = (await one(`select moody_perk_charge($1,'fal-ai/n','{"image": 1}'::jsonb,56,'images',0.4,null,'g-4') r`, [O])).r as Row;
check("one image costing four of the perk's units spends three free and charges a quarter", dear.free_units === 3 && dear.charged === 14, dear);
check("no perk can be made without its unit cost",
  /null value|check/.test(await refused(`insert into perks (name, headline, model, model_label, endpoints, unit, plan_ids, days, day_cap, period_cap, starts_at, ends_at)
    values ('r','r','m','M','{fal-ai/m}','image','{plus}',30,2,3,now(),now()+interval '1 day')`) ?? ""));
await db.exec("insert into payment_reversals (invoice, source, kind) values ('in_o3', 'ch_o3', 'refund')");
check("an invoice whose payment was reversed before it was settled plans nothing",
  (await one(`select moody_plan_invoice($1,'sub_o','in_o3',31500,10500,${dues},'plus',2) n`, [O])).n === 0
  && (await one("select count(*)::int n from plan_grants where invoice='in_o3'")).n === 0
  && (await one("select count(*)::int n from credit_ledger where reference='in_o3'")).n === 0);
const indexes = (await db.query<Row>("select indexname from pg_indexes where indexname in ('perk_claims_by_user','perk_usage_by_user','plan_grants_by_user') order by indexname")).rows;
check("an account's claims, perk use, and annual months are indexed by the account",
  JSON.stringify(indexes.map((row) => row.indexname)) === '["perk_claims_by_user","perk_usage_by_user","plan_grants_by_user"]', indexes);

// The weekly allowance: a version's own weekly credits, spent before the extra credits in every charge, a week that
// resets without a job, a perk's free room before the week, and the same answers as before for an account without one.
const weekly = (await db.query<Row>("select plan_id, week_credits from plan_versions where version = 1 order by plan_id")).rows;
check("the versions sold before the allowance give the weekly share of their monthly credits",
  JSON.stringify(weekly) === JSON.stringify([
    { plan_id: "lite", week_credits: 462 }, { plan_id: "plus", week_credits: 2423 }, { plan_id: "ultra", week_credits: 5077 },
  ]), weekly);
check("an effective version's weekly credits never change",
  /plan_version_frozen/.test(await refused("update plan_versions set week_credits = 1 where plan_id = 'lite' and version = 1") ?? ""));
const derivedWeek = await one(`insert into plan_versions (plan_id, version, monthly_cents, credits, effective_at, month_lookup_key, year_lookup_key)
  values ('lite', 7, 2000, 5200, now() + interval '1 day', 'w-m7', 'w-y7') returning week_credits`);
const typedWeek = await one(`insert into plan_versions (plan_id, version, monthly_cents, credits, week_credits, effective_at, month_lookup_key, year_lookup_key)
  values ('lite', 8, 2000, 5200, 900, now() + interval '1 day', 'w-m8', 'w-y8') returning week_credits`);
check("a version written with its monthly credits alone gets their weekly share, and one written with its weekly credits keeps them",
  derivedWeek.week_credits === 1200 && typedWeek.week_credits === 900, [derivedWeek, typedWeek]);
await db.exec("delete from plan_versions where plan_id = 'lite' and version in (7, 8)");
const W = "00000000-0000-0000-0000-0000000000b0", N = "00000000-0000-0000-0000-0000000000b1";
await db.exec(`insert into auth.users values ('${W}','w@x.test'),('${N}','n@x.test')`);
await one("select * from moody_ensure_profile($1,$2,$3)", [W, "w@x.test", 0]);
await one("select * from moody_ensure_profile($1,$2,$3)", [N, "n@x.test", 0]);
const weekOf = async (user: string) => (await one("select moody_week($1) w", [user])).w as Row;
const none = await weekOf(W);
check("an account without an allowance has no week, and its balance is all it may spend",
  none.starts_at === null && none.limit === 0 && none.left === 0 && none.extra === 0, none);
check("a charge without an allowance answers the balance, as before",
  (await one("select moody_charge($1,0,'images',0,null,null) n", [W])).n === 0);
await db.exec(`update profiles set plan = 'plus', plan_status = 'active', credits = 50, week_credits = 100,
  plan_started_at = now() - interval '2 days' where id = '${W}'`);
const fresh = await weekOf(W);
check("an account's week starts when its plan began, whole weeks on, with its allowance whole beside its extra credits",
  fresh.limit === 100 && fresh.used === 0 && fresh.left === 100 && fresh.extra === 50
    && Math.abs(Date.parse(String(fresh.starts_at)) - (Date.now() - 2 * 86400_000)) < 60_000, fresh);
const rowOf = async (reference: string) => one("select delta, allowance from credit_ledger where reference = $1", [reference]);
check("a charge takes the week's allowance first and answers what is left to spend",
  (await one("select moody_charge($1,30,'images',0.1,null,'w-1') n", [W])).n === 120
  && JSON.stringify(await rowOf("w-1")) === JSON.stringify({ delta: 0, allowance: 30 }));
check("a charge past what the week has left takes the rest from the extra credits, and the ledger's row says which",
  (await one("select moody_charge($1,90,'images',0.1,null,'w-2') n", [W])).n === 30
  && JSON.stringify(await rowOf("w-2")) === JSON.stringify({ delta: -20, allowance: 70 }));
check("a charge never takes more than the two hold",
  (await one("select moody_charge($1,100,'images',0.1,null,'w-3') n", [W])).n === 0
  && JSON.stringify(await rowOf("w-3")) === JSON.stringify({ delta: -30, allowance: 0 }));
check("a refund within the week gives the allowance and the extra credits back their parts, once",
  (await one("select moody_refund($1,'w-2') n", [W])).n === 90 && (await one("select moody_refund($1,'w-2') n", [W])).n === 0
  && (await weekOf(W)).left === 70 && (await weekOf(W)).extra === 20);
await db.exec(`update credit_ledger set created_at = now() - interval '3 days' where user_id = '${W}';
  update profiles set plan_started_at = now() - interval '9 days' where id = '${W}'`);
const nextWeek = await weekOf(W);
check("a new week restores the allowance, with nothing of the last one carried over",
  nextWeek.left === 100 && nextWeek.used === 0 && nextWeek.extra === 20, nextWeek);
check("a refund of a charge of a week gone gives back its extra credits and none of its allowance",
  (await one("select moody_refund($1,'w-1') n", [W])).n === 0 && (await one("select moody_refund($1,'w-3') n", [W])).n === 30
  && (await weekOf(W)).left === 100 && (await weekOf(W)).extra === 50);
await one("select moody_charge($1,40,'images',0.1,null,'w-4') n", [W]);
await db.exec(`update profiles set week_credits = 200 where id = '${W}'`);
const raised = await weekOf(W);
check("a larger allowance holds at once, and what the week used still counts", raised.limit === 200 && raised.used === 40 && raised.left === 160, raised);
await db.exec(`update profiles set week_credits = 30 where id = '${W}'`);
const lowered = await weekOf(W);
check("a smaller allowance than the week used leaves nothing of it, and the extra credits stand", lowered.used === 30 && lowered.left === 0
  && lowered.extra === 50, lowered);
await db.exec(`update profiles set week_credits = 200, credits = 0 where id = '${W}'`);
check("a machine is refused where the allowance left and the extra credits do not pay its first minute",
  (await refused("select * from moody_request_session($1,'blender','cpu','auto',161,5)", [W])) === "insufficient_credits");
const weekMachine = await one("select * from moody_request_session($1,'blender','cpu','auto',10,5)", [W]);
await one("select * from moody_session_started($1,'sb-w')", [weekMachine.id]);
await db.exec(`update sessions set charged_until = now() - interval '3 minutes 10 seconds' where id='${weekMachine.id}'`);
check("a machine starts on the allowance left, and its minutes are taken from it",
  (await one("select moody_charge_session($1,false) n", [weekMachine.id])).n === 130
  && JSON.stringify(await one("select delta, allowance from credit_ledger where session_id = $1", [weekMachine.id]))
    === JSON.stringify({ delta: 0, allowance: 30 }));
await one("select * from moody_end_session($1,'idle',false)", [weekMachine.id]);
await db.exec(`update credit_ledger set created_at = now() - interval '3 days' where user_id = '${W}';
  update profiles set week_credits = 100, credits = 10 where id = '${W}'`);
const weekPerk = (await one(`insert into perks (name, headline, model, model_label, endpoints, unit, plan_ids, days, day_cap, period_cap, starts_at, ends_at, unit_usd)
  values ('w','w','w','W','{fal-ai/w}','image','{plus}',30,1,5,now()-interval '1 minute',now()+interval '1 day',0.1) returning id`)).id;
const perkFirst = (await one(`select moody_perk_charge($1,'fal-ai/w','{"image": 3}'::jsonb,42,'images',0.3,null,'w-p1') r`, [W])).r as Row;
check("a perk's free room is spent first, and the rest of the call from the week's allowance",
  perkFirst.perk === weekPerk && perkFirst.free_units === 1 && perkFirst.charged === 28 && perkFirst.left === 82
  && JSON.stringify(await rowOf("w-p1")) === JSON.stringify({ delta: 0, allowance: 28 })
  && (await one("select credits from perk_usage where reference = 'w-p1'")).credits === 14, perkFirst);
const perkAfter = (await one(`select moody_perk_charge($1,'fal-ai/w','{"image": 9}'::jsonb,126,'images',0.9,null,'w-p2') r`, [W])).r as Row;
check("past the perk's room, the week's allowance and then the extra credits pay, never past the two",
  perkAfter.free_units === 0 && perkAfter.charged === 82 && perkAfter.left === 0
  && JSON.stringify(await rowOf("w-p2")) === JSON.stringify({ delta: -10, allowance: 72 }), perkAfter);
check("what a perk covered never counts against the week", (await weekOf(W)).used === 100);
const perkAgain = (await one(`select moody_perk_charge($1,'fal-ai/w','{"image": 9}'::jsonb,126,'images',0.9,null,'w-p2') r`, [W])).r as Row;
check("a perk charge retried under its reference is taken once, and answers what is left to spend",
  perkAgain.charged === 0 && perkAgain.left === 0 && perkAgain.perk === null, perkAgain);
await db.exec(`update credit_ledger set created_at = now() - interval '8 days' where user_id = '${W}';
  update profiles set week_credits = 100, credits = 10 where id = '${W}'`);
const settle = `select moody_settle_fal_job($1,30,'images',0.1,null,'w-d1',null,'{}'::jsonb,false) r`;
const durable = (await one(settle, [W])).r as Row;
check("a durable job's settlement counts what it charged from the allowance and the extra credits together",
  durable.charged === 30 && JSON.stringify(await rowOf("w-d1")) === JSON.stringify({ delta: 0, allowance: 30 }), durable);
const durableAgain = (await one(settle, [W])).r as Row;
check("and settled again under its reference charges nothing", durableAgain.charged === 0 && durableAgain.duplicate === true, durableAgain);
await db.exec(`insert into perks (name, headline, model, model_label, endpoints, unit, plan_ids, days, day_cap, period_cap, starts_at, ends_at, unit_usd, new_subscribers_only)
  values ('n','n','v','V','{fal-ai/v}','image','{plus}',30,1,5,now()-interval '1 minute',now()+interval '1 day',0.1,true)`);
await db.exec(`update profiles set plan = 'plus', plan_status = 'active', plan_started_at = now() where id = '${N}'`);
const newRoom = (await one("select moody_perk_room($1,'fal-ai/v') r", [N])).r as Row | null;
await db.exec(`update profiles set plan_started_at = now() - interval '1 day' where id = '${N}'`);
const oldRoom = (await one("select moody_perk_room($1,'fal-ai/v') r", [N])).r as Row | null;
check("a perk for new subscribers is not given to one whose subscription began before it, or who drew on a week before it",
  newRoom?.room === 1 && oldRoom === null && (await one("select moody_perk_room($1,'fal-ai/v') r", [W])).r === null, [newRoom, oldRoom]);

// A ChatGPT plan's connection: one row per account, and one refresh at a time of one token set, on the database's clock.
check("an account is not marked to connect its own ChatGPT plan until an operator marks it",
  (await one("select chatgpt_plan from profiles where id=$1", [A])).chatgpt_plan === false);
await db.exec(`insert into chatgpt_connections (user_id, host_id, client_id, credentials_encrypted, version) values ('${A}', 'urn:uuid:h', 'app_1', 'gAAAA-plan', 3)`);
check("a connection starts with no lease and no models", (await one("select refreshing_until, models::text m from chatgpt_connections where user_id=$1", [A])).refreshing_until === null
  && (await one("select models::text m from chatgpt_connections where user_id=$1", [A])).m === "[]");
check("a refresh of another version claims nothing", (await one("select moody_chatgpt_claim($1, 2, 60) ok", [A])).ok === false);
check("a refresh of the stored version claims the lease", (await one("select moody_chatgpt_claim($1, 3, 60) ok", [A])).ok === true
  && (await one("select refreshing_until > now() ok from chatgpt_connections where user_id=$1", [A])).ok === true);
check("a second claim while the lease holds claims nothing", (await one("select moody_chatgpt_claim($1, 3, 60) ok", [A])).ok === false);
await db.exec(`update chatgpt_connections set refreshing_until = now() - interval '1 second' where user_id='${A}'`);
check("a lease that ran out is claimed again", (await one("select moody_chatgpt_claim($1, 3, 60) ok", [A])).ok === true);
check("another account's row is never claimed", (await one("select moody_chatgpt_claim($1, 3, 60) ok", [B])).ok === false);
check("an account has one connection", /duplicate key/.test(await refused(`insert into chatgpt_connections (user_id, host_id) values ('${A}', 'urn:uuid:other')`) ?? ""));

// An account's memory: its switches, its notes and skills within their bounds and caps, and both going with the account.
{
  const prof = await one("select memory_on, preferences from profiles where id=$1", [A]);
  check("an account starts with memory on and no preferences", prof.memory_on === true && prof.preferences === "", prof);
  check("a project starts using memory", (await one("select memory from projects where id=$1", [pa.id])).memory === true);
  const marks = await one("select outside_content, memory_block, memory_block_at from projects where id=$1", [pa.id]);
  check("a project starts with no outside content and no memory block sent",
    marks.outside_content === false && marks.memory_block === null && marks.memory_block_at === null, marks);
  /**
   * The id of a session's last compaction, as a turn reads it to know whether its memory block may be gone.
   * @param session The session.
   * @returns The id, or 0 where the session has none.
   */
  const compacted = async (session: string): Promise<number> =>
    Number((await one("select moody_transcript_compacted($1,'-work',$2,'') n", [pa.id, session])).n);
  await one("select moody_append_transcript($1,'-work','s-mem','',$2)", [pa.id, [{ uuid: "m-1", type: "user" }]]);
  check("a session never compacted has no compaction", await compacted("s-mem") === 0);
  await one("select moody_append_transcript($1,'-work','s-mem','',$2)", [pa.id, [{ uuid: "m-2", type: "compaction", summary: "s" }]]);
  const first = await compacted("s-mem");
  await one("select moody_append_transcript($1,'-work','s-mem','',$2)", [pa.id, [{ uuid: "m-3", type: "user" }]]);
  check("the Moody loop's compaction is found, and a message after it changes nothing", first > 0 && await compacted("s-mem") === first);
  await one("select moody_append_transcript($1,'-work','s-mem','',$2)", [pa.id, [{ uuid: "m-4", type: "system", subtype: "compact_boundary" }]]);
  check("Claude Code's compaction after it is found as a later one", await compacted("s-mem") > first);
  await one("select moody_append_transcript($1,'-work','s-mem','subagents/agent-1',$2)", [pa.id, [{ uuid: "m-5", type: "compaction" }]]);
  check("a subagent's compaction and another session's are not the session's", await compacted("s-mem") > first
    && Number((await one("select moody_transcript_compacted($1,'-work','s-mem','subagents/agent-1') n", [pa.id])).n) > await compacted("s-mem")
    && await compacted("s-1") === 0);
  await db.exec(`update projects set outside_content = true where id='${pa.id}'`);
  await db.exec(`update projects set outside_content = false where id='${pa.id}'`);
  check("a project that took in outside content keeps the mark",
    (await one("select outside_content from projects where id=$1", [pa.id])).outside_content === true);
  check("a memory block is kept as its sha-256 hash",
    /check/.test(await refused(`update projects set memory_block = 'short' where id='${pa.id}'`) ?? "")
    && (await refused(`update projects set memory_block = repeat('a', 64) where id='${pa.id}'`)) === null);
  await db.exec(`update projects set memory_block = null where id='${pa.id}'`);
  check("preferences stop at 4000 characters",
    /check/.test(await refused(`update profiles set preferences = repeat('x', 4001) where id='${A}'`) ?? "")
    && (await refused(`update profiles set preferences = repeat('x', 4000) where id='${A}'`)) === null);
  await db.exec(`update profiles set preferences = '' where id='${A}'`);
  const save = async (user: string, id: string | null, kind: string, text: string, project: string | null = null): Promise<Row> =>
    (await one("select moody_save_memory($1,$2,$3,$4,'agent',$5) r", [user, id, kind, text, project])).r as Row;
  const kept = await save(A, null, "preference", "No stock music.", pa.id as string);
  const note = kept.memory as Row;
  check("a new note is kept with its project and no previous", note.kind === "preference" && note.project_id === pa.id && kept.previous === null, kept);
  const changed = await save(A, note.id as string, "correction", "No stock music, ever.");
  check("a change answers the note and what it was", (changed.memory as Row).text === "No stock music, ever."
    && JSON.stringify(changed.previous) === '{"kind":"preference","text":"No stock music."}', changed);
  check("another account's note is no note of this one", (await refused("select moody_save_memory($1,$2,'fact','Mine.','agent',null)", [B, note.id])) === "no_memory");
  check("a project that is not the account's is not recorded", ((await save(A, null, "fact", "Elsewhere.", pb.id as string)).memory as Row).project_id === null);
  for (const [why, kind, text] of [["a kind it knows", "wish", "A wish."], ["some text", "fact", ""], ["text that is not blank", "fact", "   "],
    ["at most 500 characters", "fact", "x".repeat(501)]]) {
    check(`a note has ${why}`, /check/.test(await refused("select moody_save_memory($1,null,$2,$3,'agent',null)", [A, kind, text]) ?? ""));
  }
  const before = (await one("select count(*)::int n from account_memories where user_id=$1", [A])).n;
  const again = await save(A, null, "fact", "  no STOCK   music,\never. ");
  check("a new note whose text the account keeps answers the kept one and adds no row",
    again.existing === true && (again.memory as Row).id === note.id && (again.memory as Row).kind === "correction"
    && (await one("select count(*)::int n from account_memories where user_id=$1", [A])).n === before, again);
  for (const [how, text] of [["without its closing period", "No stock music, ever"], ["with a no-break space", "No stock\u00a0music, ever."],
    ["with a zero-width space", "No stock mu\u200bsic, ever."], ["closed another way", "No stock music, ever!"]]) {
    const same = await save(A, null, "decision", text);
    check(`the kept text ${how} is the kept note`, same.existing === true && (same.memory as Row).id === note.id, same);
  }
  check("a note new to the account says it is new", (await save(A, null, "fact", "A new fact.")).existing === false);
  await db.exec(`delete from account_memories where user_id='${A}' and text='A new fact.'`);
  check("the same text is each account's own", (await save(B, null, "fact", "No stock music, ever.")).existing === false);
  await db.exec(`delete from account_memories where user_id='${B}'`);
  check("a note's origin is the agent or the person", /check/.test(await refused("select moody_save_memory($1,null,'fact','A fact.','page',null)", [A]) ?? ""));
  await db.exec(`insert into account_memories (user_id, kind, text, origin) select '${A}', 'fact', 'Note ' || n, 'person' from generate_series(1, 198) n`);
  check("an account keeps 200 notes and no more", (await refused("select moody_save_memory($1,null,'fact','One more.','agent',null)", [A])) === "memory_cap"
    && (await one("select count(*)::int n from account_memories where user_id=$1", [A])).n === 200);
  check("a change at the cap goes through", (await refused("select moody_save_memory($1,$2,'fact','Changed.','agent',null)", [A, note.id])) === null);
  check("the cap is each account's", (await refused("select moody_save_memory($1,null,'fact','Bob''s.','agent',null)", [B])) === null);
  check("no profile, no note", (await refused("select moody_save_memory($1,null,'fact','A fact.','agent',null)", ["00000000-0000-0000-0000-0000000000ff"])) === "no_profile");

  const skill = (await one("select moody_save_skill($1,'weekly-reel','Cut a reel.','1. Gather.',false,'person') r", [A])).r as Row;
  check("a skill is kept with its switch", skill.name === "weekly-reel" && skill.enabled === false, skill);
  const replaced = (await one("select moody_save_skill($1,'weekly-reel','Cut the reel.','2. Cut.',null,'agent') r", [A])).r as Row;
  check("a skill of the same name is replaced in place, its switch kept", replaced.id === skill.id && replaced.body === "2. Cut." && replaced.enabled === false, replaced);
  check("an account names a skill once", /duplicate key/.test(await refused(`insert into account_skills (user_id, name, description, body, origin) values ('${A}', 'weekly-reel', 'd', 'b', 'person')`) ?? ""));
  for (const [why, name, description, body] of [["a name of its shape", "Weekly", "d", "b"], ["a name of two characters or more", "a", "d", "b"],
    ["a name of 40 at most", "a".repeat(41), "d", "b"], ["a description", "s-one", "", "b"], ["a description of 300 at most", "s-two", "x".repeat(301), "b"],
    ["a body", "s-three", "d", ""], ["a body of 20000 at most", "s-four", "d", "x".repeat(20001)]]) {
    check(`a skill has ${why}`, /check/.test(await refused("select moody_save_skill($1,$2,$3,$4,null,'person')", [A, name, description, body]) ?? ""));
  }
  await db.exec(`insert into account_skills (user_id, name, description, body, origin) select '${A}', 'skill-' || n, 'd', 'b', 'person' from generate_series(1, 29) n`);
  check("an account keeps 30 skills and no more", (await refused("select moody_save_skill($1,'one-more','d','b',null,'agent')", [A])) === "skill_cap");
  check("a replacement at the cap goes through", (await refused("select moody_save_skill($1,'skill-1','d2','b',null,'agent')", [A])) === null);

  const E = "00000000-0000-0000-0000-00000000000e";
  await db.exec(`insert into auth.users values ('${E}','e@x.test')`);
  await one("select * from moody_ensure_profile($1,$2,$3)", [E, "e@x.test", 0]);
  const pe = await one("insert into projects (user_id,name,discipline) values ($1,'Gone','media') returning *", [E]);
  await save(E, null, "fact", "Kept past its project.", pe.id as string);
  await db.exec(`delete from projects where id='${pe.id}'`);
  check("a note outlives the project it was written in", (await one("select project_id from account_memories where user_id=$1", [E])).project_id === null);
  await one("select moody_save_skill($1,'gone','d','b',null,'person')", [E]);
  await db.exec(`delete from auth.users where id='${E}'`);
  check("an account's notes and skills go with it", (await one("select count(*)::int n from account_memories where user_id=$1", [E])).n === 0
    && (await one("select count(*)::int n from account_skills where user_id=$1", [E])).n === 0);
}

// Where an account came from: one row an account, held to its bounds, going with the account.
{
  const S = "00000000-0000-0000-0000-0000000000d5";
  await db.exec(`insert into auth.users values ('${S}','s@x.test')`);
  const kept = await one(
    "insert into signup_sources (user_id, referrer, utm_source, landing, answer, detail) values ($1,'youtube.com','yt','/films','friend','my sister') returning *",
    [S],
  );
  check("a sign-up source starts unskipped and unanswered in time, made now", kept.skipped === false && kept.answered_at === null
    && kept.created_at instanceof Date, kept);
  check("an account has one sign-up source", /duplicate key/.test(await refused("insert into signup_sources (user_id) values ($1)", [S]) ?? ""));
  for (const [why, column, value] of [["a referrer of 253 at most", "referrer", "a".repeat(254)], ["a tag of 100 at most", "utm_campaign", "c".repeat(101)],
    ["a ref of 100 at most", "ref", "r".repeat(101)], ["a landing of 200 at most", "landing", "/" + "l".repeat(200)],
    ["a landing that is a path", "landing", "films"], ["an answer of 40 at most", "answer", "a".repeat(41)],
    ["a detail of 200 at most", "detail", "d".repeat(201)]]) {
    check(`a sign-up source has ${why}`, /check/.test(await refused(`update signup_sources set ${column} = $2 where user_id = $1`, [S, value]) ?? ""));
  }
  check("a detail is kept only beside an answer", /check/.test(await refused("update signup_sources set answer = null where user_id = $1", [S]) ?? ""));
  await db.exec(`delete from auth.users where id='${S}'`);
  check("an account's sign-up source goes with it", (await one("select count(*)::int n from signup_sources where user_id=$1", [S])).n === 0);
}

// The mail sent: one row a template and key, held to its bounds, going with the account.
{
  const M = "00000000-0000-0000-0000-0000000000d6";
  await db.exec(`insert into auth.users values ('${M}','m@x.test')`);
  const claimed = await one("insert into mail_sends (user_id, template, key) values ($1,'welcome',$2) returning *", [M, M]);
  check("a mail starts claimed, not sent", claimed.status === "claimed" && claimed.sent_at === null && claimed.provider_id === null, claimed);
  check("a template and key are claimed once", /duplicate key/.test(await refused("insert into mail_sends (user_id, template, key) values ($1,'welcome',$2)", [M, M]) ?? ""));
  check("the same key under another template is its own mail",
    (await refused("insert into mail_sends (user_id, template, key) values ($1,'payment_received',$2)", [M, M])) === null);
  for (const [why, column, value] of [["a status of the three", "status", "queued"], ["a template of 40 at most", "template", "t".repeat(41)],
    ["a key of 255 at most", "key", "k".repeat(256)], ["a provider id of 100 at most", "provider_id", "p".repeat(101)],
    ["an error of 300 at most", "error", "e".repeat(301)]]) {
    check(`a mail has ${why}`, /check/.test(await refused(`update mail_sends set ${column} = $2 where user_id = $1 and template = 'welcome'`, [M, value]) ?? ""));
  }
  await db.exec(`delete from auth.users where id='${M}'`);
  check("an account's mail goes with it", (await one("select count(*)::int n from mail_sends where user_id=$1", [M])).n === 0);
}

// Work for people who are away: claimed by the database once due, within the day's limit and the deployment's brake,
// and charged once, in the transaction that writes its message and a take's card.
{
  const V = "00000000-0000-0000-0000-0000000000a9";
  await db.exec(`insert into auth.users values ('${V}','v@x.test')`);
  await one("select * from moody_ensure_profile($1,$2,$3)", [V, "v@x.test", 1000]);
  const pv = await one("insert into projects (user_id,name,discipline) values ($1,'Keeper','media') returning *", [V]);
  for (const words of ['one', 'two']) {
    await db.exec(`insert into project_events (project_id,kind,data) values ('${pv.id}','user_message','{"text":"${words}"}')`);
  }
  const due = async (settings = "{}"): Promise<void> => {
    await db.query(`update profiles set last_seen_at = now() - interval '2 hours', away_next_at = now() - interval '1 minute',
      settings = $2::jsonb where id = $1`, [V, settings]);
  };
  const claim = async (brake = 500): Promise<Row[]> => (await db.query<Row>(
    `select * from moody_claim_away(3, 60, 7, 2, 0.1, 0.01, '{"1":50,"5":100}'::jsonb, 30, 0.007, $1, 1800, 120, true, '1')`,
    [brake])).rows;
  const finish = async (id: unknown, status: string, card: string | null = null): Promise<Row> => (await one(
    `select moody_finish_away($1, $2, 0.2, '{"text":"hi"}'::jsonb, $3::jsonb, null, 20, 0.1, 40, 0.1, 120) r`,
    [id, status, card])).r as Row;
  await due();
  check("the deployment's brake leaves a visit due", (await claim(0.01)).length === 0
    && (await one("select away_next_at from profiles where id=$1", [V])).away_next_at !== null);
  await due('{"away_work": false}');
  check("a visit is not claimed with the setting off", (await claim()).length === 0);
  await due();
  const [first] = await claim();
  check("a due visit is claimed once, holding what its level's crew may cost",
    first?.project_id === pv.id && first.held === 50 && first.level === '1', first);
  await due();
  check("an account has one visit under way", (await claim()).length === 0);
  const delivered = await finish(first.id, 'delivered', '{"ui_id":"t1","waits":true,"kind":"take"}');
  const rows = (await db.query<Row>("select reason, allowance - delta as taken from credit_ledger where reference like $1",
    [`away:${String(first.id)}:%`])).rows;
  check("a delivered visit is charged never past what it held",
    delivered.credits === 50 && rows.map((r) => r.taken).sort().join() === "20,30", { delivered, rows });
  const events = (await db.query<Row>("select kind, data from project_events where project_id=$1 and kind in ('away','ui') order by id",
    [pv.id])).rows;
  check("its message says the charge, and the take's card follows it",
    events.map((e) => e.kind).join() === "away,ui" && (events[0].data as Row).credits === 50, events);
  check("the card then waits for the person", (await one("select attention from projects where id=$1", [pv.id])).attention === "input");
  await finish(first.id, 'delivered');
  check("a second close charges nothing more",
    (await one("select count(*)::int n from credit_ledger where reference like $1", [`away:${String(first.id)}:%`])).n === 2);
  await due('{"away_budget": "1"}');
  const [second] = await claim();
  check("what was charged counts against the day's limit", second?.held === 50, second);
  await db.exec(`insert into project_events (project_id,kind,data) values ('${pv.id}','user_message','{"text":"wait"}')`);
  check("a message since the claim overtakes the visit and charges nothing",
    (await finish(second.id, 'delivered')).status === "overtaken"
    && (await one("select count(*)::int n from credit_ledger where user_id=$1 and reference like 'away:%'", [V])).n === 2);
  await db.query("update away_runs set credits = 80 where id = $1", [first.id]);
  await due();
  check("the day's limit spent leaves nothing to claim", (await claim()).length === 0);
  await due('{"away_budget": "5"}');
  const [third] = await claim();
  check("a limit raised in the day applies at once", third?.held === 100, third);
  await finish(third.id, 'passed');
  await due('{"away_budget": "5"}');
  check("a project whose visit passed waits for the person to write", (await claim()).length === 0);
  await db.exec("set role anon");
  check("a browser's keys reach no visit", /permission denied/.test(await refused("select count(*) from away_runs") ?? "")
    && /permission denied/.test(await refused(`select moody_finish_away('${V}','passed',0,null,null,null,0,0,0,0,1)`) ?? ""));
  await db.exec("reset role");
}

// Scheduled tasks: a slot claimed once into a turn whose message is not the person's, and closed once.
{
  const S = "00000000-0000-0000-0000-0000000000b9", T = "00000000-0000-0000-0000-0000000000ba";
  await db.exec(`insert into auth.users values ('${S}','s@x.test'),('${T}','t@x.test')`);
  await one("select * from moody_ensure_profile($1,$2,$3)", [S, "s@x.test", 1000]);
  await one("select * from moody_ensure_profile($1,$2,$3)", [T, "t@x.test", 1000]);
  const ps = await one("insert into projects (user_id,name,discipline) values ($1,'Poster','media') returning *", [S]);
  const project = async (): Promise<Row> => one("select * from projects where id=$1", [ps.id]);
  const task = async (repeats: string | null, due = "now() - interval '1 minute'"): Promise<Row> => one(
    `insert into scheduled_tasks (user_id,project_id,title,instructions,repeats,timezone,run_at,next_run_at,made_by,may_post)
     values ($1,$2,'Post','Post the teaser.',$3::jsonb,'UTC',${due},${due},'person','["x"]') returning *`, [S, ps.id, repeats]);
  const claim = async (id: unknown, due: unknown, next: string | null = null): Promise<Row | null> =>
    (await one("select moody_claim_scheduled($1,$2,$3,120) r", [id, due, next])).r as Row | null;
  const close = async (run: unknown, status: string): Promise<Row> =>
    (await one("select moody_close_scheduled($1,$2,'why','said','[]'::jsonb,1.5,3) r", [run, status])).r as Row;
  const skip = async (id: unknown, due: unknown, next: string | null, status = "missed"): Promise<Row | null> =>
    (await one("select moody_skip_scheduled($1,$2,$3,$4,'why',3) r", [id, due, next, status])).r as Row | null;
  const end = async (turn: unknown): Promise<void> => { await db.query("select moody_end_turn($1,$2)", [ps.id, turn]); };

  await db.exec(`insert into project_events (project_id,kind,data) values ('${ps.id}','ask','{"question":"which?"}')`);
  const once = await task(null);
  const busy = await one("select moody_begin_turn($1,$2,'hi',120) turn", [ps.id, S]);
  check("a busy project waits", await claim(once.id, once.next_run_at) === null
    && (await one("select count(*)::int n from scheduled_runs where task_id=$1", [once.id])).n === 0);
  await end(busy.turn);
  await db.query("update projects set attention = 'input' where id=$1", [ps.id]);
  check("a slot read at another time is not claimed", await claim(once.id, new Date(0).toISOString()) === null);
  const first = await claim(once.id, once.next_run_at);
  check("a due slot is claimed into a turn", first !== null && (await project()).turn_id === first.turn_id, first);
  const opened = await one("select data from project_events where turn_id=$1 and kind='user_message'", [first?.turn_id]);
  const scheduled = (opened.data as Row).scheduled as Row;
  check("whose message says it was scheduled, with what it may do", (opened.data as Row).text === "Post the teaser."
    && scheduled.run_id === first?.run_id && JSON.stringify(scheduled.may_post) === '["x"]', opened);
  check("a scheduled message leaves the question asked", (await project()).attention === "input", (await project()).attention);
  check("a one-off is done once claimed, and never claimed again", (await one("select status from scheduled_tasks where id=$1", [once.id])).status === "done"
    && await claim(once.id, once.next_run_at) === null);
  const social = "00000000-0000-0000-0000-000000000051";
  const post = async (run: unknown): Promise<unknown> => (await one("select moody_scheduled_post($1,$2) r", [run, social])).r;
  check("a run posts once to a social", await post(first?.run_id) === true && await post(first?.run_id) === false);
  await db.query("select moody_scheduled_link($1,$2::jsonb)", [ps.id, '{"kind":"post","url":"u"}']);
  await end(first?.turn_id);
  check("and its turn's end leaves the question asked", (await project()).attention === "input", (await project()).attention);
  check("a running run keeps the links of its turn",
    ((await one("select links from scheduled_runs where id=$1", [first?.run_id])).links as unknown[]).length === 1);
  check("a run closes once", (await close(first?.run_id, "done")).closed === true && (await close(first?.run_id, "failed")).closed === false
    && (await one("select status from scheduled_runs where id=$1", [first?.run_id])).status === "done");
  check("a closed run posts nowhere", await post(first?.run_id) === false);

  const daily = await task('{"every":"day","at":"09:00"}');
  const run = await claim(daily.id, daily.next_run_at, new Date(Date.now() + 86_400_000).toISOString());
  await db.query("select moody_scheduled_link($1,$2::jsonb)", [ps.id, '{"kind":"post","url":"u"}']);
  await db.query("select moody_stop_turn($1,$2,120)", [ps.id, S]);
  const stopped = await one("select stopped, links from scheduled_runs where id=$1", [run?.run_id]);
  check("a stop marks the run, and a link is kept while it runs", stopped.stopped === true && (stopped.links as unknown[]).length === 1, stopped);
  await end(run?.turn_id);
  check("a failure counts", (await close(run?.run_id, "failed")).paused === false
    && (await one("select failures from scheduled_tasks where id=$1", [daily.id])).failures === 1);
  for (const [n, days] of [[2, 1], [3, 2]]) {
    const at = new Date(Date.now() - days * 3_600_000).toISOString();
    await db.query("update scheduled_tasks set next_run_at=$2 where id=$1", [daily.id, at]);
    const skipped = await skip(daily.id, at, new Date(Date.now() + 86_400_000).toISOString());
    check(`a missed slot is recorded (${n})`, skipped !== null && skipped.paused === (n === 3), skipped);
    check("once", await skip(daily.id, at, null) === null);
  }
  const paused = await one("select * from scheduled_tasks where id=$1", [daily.id]);
  check("three failures in a row pause a repeating task", paused.status === "paused" && paused.paused_reason === "failing" && paused.next_run_at === null, paused);
  await db.query("update scheduled_tasks set asked_at = now() where id=$1", [daily.id]);
  const asked = await one("select asked_at from scheduled_tasks where id=$1", [daily.id]);
  const now = await claim(daily.id, asked.asked_at);
  check("a run asked for now claims even a paused task, which stays paused", now !== null
    && (await one("select status from scheduled_tasks where id=$1", [daily.id])).status === "paused", now);
  await end(now?.turn_id);
  await close(now?.run_id, "needs_you");
  check("a run that did its work resets the count", (await one("select failures from scheduled_tasks where id=$1", [daily.id])).failures === 0);

  const due = await task(null);
  await db.query("update profiles set last_seen_at = now() - interval '2 hours', away_next_at = now(), settings = '{}' where id=$1", [S]);
  check("scheduled messages are no visit's sign that the person wrote", (await db.query(
    `select * from moody_claim_away(3, 60, 7, 2, 0.1, 0.01, '{"1":50}'::jsonb, 30, 0.007, 500, 1800, 120, true, '1')`)).rows
    .every((row) => (row as Row).user_id !== S));
  check("and nothing learns from or searches them", (await one(
    "select count(*)::int n from moody_shared_words where user_id=$1 and data ? 'scheduled'", [S])).n === 0
    && (await one("select count(*)::int n from project_events where project_id=$1 and data ? 'scheduled'", [ps.id])).n as number > 0);
  check("a task reaches no other account's project", await (async (): Promise<boolean> => {
    await db.query("update scheduled_tasks set user_id=$2 where id=$1", [due.id, T]);
    return await claim(due.id, due.next_run_at) === null;
  })());
  await db.exec("set role anon");
  check("a browser's keys reach no scheduled task", /permission denied/.test(await refused("select count(*) from scheduled_tasks") ?? "")
    && /permission denied/.test(await refused("select count(*) from scheduled_runs") ?? "")
    && /permission denied/.test(await refused(`select moody_claim_scheduled('${S}', now(), null, 1)`) ?? "")
    && /permission denied/.test(await refused(`select moody_scheduled_post('${S}', '${S}')`) ?? "")
    && /permission denied/.test(await refused(`select moody_close_scheduled('${S}','done',null,null,null,0,3)`) ?? "")
    && /permission denied/.test(await refused(`select moody_skip_scheduled('${S}',now(),null,'missed','',3)`) ?? "")
    && /permission denied/.test(await refused(`select moody_scheduled_link('${S}','{}')`) ?? ""));
  await db.exec("reset role");
  await db.query("delete from projects where id=$1", [ps.id]);
  check("a project's tasks and runs go with it", (await one("select count(*)::int n from scheduled_tasks where project_id=$1", [ps.id])).n === 0
    && (await one("select count(*)::int n from scheduled_runs where project_id=$1", [ps.id])).n === 0);
}

// Growth: the plan, posts, readings, theories, and runs, the claims two workers could race for, and the caps of a run.
{
  const G = "00000000-0000-0000-0000-0000000000b7";
  await db.exec(`insert into auth.users values ('${G}','g@x.test')`);
  await one("select * from moody_ensure_profile($1,$2,$3)", [G, "g@x.test", 1000]);
  const pg = await one("insert into projects (user_id,name,discipline) values ($1,'Channel','media') returning *", [G]);
  const lanes = JSON.stringify([{ name: "Suspense", note: "" }]);
  const planWith = `insert into growth_plans (project_id, objective, metric, networks, lanes, posts_per_week, credits_per_week, mode)
    values ($1,'More views',$2,$3,$4::jsonb,$5,100,'auto')`;
  check("a growth plan with another metric, no network, no lane, or no posts is refused",
    /check constraint/.test(await refused(planWith, [pg.id, "likes", ["tiktok"], lanes, 2]) ?? "")
    && /check constraint/.test(await refused(planWith, [pg.id, "views", [], lanes, 2]) ?? "")
    && /check constraint/.test(await refused(planWith, [pg.id, "views", ["tiktok"], "[]", 2]) ?? "")
    && /check constraint/.test(await refused(planWith, [pg.id, "views", ["tiktok"], lanes, 0]) ?? ""));
  check("a project keeps one plan", (await refused(planWith, [pg.id, "views", ["tiktok"], lanes, 2])) === null);
  await db.query("update projects set attention = 'done' where id = $1", [pg.id]);
  const claimRun = async (): Promise<unknown> => (await one("select moody_growth_claim_run($1, 120) r", [pg.id])).r;
  const run = await claimRun();
  check("a day's run is claimed once", run !== null && (await claimRun()) === null);
  const turn = (await one("select moody_growth_begin_run($1,$2,'Review',120) r", [run, G])).r;
  const opening = await one("select data from project_events where turn_id = $1 and kind = 'user_message'", [turn]);
  check("a run's turn opens with a message marked as Moody's, which leaves the project's attention as it was",
    (opening.data as Row).from === "growth" && (opening.data as Row).run_id === run
    && (await one("select attention from projects where id = $1", [pg.id])).attention === "done", opening);
  check("a run starts no turn while one runs, and only once",
    (await one("select moody_growth_begin_run($1,$2,'Review',120) r", [run, G])).r === null);
  const allow = async (kind: string, network: string, lane: string, credits = 0, of: unknown = turn): Promise<string> =>
    String((await one(`select moody_growth_allow($1,$2,$3,$4,$5,$6, date_trunc('week', now()), 120) r`,
      [pg.id, of, kind, network, lane, credits])).r);
  check("only the run's own turn may go on, on the plan's networks and lanes",
    await allow("post", "tiktok", "Suspense", 0, pg.id) === "no_run" && await allow("post", "youtube", "Suspense") === "network"
    && await allow("post", "tiktok", "") === "lane" && await allow("post", "tiktok", "Other") === "lane");
  const both = [await allow("post", "tiktok", "Suspense"), await allow("post", "tiktok", "Suspense"), await allow("post", "tiktok", "Suspense")];
  check("the week's posts are held one at a time, never past the plan's", both.join() === ",,posts", both);
  await db.query(`insert into growth_posts (project_id, network, request_id, lane) values ($1,'tiktok','r1','Suspense')`, [pg.id]);
  await db.query("select moody_growth_release($1,$2)", [pg.id, turn]);
  check("a post kept takes its slot's place", await allow("post", "tiktok", "Suspense") === "posts");
  check("a request id is kept once per project and network", await refused(
    `insert into growth_posts (project_id, network, request_id) values ($1,'tiktok','r1')`, [pg.id]) !== null);
  const charge = async (credits: number, reference: string, project: unknown = pg.id): Promise<void> => {
    await db.query("select moody_charge($1,$2,'videos',0.1,$3,$4)", [G, credits, project, reference]);
  };
  check("videos are held against the week's credits", await allow("video", "", "", 60) === "" && await allow("video", "", "", 60) === "credits");
  await charge(70, `tool:${String(turn)}:c1`);
  check("what the run charged counts, held or spent, whichever is more",
    await allow("video", "", "", 30) === "" && await allow("video", "", "", 1) === "credits");
  await db.query("update growth_plans set paused = true where project_id = $1", [pg.id]);
  check("a pause stops the run at once", await allow("video", "", "", 0) === "paused");
  await db.query("update growth_plans set paused = false where project_id = $1", [pg.id]);
  await db.query("update growth_plans set mode = 'ask' where project_id = $1", [pg.id]);
  check("so does turning it back to ask", await allow("video", "", "", 0) === "not_auto");
  await db.query("update growth_plans set mode = 'auto', credits_per_week = 1000 where project_id = $1", [pg.id]);
  await db.query(`insert into project_events (project_id, turn_id, kind, data) values ($1,$2,'user_message','{"text":"stop","queued":true}')`,
    [pg.id, turn]);
  check("a person who writes into the run is there to be asked", await allow("video", "", "", 0) === "wrote");
  await db.query("select moody_end_turn($1,$2)", [pg.id, turn]);
  check("a turn that ended may do nothing", await allow("video", "", "", 0) === "no_run");
  await db.query("select moody_growth_close_run($1,'done','Settled.', now())", [run]);
  await charge(5, "engine-after-the-run");
  await db.query("select moody_growth_close_run($1,'failed','again', now())", [run]);
  const closed = await one("select status, summary, credits, held from growth_runs where id = $1", [run]);
  check("a run is closed once, with what it charged while it ran",
    closed.status === "done" && closed.summary === "Settled." && Number(closed.credits) === 70 && Number(closed.held) === 0, closed);
  const week = (await one("select moody_growth_week($1, date_trunc('week', now())) r", [pg.id])).r as Row[];
  check("the week answers each run's charges", week.length === 1 && Number(week[0]?.counted) === 70, week);
  check("no second run the same day", await claimRun() === null);
  await db.query("update growth_runs set slots = array[now()] where id = $1", [run]);
  const kept = (await one("select moody_growth_week($1, date_trunc('week', now())) r", [pg.id])).r as Row[];
  check("a post allowed and never kept counts to its week after the run closed", Number(kept[0]?.posts) === 1, kept);
  await db.query("update growth_runs set slots = '{}' where id = $1", [run]);
  // A run that began last week and charged on both sides of Monday
  await db.query("update growth_runs set at = date_trunc('week', now()) - interval '1 hour' where id = $1", [run]);
  await db.query(`update credit_ledger set created_at = date_trunc('week', now()) - interval '1 minute'
    where user_id = $1 and reference = $2`, [G, `tool:${String(turn)}:c1`]);
  await db.query(`insert into credit_ledger (user_id, delta, allowance, reason, reference, created_at)
    values ($1,-7,0,'agent',$2, date_trunc('week', now()) + interval '1 second')`, [G, `tool:${String(turn)}:c2`]);
  const split = (await one("select moody_growth_week($1, date_trunc('week', now())) r", [pg.id])).r as Row[];
  check("a week is charged what was charged in it", Number(split[0]?.week) === 7 && Number(split[0]?.credits) === 77, split);

  const machine = "00000000-0000-0000-0000-00000000b7e1";
  await db.query(`insert into sessions (id,user_id,app,tier,status,credits_per_minute,project_id)
    values ($1,$2,'workspace','cpu','running',1,$3)`, [machine, G, pg.id]);
  await db.query(`update growth_runs set status = 'running', machines = '{}' where id = $1`, [run]);
  const machines = async (): Promise<number> =>
    Number((await one("select cardinality(machines) n from growth_runs where id = $1", [run])).n);
  await db.query("select moody_growth_keep_machine($1,$2)", [pg.id, machine]);
  check("a machine started outside the run's turn is not the run's", await machines() === 0);
  await db.query("update projects set turn_id = $2 where id = $1", [pg.id, turn]);
  await db.query("select moody_growth_keep_machine($1,$2)", [pg.id, machine]);
  await db.query("select moody_growth_keep_machine($1,$2,$2)", [pg.id, machine]);
  check("one started in it is, once", await machines() === 1);
  await db.query("update projects set turn_id = null where id = $1", [pg.id]);
  const before = Number((await one("select moody_growth_spent($1) r", [run])).r);
  await db.query(`insert into credit_ledger (user_id, delta, allowance, reason, session_id)
    values ($1,-3,0,'compute',$2)`, [G, machine]);
  check("and its time counts to the run", Number((await one("select moody_growth_spent($1) r", [run])).r) === before + 3);
  await db.query("update growth_runs set status = 'done' where id = $1", [run]);

  check("a run's message is nothing the person said, to what learns and what searches",
    (await one("select count(*)::int n from moody_shared_words where project_id = $1 and data ? 'from'", [pg.id])).n === 0);

  await db.query("update growth_posts set next_read_at = now() - interval '1 minute' where project_id = $1", [pg.id]);
  const due = async (): Promise<number> => (await db.query("select * from moody_growth_claim_readings(10, 3600)")).rows.length;
  check("a due reading is claimed once", await due() === 1 && await due() === 0);
  const afresh = async (): Promise<number> =>
    (await db.query("select * from moody_growth_claim_refresh($1, now() - interval '28 days', 900, 40)", [pg.id])).rows.length;
  check("Refresh leaves a post tried in the last quarter hour", await afresh() === 0);
  await db.query("update growth_posts set tried_at = now() - interval '1 hour' where project_id = $1", [pg.id]);
  check("and claims it after", await afresh() === 1);
  const posted = await one("select id from growth_posts where project_id = $1", [pg.id]);
  await db.query(`insert into growth_readings (project_id, post_id, metrics) values ($1,$2,'{"views":1}')`, [pg.id, posted.id]);
  await db.query(`insert into growth_theories (project_id, claim, test) values ($1,'The title loses them','Open on the action')`, [pg.id]);

  await db.exec(migrations[migration("growth")]);
  check("applying growth's migration again changes nothing",
    (await one("select count(*)::int n from growth_posts where project_id = $1", [pg.id])).n === 1
    && (await one("select count(*)::int n from growth_plans where project_id = $1", [pg.id])).n === 1);
  await db.exec("set role anon");
  check("a browser's keys reach no growth table or function",
    /permission denied/.test(await refused("select count(*) from growth_posts") ?? "")
    && /permission denied/.test(await refused("select moody_growth_claim_run($1,120)", [pg.id]) ?? "")
    && /permission denied/.test(await refused("select moody_growth_allow($1,$1,'post','x','a',0,now(),1)", [pg.id]) ?? ""));
  await db.exec("reset role");
  await db.query("delete from projects where id = $1", [pg.id]);
  check("a project's growth goes with it", (await one(`select (select count(*) from growth_plans)::int
    + (select count(*) from growth_posts)::int + (select count(*) from growth_readings)::int
    + (select count(*) from growth_theories)::int + (select count(*) from growth_runs)::int n`)).n === 0);
}

// What a browser's keys can reach: nothing, and the sealed Anthropic key least of all.
await db.exec(`update profiles set anthropic_key_encrypted = 'gAAAA-own', anthropic_key_hint = 'wxyz' where id='${A}'`);
check("no policy opens a profile to anyone, so its owner's browser does not read the sealed key either",
  (await one("select count(*)::int n from pg_policies where schemaname = 'public' and tablename = 'profiles'")).n === 0);
for (const role of ["anon", "authenticated"]) {
  await db.exec(`grant usage on schema public to ${role}; grant select, insert, update, delete on all tables in schema public to ${role}; set role ${role}`);
  check(`${role} sees no profile rows`, (await one("select count(*)::int n from profiles")).n === 0);
  check(`${role} cannot read a sealed Anthropic key, even with the table granted`,
    (await one("select count(*)::int n from profiles where anthropic_key_encrypted is not null")).n === 0
    && (await one("select count(anthropic_key_hint)::int n from profiles")).n === 0);
  check(`${role} cannot write an Anthropic key`, (await db.query(`update profiles set anthropic_key_encrypted = 'x' where id='${A}' returning id`)).rows.length === 0);
  check(`${role} sees no session rows`, (await one("select count(*)::int n from sessions")).n === 0);
  check(`${role} sees no api key rows`, (await one("select count(*)::int n from api_keys")).n === 0);
  for (const table of ["projects", "assets", "project_events", "agent_transcripts", "github_connections", "epic_connections", "invites",
    "connector_usage", "connector_daily", "connector_resources", "connector_orphans", "margins", "credit_ledger", "fal_prices", "social_accounts",
    "ad_profiles", "ad_accounts", "ads_plans", "ads_decisions", "ads_snapshots", "generation_inputs", "guest_replies", "guest_admissions", "signup_grants", "license_acceptances",
    "plans", "plan_versions", "promotions", "promotion_coupons", "promotion_redemptions", "perks", "perk_claims", "perk_usage",
    "plan_grants", "offer_settings", "perk_holds", "payment_reversals", "chatgpt_connections", "account_memories", "account_skills",
    "signup_sources", "agent_models", "agent_controls", "scheduled_tasks", "scheduled_runs",
    "growth_plans", "growth_posts", "growth_readings", "growth_theories", "growth_runs"]) {
    check(`${role} sees no ${table} rows`, (await one(`select count(*)::int n from ${table}`)).n === 0);
  }
  check(`${role} cannot start a turn`, /permission denied/.test(await refused("select moody_begin_turn($1,$2,'x',120)", [pa.id, A]) ?? "")
    && /permission denied/.test(await refused("select moody_send_message($1,$2,'x',120)", [pa.id, A]) ?? "")
    && /permission denied/.test(await refused("select moody_next_turn($1,$2)", [pa.id, A]) ?? ""));
  check(`${role} cannot answer an approval`, /permission denied/.test(await refused("select moody_resolve_approval($1,'ap-1','always')", [pa.id]) ?? ""));
  check(`${role} cannot write a transcript`, /permission denied/.test(await refused("select moody_append_transcript($1,'-work','s-1','','[]')", [pa.id]) ?? "")
    && /permission denied/.test(await refused("select * from moody_transcript_sessions($1,'-work')", [pa.id]) ?? "")
    && /permission denied/.test(await refused("select * from moody_transcript_subkeys($1,'-work','s-1')", [pa.id]) ?? ""));
  check(`${role} cannot start an engine`, /permission denied/.test(await refused("select * from moody_request_session($1,'blender','cpu','auto',1,5,$2)", [A, pa.id]) ?? ""));
  check(`${role} cannot ask who is invited, or invite anyone`, /permission denied/.test(await refused("select moody_invited($1,'b@x.test')", [B]) ?? "")
    && /row-level security/.test(await refused("insert into invites (email) values ('stranger@x.test')") ?? ""));
  check(`${role} cannot count, spend, or claim on a connector`,
    /permission denied/.test(await refused("select moody_connector_reserve($1,'fal',null,null,null,null,null)", [A]) ?? "")
    && /permission denied/.test(await refused("select moody_connector_own('elevenlabs','v-2',$1,null,'voice')", [A]) ?? "")
    && /permission denied/.test(await refused("select * from moody_connector_owners('elevenlabs', array['v-1'])") ?? ""));
  check(`${role} cannot call the trigger that keeps a session's attention`,
    (await one("select has_function_privilege(current_user, 'public.moody_note_attention()', 'execute') ok")).ok === false);
  check(`${role} cannot call the functions that keep a project's repositories`,
    (await one("select has_function_privilege(current_user, 'public.moody_keep_main_repo()', 'execute') ok")).ok === false
    && (await one("select has_function_privilege(current_user, 'public.moody_repos_valid(text[])', 'execute') ok")).ok === false);
  check(`${role} cannot call the function that checks a promotion's prices`,
    (await one("select has_function_privilege(current_user, 'public.moody_promotion_prices_valid(jsonb, text[])', 'execute') ok")).ok === false);
  check(`${role} cannot charge an account or set a margin`,
    /permission denied/.test(await refused("select moody_charge($1,1,'agent',0.01,null,null)", [A]) ?? "")
    && /row-level security/.test(await refused("insert into margins (item, percent) values ('agent', 0)") ?? ""));
  check(`${role} cannot choose a model`,
    /row-level security/.test(await refused("insert into agent_models (role, model) values ('default', 'claude-opus-5-6')") ?? ""));
  check(`${role} cannot set the agent`,
    /permission denied|row-level security/.test(await refused("insert into agent_controls (controls) values ('{}')") ?? ""));
  check(`${role} cannot admit, read, or claim a guest reply, or grant sign-up credits`,
    /permission denied/.test(await refused("select * from moody_guest_admit('n','h','p','','',9,9,9,0)") ?? "")
    && /permission denied/.test(await refused("select * from moody_claim_guest_reply($1,'h',$2,$3)", [pa.id, A, pa.id]) ?? "")
    && /permission denied/.test(await refused("select moody_guest_purge()") ?? "")
    && /permission denied/.test(await refused("select * from moody_signup_grant($1,'i','n',300,3)", [A]) ?? ""));
  check(`${role} sees no catalog row and cannot search it`,
    (await one("select count(*)::int n from catalog_assets")).n === 0
    && (await one("select count(*)::int n from catalog_packs")).n === 0
    && /permission denied/.test(await refused("select moody_catalog_search('tree', null, null, 10, 0)") ?? ""));
  check(`${role} sees no mail sent`, (await one("select count(*)::int n from mail_sends")).n === 0);
  check(`${role} sees no video style and cannot search them`,
    (await one("select count(*)::int n from video_styles")).n === 0
    && /permission denied/.test(await refused("select moody_video_styles_search('rain')") ?? ""));
  check(`${role} cannot claim a ChatGPT plan's refresh`, /permission denied/.test(await refused("select moody_chatgpt_claim($1, 0, 60)", [A]) ?? ""));
  check(`${role} cannot keep a memory or a skill`,
    /permission denied/.test(await refused("select moody_save_memory($1,null,'fact','A fact.','agent',null)", [A]) ?? "")
    && /permission denied/.test(await refused("select moody_save_skill($1,'mine','d','b',null,'agent')", [A]) ?? "")
    && /permission denied/.test(await refused("select moody_transcript_compacted($1,'-work','s-mem','')", [pa.id]) ?? ""));
  check(`${role} cannot grant itself credits`, /permission denied/.test(await refused("select moody_add_credits($1,999,'grant',null)", [A]) ?? ""));
  check(`${role} cannot plan or grant a plan's credits, or spend a perk`,
    /permission denied/.test(await refused("select moody_plan_invoice($1,'s','i',1,1,array[now()]::timestamptz[],'plus',1)", [A]) ?? "")
    && /permission denied/.test(await refused("select moody_grant_plan_row(1)") ?? "")
    && /permission denied/.test(await refused("select moody_perk_room($1,'e')", [A]) ?? "")
    && /permission denied/.test(await refused("select moody_perk_hold($1,'e','{}'::jsonb,0,'r')", [A]) ?? "")
    && /permission denied/.test(await refused("select moody_perk_release('r')") ?? "")
    && /permission denied/.test(await refused("select moody_perk_left($1,$1,null)", [A]) ?? "")
    && /permission denied/.test(await refused("select moody_perk_charge($1,'e','{}'::jsonb,1,'images',0,null,'r')", [A]) ?? ""));
  check(`${role} cannot read or refund a week's allowance`,
    /permission denied/.test(await refused("select moody_week($1)", [A]) ?? "")
    && /permission denied/.test(await refused("select moody_refund($1,'r')", [A]) ?? "")
    && /permission denied/.test(await refused("select moody_week_used($1,now())", [A]) ?? "")
    && /permission denied/.test(await refused("select moody_week_start(now(),now())") ?? "")
    && /permission denied/.test(await refused("select moody_week_left(p) from profiles p limit 1") ?? ""));
  check(`${role} cannot insert a profile`, /row-level security/.test(await refused(`insert into profiles (id) values ('${C}')`) ?? "") || /duplicate/.test(await refused(`insert into profiles (id) values ('${C}')`) ?? "x") === false);
  await db.exec("reset role");
}
await db.exec("set role service_role");
check("the service role may call the functions", (await refused("select moody_queue_position($1)", [s1.id])) === null
  && (await refused("select moody_turn_alive($1,$2)", [pa.id, A])) === null
  && (await refused("select moody_append_transcript($1,'-work','s-1','','[]')", [pa.id])) === null
  && (await refused("select moody_resolve_approval($1,'ap-2','once')", [pa.id])) === null
  && (await one("select has_function_privilege('public.moody_note_attention()', 'execute') ok")).ok === true
  && (await refused("select moody_perk_room($1,'e')", [A])) === null
  && (await refused("select moody_perk_release('r')")) === null
  && (await refused("select moody_week($1)", [A])) === null
  && (await refused("select moody_save_skill($1,'skill-2','d','b',null,'agent')", [A])) === null
  && (await one("select has_function_privilege('public.moody_perk_left(uuid, uuid, text)', 'execute') ok")).ok === false);
await db.exec("reset role");

console.log(failures === 0 ? "\nall checks passed" : `\n${failures} FAILED`);
process.exit(failures === 0 ? 0 : 1);
