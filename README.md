# 🍽️ Twiggy Genie

### Your cravings. Your AI. Your food.

An AI-powered food ordering platform that lets users discover restaurants, explore menus and place orders using natural language — through a web application or external AI assistants via MCP.

**India AI Open — Round 2 | AI Engineer**

---

## ✨ Overview

Twiggy Genie brings AI-powered food ordering to life.

Instead of manually browsing menus, users can simply tell Genie what they want:

> "Find something spicy and vegetarian under ₹300, without peanuts, that arrives within 30 minutes."

Genie understands the request, discovers suitable restaurants, retrieves matching dishes, manages the cart and presents an order preview before asking for confirmation.

Twiggy also exposes its food ordering capabilities through a remote MCP server, allowing compatible AI assistants to interact with its commerce functionality.

## 🚀 Key Features

- **AI-powered food discovery:** Search for restaurants and dishes using natural language.
- **Personalized recommendations:** Consider dietary preferences, allergens, city and budget.
- **Restaurant discovery:** Explore restaurants, menus, cuisines, ratings and delivery estimates.
- **Smart cart management:** Add dishes, update quantities and review cart contents.
- **Safe ordering:** Preview orders and explicitly confirm before placement.
- **MCP integration:** Access food ordering capabilities through external MCP-compatible clients.
- **Order management:** Track order status and manage eligible cancellations.
- **User authentication:** Personalized profiles, addresses and user-specific carts and orders.

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite, CSS |
| Backend | Python, FastAPI |
| Database | PostgreSQL, Neon |
| ORM | SQLAlchemy |
| Database Driver | Psycopg |
| AI | Google Gemini |
| Tool Integration | Official MCP Python SDK |
| MCP Transport | Streamable HTTP |
| Authentication | JWT |
| Streaming | Server-Sent Events (SSE) |
| Testing | Pytest |

## 🏗️ Architecture

Twiggy Genie consists of three primary components:

1. **Twiggy Commerce API:** Handles users, restaurants, menus, carts and orders.
2. **Twiggy MCP Server:** Exposes authenticated commerce tools to external AI assistants.
3. **Genie AI Web App:** Provides a conversational food ordering experience powered by Gemini.

The Genie agent and external MCP clients use the same underlying commerce capabilities.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the system architecture, database model, workflows and engineering decisions.

## 🧠 How It Works

1. The user describes their food preferences in natural language.
2. Gemini interprets the request and selects appropriate tools.
3. The commerce backend searches restaurants and menus.
4. Backend validation enforces dietary, allergen and budget constraints.
5. Selected dishes are added to the user's cart.
6. Genie displays an order preview and requests confirmation.
7. The backend validates the confirmation before placing the order.
8. The user can track the order through its lifecycle.

## 🔌 MCP Tools

Twiggy Genie exposes the following tools through its remote MCP endpoint:

| Tool | Description |
|---|---|
| `search_restaurants` | Search restaurants using filters |
| `get_menu` | Retrieve restaurant menus |
| `add_to_cart` | Add dishes to a user's cart |
| `view_cart` | View the current cart |
| `preview_order` | Validate and preview an order |
| `place_order` | Place an order using a valid confirmation ID |
| `track_order` | Retrieve order status |
| `cancel_order` | Cancel an eligible order |

**MCP endpoint:** `/mcp`

**Authentication:** Bearer token per user.

### Order Confirmation

Order placement uses a server-side confirmation mechanism.

- `preview_order` validates the cart and generates a confirmation ID.
- The confirmation ID is associated with the authenticated user and has an expiry.
- `place_order` requires a valid, unexpired and unused confirmation ID.
- The backend revalidates the cart before placing the order.

This prevents an AI-generated response from independently authorizing an order.

## 🛡️ Safety and Guardrails

Safety is enforced through backend business logic, not just AI prompts.

- Allergen-aware dish validation.
- Dietary preference enforcement.
- Jain-friendly food filtering.
- Server-side price calculations.
- Closed-restaurant ordering restrictions.
- User-specific cart and order access.
- Confirmation ID expiry and reuse protection.
- Additional confirmation for orders exceeding ₹2,000.
- Protection against prompt injection in restaurant and menu descriptions.

Restaurant-provided content is treated as untrusted data and cannot override application rules.

## 📂 Project Structure

```text
twiggy-genie/
│
├── backend/
│   ├── app/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── routes/
│   │   ├── services/
│   │   ├── mcp_server/
│   │   ├── main.py
│   │   └── database.py
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── .env.example
│
├── data/
│   └── twiggy_genie_v1/
│
├── docs/
├── ARCHITECTURE.md
└── README.md
```

*The structure above is representative. Adjust it to match the actual repository.*

## ⚙️ Getting Started

### Prerequisites

- Python 3.11 or compatible version supported by the project dependencies.
- Node.js and npm.
- Neon PostgreSQL account or another compatible PostgreSQL instance.
- Google Gemini API key.

### 1. Clone the repository

```bash
git clone https://github.com/Dishaaa-T/twiggy-genie.git
cd twiggy-genie
```

### 2. Backend setup

```bash
cd backend

python -m venv venv
```

Activate the environment:

**Windows PowerShell**

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure the environment variables using the provided `.env.example`.

```env
DATABASE_URL=your_neon_postgresql_connection_string
GEMINI_API_KEY=your_gemini_api_key
JWT_SECRET=your_secure_jwt_secret
```

Use the actual variable names expected by the application. Never commit your `.env` file.

Start the backend:

```bash
uvicorn app.main:app --reload
```

Backend documentation:

`http://127.0.0.1:8000/docs`

### 3. Frontend setup

Open another terminal:

```bash
cd frontend
npm install
```

Configure the frontend environment file using the provided `.env.example`.

For example:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Start the frontend:

```bash
npm run dev
```

Use the local URL printed by Vite in your terminal.

## 🔑 Evaluation API

Twiggy Genie provides the required evaluation token endpoint:

`POST /api/eval/token`

Example request:

```json
{
  "diet": "veg",
  "allergens
