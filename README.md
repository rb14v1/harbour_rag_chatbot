# Project Documentation
Django with React RAG demo

![alt text](demo_gif.gif)

## Overview
This project is a Docker-based setup designed to facilitate the development and deployment of a web application using Django, Django Rest Framework (DRF) and a React app served using Django, leveraging AI models, specifically focusing on the integration of Ollama for AI functionalities. The setup includes a Django-based web application (`project` service) and an Ollama service for AI model management and inference.
## Prerequisites
- Docker and Docker Compose installed on your machine.
- Basic understanding of Docker, Docker Compose, and containerization concepts.
- Familiarity with Django for managing the web application.
- Add the [Tavily](https://tavily.com/) api key (`TAVILY_API_KEY`) in the `.env` file to enhance the AI agent with web search.
## Services
The `docker-compose.yml` file defines the following services:
### Project
The main web application built with Django. It is containerized for development with live reload capabilities.
- **Build Context**: The Docker context is set to the current directory (`.`), with an argument `DEV=true` to indicate a development build.
- **Ports**: The service is exposed on port 8000 of the host.
- **Volumes**:
    - The project's root directory is mounted inside the container for live code changes.
    - Two named volumes (`dev-static-data` and `dev-nomic-data`) are used for static data and caching purposes.
- **Commands**: Executes Django management commands to wait for the database, apply migrations, and start the development server.
- **Environment Variables**: Configuration for database connection and paths for AI model caching.
- **Dependencies**: Relies on the `db` and `ollama` services to be operational.
### Ollama
A service for managing and serving AI models, using the Ollama image.
- **Image**: Uses the `ollama/ollama` Docker image.
- **Ports**: Exposes port 11435 on the host, mapping to 11434 inside the container.
- **Volumes**: A named volume (`dev-llama-data`) for caching AI model data.
- **Healthcheck**: Configured to ensure the Ollama service is healthy before other services depend on it.
- **Deploy**: Specifies resource reservations for a GPU, indicating that this service requires an NVIDIA GPU.
### DB
A service for managing the database used by the project.
- **Image**: Uses a Docker image for the database.
- **Ports**: The database service is not exposed on the host.
- **Volumes**: A named volume (`dev-db-data`) for persisting the database data.
- **Environment Variables**: Configuration for the database connection.
- **Healthcheck**: Configured to ensure the database service is healthy before other services depend on it.
## Volumes
The compose file defines named volumes for persisting data across container restarts:
- `dev-static-data`: For static assets of the web application.
- `dev-nomic-data`: For caching GPT-4 model data used by the project service.
- `dev-llama-data`: For caching AI model data used by the Ollama service.
- `dev-db-data`: For persisting the database data.
## Database backup and restore
The `db-backup` service takes a daily `pg_dump` of the database into the `dev-db-backups` volume and keeps backups for 30 days (`BACKUP_KEEP_DAYS=30`).
In production, the backup target must be in a separate region/storage account from the primary database (e.g. sync the backups volume to remote object storage), and PITR (WAL archiving or the managed-database equivalent) must be enabled.

Point-in-time recovery (PITR):
- The `db` service archives every WAL segment to the `dev-db-wal` volume (`archive_mode=on`).
- The `db-basebackup` service takes a daily physical base backup with `pg_basebackup` (tar, gzip, WAL streamed) into the `dev-db-basebackups` volume. Base backups and archived WAL older than 35 days are pruned, so any point in the last 30 days can be recovered.

Offsite copies:
- The `db-backup-offsite` service syncs `/backups` (dumps), `/basebackups` (base backups) and `/wal` (archived WAL) to `BACKUP_OFFSITE_REMOTE` once a day using rclone.
- Set `BACKUP_OFFSITE_REMOTE` (e.g. `offsite:<bucket>/<path>`) and the `RCLONE_CONFIG_OFFSITE_*` variables in `.env` (see `.env.example`). The bucket/storage account must be in a different region or storage account from the primary database. If `BACKUP_OFFSITE_REMOTE` is not set, the service exits with an error instead of silently keeping backups on the same host.

Restore procedure from a logical dump (test at least once before go-live):
1. Stop the app: `docker compose stop project`.
2. List backups: `docker compose run --rm db-backup ls /backups/daily`.
3. Restore: `docker compose run --rm db-backup sh -c "zcat /backups/last/devdb-latest.sql.gz | psql -h db -U devuser -d devdb"`.
4. Start the app: `docker compose start project` and verify data.

PITR restore procedure (test at least once before go-live):
1. Stop the app and database: `docker compose stop project db-basebackup db`.
2. If restoring from the offsite copy, pull it back first: `docker compose run --rm --entrypoint sh db-backup-offsite -c 'rclone copy $BACKUP_OFFSITE_REMOTE/base /restore/base && rclone copy $BACKUP_OFFSITE_REMOTE/wal /restore/wal'` (mount a writable `/restore` volume for this step).
3. Pick the newest base backup taken *before* the target time: `docker compose run --rm --entrypoint ls db-basebackup /basebackups`.
4. Move the current data directory aside and unpack the base backup into an empty `dev-db-data` volume:
   `docker compose run --rm --entrypoint sh db -c "mkdir -p /var/lib/postgresql/data.old && mv /var/lib/postgresql/data/* /var/lib/postgresql/data.old/ 2>/dev/null; tar -xzf /basebackups/base-<ts>/base.tar.gz -C /var/lib/postgresql/data && tar -xzf /basebackups/base-<ts>/pg_wal.tar.gz -C /var/lib/postgresql/data/pg_wal && chown -R postgres:postgres /var/lib/postgresql/data && chmod 700 /var/lib/postgresql/data"` (add `-v <project>_dev-db-basebackups:/basebackups` to this command so the base backups are mounted).
5. Configure recovery: append `restore_command = 'cp /wal/%f %p'` and `recovery_target_time = '<YYYY-MM-DD HH:MM:SS+00>'` to `/var/lib/postgresql/data/postgresql.auto.conf` and create an empty `/var/lib/postgresql/data/recovery.signal`.
6. Start the database: `docker compose start db` and watch `docker compose logs -f db` until it reports `recovery stopping before ...` / `archive recovery complete`. Then run `SELECT pg_wal_replay_resume();` if the server is paused at the target.
7. Remove `recovery_target_time` from `postgresql.auto.conf`, start the app and `db-basebackup` again (`docker compose start project db-basebackup`), verify the data and take a fresh base backup.

Restore test log (a restore must be tested before go-live and at least once a year after that; add one row per test):

| Date | Performed by | Type (dump / PITR) | Backup used | Target time | Result / notes |
|------|--------------|--------------------|-------------|-------------|----------------|
| _not yet performed_ | | | | | |

## Build and start
To run this project locally:
1. Ensure Docker and Docker Compose are installed on your system.
2. Clone the repository to your local machine.
3. Navigate to the project directory where the `docker-compose.yml` file is located.
4. Run `docker-compose up --build` to build and start the services.
5. Use docker vscode plug-in, right click the ollama service, click `attach shell` and run the command
`ollama pull llama3` to download and cache the llm model used by the service project (Django project). 
6. Access the web application at `http://localhost:8000/admin/`.
7. At the `project_root_directory` directory run  `sudo docker compose run --rm project sh -c "python manage.py createsuperuser"` to create the admin superuser.
8. Create a user using the admin dashboard.
9. Acces the api docs at `http://localhost:8000/api/docs`, get a token using the `/api/user/token` endpoint, click on Authorize and add the token as `Token <generated token>`,
then post a url (e.g `https://react.dev/blog/2024/05/22/react-conf-2024-recap`) using the endpoint `/api/embeddings/embeddings/` to ingest the data fron the url to the db table so the agent has context to generate responses.
10. Access the web application at `http://localhost:8000/ui-chatbot/`.
## Contributing
Contributions to this project are welcome. Please follow the standard fork and pull request workflow. Ensure you test your changes before submitting a pull request.

## Contact
For questions or support, please contact the project maintainers through issue creation.