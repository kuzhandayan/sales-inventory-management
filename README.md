# Godown: Sales and Inventory Management System

Godown is a web app for a small business that sells goods from its own stock. The team uses it to manage products, customers, stock and sales orders. Big orders need a manager's approval before they go through.

**Tech used:** React, FastAPI, Python, MySQL, Docker, and Mailpit for testing emails

![Dashboard](docs/dashboard.png)

## Contents

1. [What the app does](#what-the-app-does)
2. [How to run it](#how-to-run-it)
3. [Complete flow](#complete-flow)
4. [Screens](#screens)
5. [Who can do what](#who-can-do-what)
6. [Emails and Mailpit](#emails-and-mailpit)
7. [API docs (Swagger)](#api-docs-swagger)
8. [How the code is organised](#how-the-code-is-organised)
9. [Important design choices](#important-design-choices)
10. [Docker commands](#docker-commands)
11. [What I would add next](#what-i-would-add-next)

## What the app does

- **Orders:** choose a customer, add products, and the app checks the stock and works out the total with tax.
- **Approval:** orders above ₹50,000 wait for a manager, who can approve or reject them.
- **Emails:** managers get an email when an order needs approval. The salesperson gets an email with the decision.
- **Stock:** stock goes down by itself when an order is completed. Every change is kept in a stock ledger.
- **Dashboard:** shows sales, orders, waiting approvals and products that are running low.
- **Team:** managers can add people and give them the sales or manager role.

## How to run it

You need only Docker.

```bash
docker compose up --build
```

Then open **http://localhost:5173**. The first start takes a few minutes and adds demo data.

Hot reload is on. When you save a file in `backend/app` or `frontend/src`, the app updates by itself.

| What | Address |
| --- | --- |
| App | http://localhost:5173 |
| Test email inbox (Mailpit) | http://localhost:8025 |
| API docs | http://localhost:5173/api/docs |
| MySQL | `localhost:3307`, user `godown`, password `godown` |

### Demo logins

The password for all of them is `Demo@1234`.

| Email | Role |
| --- | --- |
| sales@godown.example | Sales |
| sales2@godown.example | Sales |
| manager@godown.example | Manager |
| manager2@godown.example | Manager |

## Complete flow

```mermaid
flowchart TD
    A[Salesperson signs in] --> B[Creates an order: customer, products, quantity]
    B --> C{Enough free stock?}
    C -- No --> D[Order is not saved. The app shows which products are short]
    D --> B
    C -- Yes --> E{Total above 50,000 rupees?}
    E -- No --> F[Order completed. Stock reduced]
    E -- Yes --> G[Order waits for approval. Stock is put on hold]
    G --> H[Managers get an email with a link to the order]
    H --> I{What happens next?}
    I -- Manager approves --> J[Order completed. Stock reduced]
    I -- Manager rejects with a reason --> K[Order rejected. Stock on hold is released]
    I -- Salesperson cancels --> L[Order cancelled. Stock on hold is released]
    J --> M[Salesperson gets an email]
    K --> M
    L --> N[Managers get an email]
```

### Step by step

1. **Set up.** A manager adds products with their price, tax and opening stock. Anyone can add customers. The demo data already has both.
2. **Create the order.** The salesperson picks a customer and adds products. The server takes the price and tax from the database and works out the total.
3. **Check the stock.** If any product is short, nothing is saved and the app says what is short.
4. **Check the total.** With tax, ₹50,000 or less completes the order at once. Above that, the order waits and its stock is put on hold, so nobody else can sell it.
5. **Tell the managers.** Every manager gets an email with a button that opens the order. A manager who created the order cannot approve it, so another manager must decide.
6. **Decide.** The manager approves, or rejects with a reason. The salesperson can cancel until then.
7. **Update everything.** The order status, stock, stock ledger, order history and dashboard are all updated, and the email goes out.

### What changes in each case

| Situation | Order status | Stock | Email |
| --- | --- | --- | --- |
| Total is ₹50,000 or less | Completed | Reduced | None |
| Total is above ₹50,000 | Waiting for approval | Kept on hold | To managers |
| Manager approves | Completed | Reduced | To the salesperson |
| Manager rejects, with a reason | Rejected | Hold released | To the salesperson |
| Salesperson cancels while waiting | Cancelled | Hold released | To managers |

### Try it yourself

1. Sign in as **Karthik, sales** and create an order for 5 tubular batteries. The total is above ₹50,000, so the button says "Send for approval".
2. Open the test inbox at http://localhost:8025. Both managers have an email.
3. In a private window, sign in as **Meera, manager** and open **Approvals**. Approve or reject the order.
4. The salesperson gets the decision by email. If it was approved, the stock goes down.

| New order | Approval |
| --- | --- |
| ![New order](docs/new-order.png) | ![Approval](docs/approval.png) |

## Screens

| Screen | What you can do | Who sees it |
| --- | --- | --- |
| Sign in | Enter email and password, or click a demo account to fill them in | Everyone |
| Dashboard | See sales, waiting approvals, best sellers and low stock for 7, 30 or 90 days | Everyone |
| Orders | Search and filter orders, create a new one, open one to see its history and emails | Everyone |
| Approvals | See the orders that are waiting, then approve or reject them | Manager |
| Products | See price and stock. Managers can also add, edit and change stock | Everyone |
| Stock ledger | See every stock change, with who did it and for which order | Manager |
| Customers | Add and edit customers | Everyone |
| Team | Add people, change their role, or stop them from signing in | Manager |

On the stock bars, green is free to sell, yellow is on hold for approval, red means low stock, and the black line is the reorder level. The screens also work on a phone.

![Sign in](docs/login.png)

## Who can do what

| | Sales | Manager |
| --- | --- | --- |
| Create orders, manage customers | Yes | Yes |
| See orders and sales | Own only | All |
| Approve or reject orders | No | Yes, but not their own |
| Add products, change prices and stock | No | Yes |
| Manage the team | No | Yes |

## Emails and Mailpit

Mailpit is a free tool that works as a test inbox. It starts together with the app and catches every email the app sends, so nothing goes to a real person while testing. Open it at **http://localhost:8025**. It has no login.

| When | Email sent to | Subject |
| --- | --- | --- |
| An order above ₹50,000 is created | Every manager, except the one who created it | SO-00102 needs your approval |
| A manager approves | The person who created the order | SO-00102 was approved |
| A manager rejects | The person who created the order, with the reason | SO-00102 was rejected |
| A waiting order is cancelled | The managers | SO-00102 was cancelled |

The Mailpit inbox, with all four types of email:

![Mailpit inbox](docs/mailpit-inbox.png)

An approval email opened in Mailpit:

![Approval email in Mailpit](docs/mailpit-email.png)

Good to know:

- The button in the email opens the order in the app, after signing in.
- Orders of ₹50,000 or less do not send any email.
- Mailpit starts empty and clears its emails when it is restarted. Orders and products are not affected, because they are in MySQL.
- The order page also lists its emails and shows if each one was sent.

**To send real emails**, for example with Gmail: copy `.env.example` to `.env`, fill in the `SMTP_` lines and run the app again. Then add people with their real email addresses on the Team page.

## API docs (Swagger)

FastAPI creates this page from the code, so it always matches the API. Open it at **http://localhost:5173/api/docs** while the app is running.

To try an endpoint there, first run `POST /api/auth/login` with a demo email and password. The browser keeps the login, so the other endpoints work after that. What you can call depends on the role you signed in with.

<img src="docs/api-docs.png" alt="All API endpoints in Swagger" width="640">

## How the code is organised

```mermaid
flowchart LR
    B[Browser] --> F[React frontend]
    F -- /api --> A[FastAPI backend]
    A --> D[(MySQL)]
    A -- emails --> M[Mailpit or a real mail server]
```

```
backend/app/
  routers/     API endpoints
  services/    business rules: orders, stock, emails, dashboard
  models/      database tables
  schemas/     checks on the data coming in and going out
  core/        settings, database connection, login, errors
backend/migrations/   creates the database tables
backend/tests/        automated tests
frontend/src/
  pages/       one file for each screen
  components/  shared parts such as tables and forms
  lib/         API calls, login session, formatting
```

### Database tables

| Table | Stores |
| --- | --- |
| `users` | People who can sign in, and their role |
| `customers`, `products` | Master data. `products` also has the stock in hand and the stock on hold |
| `orders`, `order_items` | Each order and its lines, with the price on that day |
| `approvals` | Who decided, when, and the comment |
| `order_events` | History shown on the order page |
| `stock_movements` | Every stock change |
| `email_messages` | Every email and whether it was sent |

## Important design choices

- **Two people cannot sell the same stock.** The product rows are locked in MySQL while an order is saved, so orders placed at the same moment are handled one after another.
- **All or nothing.** The order, stock change, history and email are saved in one transaction. If one part fails, nothing is saved.
- **Only one decision counts.** If two managers click at the same time, the first one wins and the second gets a message.
- **Emails never block orders.** An email is saved with the order and sent just after. If the mail server is down, it is tried again, up to 5 times.
- **Safe login.** Passwords are hashed with bcrypt. The login token is in an HttpOnly cookie, which page scripts cannot read.
- **Prices come from the server.** The browser sends only the product and quantity.
- **Always up to date.** Order screens refresh every few seconds, so a manager does not work from an old list.

## Docker commands

Run these inside the project folder.

| What you want to do | Command |
| --- | --- |
| Start everything | `docker compose up --build` |
| Start in the background, so the terminal stays free | `docker compose up -d --build` |
| Stop, and keep the data | `Ctrl+C`, or `docker compose down` if it runs in the background |
| Stop, and delete all data to start fresh | `docker compose down -v` |
| See what is running | `docker compose ps` |
| See the logs of everything | `docker compose logs -f` |
| See only the backend logs | `docker compose logs -f backend` |
| Restart only the backend | `docker compose restart backend` |
| Run the tests | `docker compose run --rm --build tests` |
| Open the database | `docker compose exec db mysql -ugodown -pgodown godown` |

`docker compose up --build` starts four containers:

| Container | What it does | Port on your computer |
| --- | --- | --- |
| `frontend` | React app | 5173 |
| `backend` | FastAPI. Also creates the tables and the demo data at the first start | Only through the frontend, at `/api` |
| `db` | MySQL 8.4 | 3307 |
| `mailpit` | Test email inbox | 8025 |

Good to know:

- Code changes in `backend/app` and `frontend/src` show up by themselves. Run the start command again only after changing `requirements.txt`, `package.json`, a Dockerfile or a setting in `.env`.
- If Docker says a port is already in use, stop the other program that uses it, or change the first number of that port in `docker-compose.yml`, for example `"5174:80"`. If you change the app port, set `FRONTEND_URL` in `.env` too, so the links in the emails still work.

To change the approval limit, copy `.env.example` to `.env`, edit `APPROVAL_LIMIT` and run the app again.

## What I would add next

- Password reset by email and a limit on failed logins
- Returns and partial deliveries
- More approval levels, for example a director for very large orders
