# Godown: Sales and Inventory Management System

Godown is a web app for a small business that sells goods from its own stock. The team uses it to manage products, customers, stock and sales orders. Big orders need a manager's approval before they go through.

**Tech used:** React, FastAPI, Python, MySQL, Docker

![Dashboard](docs/dashboard.png)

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

| What | Address |
| --- | --- |
| App | http://localhost:5173 |
| Test email inbox | http://localhost:8025 |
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

## Try the approval flow

1. Sign in as **Karthik, sales** and create an order for 5 tubular batteries. The total is above ₹50,000, so the button says "Send for approval".
2. Open the test inbox at http://localhost:8025. Both managers have an email.
3. In a private window, sign in as **Meera, manager** and open **Approvals**. Approve or reject the order.
4. The salesperson gets the decision by email. If it was approved, the stock goes down.

| New order | Approval |
| --- | --- |
| ![New order](docs/new-order.png) | ![Approval](docs/approval.png) |

## What happens to an order

| Situation | Order status | Stock | Email |
| --- | --- | --- | --- |
| Total is ₹50,000 or less | Completed | Reduced | None |
| Total is above ₹50,000 | Waiting for approval | Kept on hold | To managers |
| Manager approves | Completed | Reduced | To the salesperson |
| Manager rejects, with a reason | Rejected | Hold released | To the salesperson |
| Salesperson cancels while waiting | Cancelled | Hold released | To managers |

"On hold" means nobody else can sell that stock while the order is waiting.

## Who can do what

| | Sales | Manager |
| --- | --- | --- |
| Create orders, manage customers | Yes | Yes |
| See orders and sales | Own only | All |
| Approve or reject orders | No | Yes, but not their own |
| Add products, change prices and stock | No | Yes |
| Manage the team | No | Yes |

## How the code is organised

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

## Useful commands

```bash
# Run the tests
docker compose run --rm --build tests

# Delete all data and start fresh
docker compose down -v

# Develop with hot reload: saved changes show up without a rebuild
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build
```

To change the approval limit or send real emails through Gmail, copy `.env.example` to `.env` and edit it.

## What I would add next

- Password reset by email and a limit on failed logins
- Returns and partial deliveries
- More approval levels, for example a director for very large orders
