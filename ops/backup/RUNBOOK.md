# Board portal backup and restore runbook

Owner: DevOps engineer. Accountable: Head of ICT. Review after every restore test.

Targets (document 01, document 04 "Backup and disaster recovery", document 06 test
plan "Backup restore test"):

| Target | Value | How it is met |
| --- | --- | --- |
| Recovery point (RPO) | 24 hours or less | `backup.sh` at least daily (full, encrypted, second site); point-in-time recovery from archived WAL gives 15 minutes (see below) |
| Recovery time (RTO) | 8 hours or less | `restore.sh` restores and verifies in one step; the timing of each run is recorded |
| Integrity | Audit chain verified, record counts match | `restore.sh` runs the audit app's chain verification and compares every table's row count with the counts taken at backup time |

## What the scripts do

| Script | Purpose |
| --- | --- |
| `backup.sh` | `pg_dump` (custom format) of the database, plus an incremental copy of the papers bucket, into `$BACKUP_DIR/<UTC timestamp>/` with a `SHA256SUMS` manifest. `$BACKUP_DIR/latest` points at the newest |
| `restore.sh` | Checks the manifest, restores into a **named** database, then runs the migrations check, the audit chain verification, record counts and (if the backup includes papers) the paper checksum check, and writes a report |
| `bucket_sync.py` | Used by both: copies the bucket to the local mirror (pull) or back to a bucket (push), with SHA-256 for every object |
| `verify_restore.py` | Used by `restore.sh`: the integrity checks, run against the restored database only |

Each backup folder holds:

| File | Content |
| --- | --- |
| `db.dump` (or `db.dump.gpg`) | The database, `pg_dump --format=custom` |
| `counts.tsv` | Exact row count of every table, read from the same snapshot as the dump |
| `backup.json` | Time, database, server and `pg_dump` versions, total rows, last audit record id and hash, object counts |
| `objects-manifest.tsv` | Every object in the papers bucket at backup time: key, size, SHA-256 |
| `SHA256SUMS` | Checksums of all the files above |

The papers themselves are in `$BACKUP_DIR/objects/` (an incremental mirror that only
grows: deleting an object from the bucket never deletes it from the mirror).

## Configuration

Everything comes from the environment. `ENV_FILE=backend/.env` reads the relevant keys
from a dotenv file without overriding exported values; nothing in it is executed.

| Variable | Used by | Meaning |
| --- | --- | --- |
| `DATABASE_URL` | both | `postgres://user:password@host:port/db`. The password is passed to PostgreSQL tools in `PGPASSWORD`, never on a command line, and never printed |
| `BACKUP_DIR` | backup | Default `/var/backups/board-portal`; must be on the encrypted backup volume |
| `BACKUP_OBJECTS` | backup | `1` (default) also copies the bucket; `0` database only |
| `BACKUP_GPG_RECIPIENT` | backup | Encrypt the dump to this GPG key (the private key is kept offline, not on the app hosts) |
| `STORAGE_ENDPOINT_URL`, `STORAGE_ACCESS_KEY`, `STORAGE_SECRET_KEY`, `STORAGE_BUCKET`, `STORAGE_REGION`, `STORAGE_SSE` | both | The papers bucket, as for the API. Use a read-only key for backups |
| `DJANGO_SETTINGS_MODULE` | restore | Default `config.settings.prod`; `config.settings.dev` on a laptop |
| `RESTORE_JOBS` | restore | Parallel `pg_restore` jobs (default 2) |
| `RESTORE_REPORT_DIR` | restore | Where the restore report goes (default `restore-reports/` next to the backups) |
| `PYTHON` | both | Python with boto3 and Django (default `backend/.venv/bin/python`) |

The database role needs `CREATEDB` to restore into a new database.

## Daily backup

Schedule once a day at least (cron or a systemd timer), e.g. 01:30 EAT:

```
30 1 * * *  cd /srv/board-portal && ENV_FILE=backend/.env BACKUP_DIR=/srv/backups/board-portal \
            BACKUP_GPG_RECIPIENT=backup@acentria.example ops/backup/backup.sh >>/var/log/board-portal-backup.log 2>&1
```

Then copy the new folder and the object mirror to the second Kenyan site, and weekly
to the offline copy (document 04: 35 daily, 12 monthly, 12 weekly offline). Copying,
retention and pruning belong to the backup platform, not these scripts. Alert ICT
on-call (same working day, document 04) if the job exits non-zero or no new folder
appears for 26 hours.

## Point-in-time recovery (PITR)

`backup.sh` gives a daily restore point. The 15-minute recovery point in document 04
needs **continuous WAL archiving** on the PostgreSQL server (`archive_mode`,
`archive_command` or pgBackRest/Barman, with a base backup) and a streaming standby.
That is an infrastructure item configured on the database hosts, outside this
repository. When restoring to a point before an incident, the DBA restores the base
backup and replays WAL to the chosen time into a new cluster. Then, with
`DATABASE_URL` pointing at the recovered database, run from `backend/`:

