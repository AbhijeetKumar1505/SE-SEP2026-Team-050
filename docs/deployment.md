# Deployment (SCRUM-87, SCRUM-171, SCRUM-191)

The hosted demo runs on three free services, all in or near Singapore. The reasons for each choice are in [tech-stack.md](milestone-2/tech-stack.md#hosting-scrum-171).

| Part | Service | Set up by |
|---|---|---|
| Web app (`frontend/`) | Vercel, Hobby plan | [`frontend/vercel.json`](../frontend/vercel.json) and the project settings below |
| API (`backend/`) | Render, free web service, Singapore | [`render.yaml`](../render.yaml) |
| Database | Neon PostgreSQL, Free plan, Singapore | The Neon project "mentor" |
| Hourly checks | GitHub Actions | [`.github/workflows/scheduled-checks.yml`](../.github/workflows/scheduled-checks.yml) |
| Emails | GitHub Actions, through Gmail | [`.github/workflows/send-emails.yml`](../.github/workflows/send-emails.yml) |

How they connect: the browser loads the web app from Vercel. The web app calls the API at the address in `VITE_API_URL`. The API accepts calls from the web app's address, listed in `CORS_ORIGINS`, and keeps its data in Neon (`DATABASE_URL`). Every hour, GitHub Actions runs `flask run-checks` against Neon.

Emails take a detour, because Render's free plan blocks outgoing email (SMTP). The API saves each email in the database's outbox table, `email_outbox`, then asks GitHub to run "Send emails", which sends it through Gmail. A link from sign-up or a password reset arrives within a couple of minutes.

Never commit a connection string, key or password. Each one goes into the service's own settings.

## 1. Database: Neon

Done on 15 Dec 2026. The project "mentor" (`still-night-00193598`) has one branch, `production`, with the database `neondb`. Its tables are at the latest migration (`629e40344136`), and it holds the demo data from `flask seed-data`.

Neon gives two connection strings for the same database. Copy them from the Neon Console: open the project, press **Connect**, and switch **Connection pooling** on or off.

| Name | Connection pooling | Used for |
|---|---|---|
| `DATABASE_URL` | On (the host ends in `-pooler`) | The app's queries, on Render and in the hourly checks |
| `DATABASE_URL_UNPOOLED` | Off | Migrations, which Neon advises running over a direct connection |

To run a command against Neon from your own machine, from `backend/` with the virtual environment active:

```bash
DATABASE_URL="<direct connection string>" flask db upgrade   # after pulling new migrations
DATABASE_URL="<direct connection string>" flask seed-data    # adds any missing demo data; safe to repeat
```

Render applies new migrations by itself on every deploy (see below), so the first command is rarely needed.

On Abhijeet's machine the Neon CLI keeps both strings in `.env.local` at the repository root, which git ignores. Do not run `neon deploy`: the `neon.ts` file that the CLI wrote lists Neon services the app does not use.

## 2. API: Render

1. Sign in to [Render](https://render.com) with GitHub, and let it read the repository `AbhijeetKumar1505/SE-SEP2026-Team-050`.
2. Choose **New > Blueprint**, pick the repository and the `main` branch. Render reads `render.yaml` and lists one service, `se050-mentoring-api`: Python, Free, Singapore.
3. Enter the values Render asks for:

   | Variable | Value |
   |---|---|
   | `DATABASE_URL` | Neon's pooled connection string |
   | `DATABASE_URL_UNPOOLED` | Neon's direct connection string |
   | `CORS_ORIGINS` | The Vercel address, such as `https://<project>.vercel.app`, without a trailing slash. Before the web app exists, enter `http://localhost:5173` and change it in step 4 |
   | `FRONTEND_URL` | The same Vercel address |
   | `OPENROUTER_API_KEY` | Optional: the OpenRouter key. Without it the AI features give their rule-based answers |

   Render generates `SECRET_KEY` itself, and takes the other settings from `render.yaml`.
4. Press **Apply**. The first deploy takes a few minutes: it installs the packages, runs `flask db upgrade` (nothing to do the first time), and starts gunicorn.
5. Open `https://<service address>/api/health`. It should answer `{"status": "ok", "version": "0.1.0"}`. Swagger UI is at `/api/docs/swagger`. The service address is at the top of its page in Render, usually `https://se050-mentoring-api.onrender.com`.

What `render.yaml` sets up:

- **Region Singapore,** next to the database. Render cannot move a service to another region later.
- **The build** installs `requirements.txt` and applies any new migrations over the direct connection. The free plan has no pre-deploy step, so the build does it.
- **The start command** runs gunicorn with two workers on the port Render gives.
- **Health check** on `/api/health`: Render sends traffic to a new deploy only once it answers.
- **Deploys after CI:** a commit on `main` deploys only once its "Backend Tests & Linting" check has passed. **Manual Deploy** on the service page deploys at any time.

## 3. Web app: Vercel

1. Sign in to [Vercel](https://vercel.com) with GitHub. Choose **Add New > Project** and import the repository.
2. Set **Root Directory** to `frontend`. Vercel detects Vite, and its defaults are right: build command `npm run build`, output directory `dist`.
3. Add the environment variable `VITE_API_URL` with the Render address, without a trailing slash, such as `https://se050-mentoring-api.onrender.com`. Vite builds it into the app, so after changing it, redeploy.
4. Press **Deploy**, and note the address Vercel gives, such as `https://<project>.vercel.app`.

[`frontend/vercel.json`](../frontend/vercel.json) sends every page address to `index.html`, so that reloading a page such as `/iic/monitoring` works.

## 4. Connect the web app and the API

1. In Render, open the service, then **Environment**. Set `CORS_ORIGINS` and `FRONTEND_URL` to the Vercel address. Saving redeploys the API.
2. Open the Vercel address and sign in with a demo account. The accounts are listed in the [frontend README](../frontend/README.md); their password is `DEFAULT_PASSWORD` in [`backend/app/seed.py`](../backend/app/seed.py).
3. If pages stay empty and the browser console says "blocked by CORS policy", `CORS_ORIGINS` does not match the address exactly: check `https`, and that there is no trailing slash.

Vercel's preview deployments, made for other branches, get their own addresses. To use one with the API, add its address to `CORS_ORIGINS`, separated by a comma.

## 5. Hourly checks: GitHub Actions

1. On GitHub, open the repository's **Settings > Secrets and variables > Actions**.
   - Under **Secrets**, add `DATABASE_URL`: Neon's pooled connection string.
   - Under **Variables**, add `FRONTEND_URL`: the Vercel address.
2. Under **Actions > Scheduled checks**, press **Run workflow** to try it once. After that it runs every hour. Without the secret, each run stops with a notice and changes nothing.

The repository is public, so this workflow logs only warnings and the number of reminders and flags each check produced. The reminders' emails go into the outbox, and the same run sends them once the Gmail secrets of section 6 are set.

## 6. Emails: Gmail through GitHub Actions

Render's free plan blocks the ports email servers use (25, 465 and 587). So with `MAIL_OUTBOX=true`, which `render.yaml` sets, the API never sends an email itself:

1. **The API saves the email** in the `email_outbox` table, in the same database transaction as the change that caused it. A change that fails emails nobody.
2. **The API asks GitHub to run "Send emails"** ([`send-emails.yml`](../.github/workflows/send-emails.yml)) through GitHub's API, using the token in `EMAIL_DISPATCH_TOKEN`. That takes about one to two minutes.
3. **The run sends every queued email through Gmail** with `flask send-emails`, then deletes it from the table. Password-reset and verification links are stored only until then.
4. **Every hour, "Scheduled checks" sends whatever is left,** such as emails queued while GitHub could not be reached.

An email that Gmail refuses is tried again on the next run. After 5 failed tries, or once it has waited a day, it is dropped, and its dashboard notice is marked failed. The seeded demo accounts are never emailed: their addresses are made up.

Set it up once:

1. **A Gmail account for the app.** Use a new account made for the project, not a personal one: an app password opens the whole mailbox. Gmail sends up to about 500 emails a day.
   - In the account's settings, under **Security**, turn on **2-Step Verification**.
   - Then open **App passwords** (at <https://myaccount.google.com/apppasswords>), create one named "Mentoring platform", and copy its 16 letters.
2. **GitHub secrets.** In the repository's **Settings > Secrets and variables > Actions**, under **Secrets**, add:

   | Secret | Value |
   |---|---|
   | `MAIL_USERNAME` | The Gmail address |
   | `MAIL_PASSWORD` | The app password, without spaces |

   The workflows use `smtp.gmail.com` on port 587 with TLS. To use another provider, add the **variables** `MAIL_SERVER` and `MAIL_PORT`.
3. **A token so the API can start "Send emails" at once.** On GitHub, open your **Settings > Developer settings > Personal access tokens > Fine-grained tokens** and choose **Generate new token**:
   - Repository access: **Only select repositories**, this one.
   - Permissions: **Actions: Read and write**. Nothing else.
   - Expiration: after the course ends.

   In Render, open the service, then **Environment**. Add `EMAIL_DISPATCH_TOKEN` with the token, and save. Without the token, emails wait for the hourly run, and a password-reset link, valid for one hour, may arrive too late.
4. **Try it.** Under **Actions > Send emails**, press **Run workflow**. The run should print `sent: 0` and the other counts. Then sign in to the web app as IIC, add a mentor with your own email address, and verify them. The activation email should arrive within a few minutes.

The repository is public, so anyone can read these runs' logs. They show only counts and the outbox numbers of emails that failed, never an address or an email's text.

## Check the deployment

- [ ] `/api/health` on the Render address answers `ok`.
- [ ] Each role signs in on the Vercel address: student, mentor, IIC and leadership.
- [ ] Each role's main page loads its data, and reloading a page keeps it.
- [ ] After a run of the scheduled checks, IIC's Monitoring page shows the time of the last run.
- [ ] A run of "Send emails" succeeds, and an activation email reaches a real address.

## Things to know

- **The API sleeps.** Render stops a free service after 15 minutes without requests, and the next request takes about a minute while it starts. Open the app a few minutes before a demo. A workspace gets 750 free hours a month, enough for one service all month.
- **The database sleeps too.** Neon suspends the Free compute after about 5 minutes without queries, and closes its connections. The API tests each connection before using it (`engine_options` in `backend/app/config.py`), so the next request reconnects instead of failing.
- **Files on Render are temporary,** lost on every restart or deploy. The app keeps everything in Neon.
- **Emails arrive a minute or two late,** because GitHub Actions sends them (section 6). Without `EMAIL_DISPATCH_TOKEN` they wait for the hourly run. The seeded accounts are already verified, so the demo works without email.
- **The demo passwords are public** in this repository, so the hosted database holds demo data only, never real student data.

The free-plan limits above were checked on 15 Dec 2026.