```
.venv/bin/python manage.py migrate --check
.venv/bin/python manage.py shell -c "from apps.audit.services import run_chain_check; c = run_chain_check(); print(c.ok, c.records_checked, c.first_broken_id)"
```

The second command is the audit app's own full chain verification (the one the nightly
`verify_audit_chain` task runs). Record counts cannot be compared with a `counts.tsv`,
because a point in time is not a `backup.sh` snapshot.

## Restore

Restore into a **new database name** and switch the application to it, rather than
overwriting. `restore.sh` refuses to restore into the live database named in
`DATABASE_URL` unless `--force` is given, refuses an existing target unless
`--replace` is given, and refuses to upload papers into the live bucket unless
`--force` is given.

```
ENV_FILE=backend/.env ops/backup/restore.sh --target-db portal_restored_20270301 \
    /srv/backups/board-portal/latest
```

Add `--objects-bucket NAME` to put the papers back into a bucket, and
`--apply-migrations` if the backup is older than the deployed code. Disaster recovery
then points `DATABASE_URL` (and `STORAGE_BUCKET`, if papers were restored to a new
bucket) at the restored copies and restarts the API, worker and beat.

The script stops at the first failed checksum. Every check prints `PASS`, `FAIL` or
`SKIP`; the exit code is non-zero if any check failed.

## Quarterly restore test (and the go-live test, week 7)

Document 04: "A full restore is tested before go-live and every quarter; results are
recorded and gaps fixed". Run it on the staging or a recovery host, never against
production's database server unless capacity has been agreed.

1. Pick the latest **production** backup from the second site (not a fresh one taken
   for the test: the test proves the routine backups).
2. Note the start time. Fetch the backup folder and the object mirror to the
   recovery host if the restore is from the off-site copy (include this in the time).
3. Run:
   ```
   ENV_FILE=/srv/recovery/.env RESTORE_REPORT_DIR=/srv/recovery/reports \
   ops/backup/restore.sh --target-db portal_restore_test --objects-bucket board-portal-restore-test \
       --drop-after /srv/backups/board-portal/latest
   ```
   Leave out `--drop-after` if the application is to be started on the restored copy for
   a smoke test (sign in, open a paper, view the audit trail), then drop the test
   database and empty the test bucket afterwards.
4. Check the report shows `PASS` for: checksums, database restored, migrations,
   record_counts, audit_chain, audit_head and papers.
5. Record the evidence (below), raise defects for any gap, and update this runbook.

### Evidence to record for DL13 (restore test report)

| Item | Where it comes from |
| --- | --- |
| Date, environment, people present | Tester |
| Backup used: folder name (UTC timestamp), `backup.json`, location (second site / offline) | Backup folder |
| Recovery point achieved: backup time versus the last backup before it (daily schedule, 24 hours or less) | `backup.json`, backup log |
| Recovery time achieved: from the start of step 2 to the end of step 4, against 8 hours | Restore report `recovery time` line plus fetch time |
| Checksums verified | Report `checksums` line |
| Migrations check | Report `migrations` line |
| Audit chain verified, number of records, last record matches backup | Report `audit_chain` and `audit_head` lines |
| Record counts: tables and rows matched | Report `record_counts` line |
| Papers: versions checked, none missing or changed | Report `papers` line |
| Smoke test result (if run) | Tester |
| Defects raised and actions | Tester |
| Sign-off | DevOps engineer; Head of ICT |

Attach the restore report file itself. Exit criterion (document 06): restore within
targets; audit chain verified.

## Go-live (document 06 cutover)

On 24 February 2027, after the production release and the final data migration, take
a backup with `backup.sh`, check `SHA256SUMS`, and record the folder name as the
go-live restore point.

## Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| `object storage sync failed` | Bucket unreachable or wrong key; fix it, or run with `BACKUP_OBJECTS=0` and back up the bucket separately |
| `backup files do not match SHA256SUMS` | The copy is damaged or altered: do not use it; take the previous backup |
| `database ... already exists` | Choose another `--target-db`, or add `--replace` |
| `migrations: the restored schema is behind the code` | The backup predates a release; rerun with `--apply-migrations` |
| `audit_chain` FAIL | The audit trail was altered before the backup, or the restore is incomplete. Keep the restored copy for investigation, notify the Information Security Officer, and try the previous backup |
| `record_counts` FAIL | Tables differ from the backup snapshot: the restore is incomplete; check the `pg_restore` output |
| `papers` FAIL | Paper files are missing from the mirror or differ from the checksums stored in the portal; check the bucket replication and the mirror |
