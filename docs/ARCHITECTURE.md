# Twiggy Genie — System Architecture

## 1. Project Overview

Twiggy Genie is an AI-powered food ordering platform that allows users to discover restaurants, explore menus, manage carts and place orders using natural language.

It supports two interaction methods:

- **Genie Web App:** Users interact with an AI food assistant through a React interface.
- **External AI Assistants:** MCP-compatible clients can access Twiggy's food ordering capabilities through a remote MCP server.

The system is designed around secure user authentication, personalized food recommendations, backend-enforced dietary restrictions and explicit order confirmation.

## 2. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite, CSS |
| Backend | Python, FastAPI |
| Database | PostgreSQL (Neon) |
| ORM | SQLAlchemy |
| Database Driver | Psycopg |
| AI Model | Google Gemini |
| AI Integration | Gemini tool/function calling |
| AI Tool Protocol | Official MCP Python SDK |
| MCP Transport | Streamable HTTP |
| Authentication | JWT |
| Streaming | Server-Sent Events (SSE) |
| Testing | Pytest |

## 3. High-Level Architecture

```mermaid
flowchart TD
    U[User] --> FE[React Web Application]
    C[External MCP Client] --> MCP

    FE --> API[FastAPI Backend]
    FE --> AG[Genie AI Agent]

    AG --> GEM[Google Gemini API]
    AG --> MCP

    MCP[MCP Server - Streamable HTTP]
    MCP --> SVC[Commerce Services]
    API --> SVC

    SVC --> DB[(Neon PostgreSQL)]

    DB --> R[Restaurants and Dishes]
    DB --> CART[Carts and Cart Items]
    DB --> ORD[Orders and Order History]
    DB --> USER[Users and Addresses]
```

The React application communicates with the FastAPI backend. Genie uses Gemini for natural-language understanding and tool calling. The MCP server exposes the same commerce capabilities to external AI clients.

The commerce services enforce business rules and interact with the PostgreSQL database.

## 4. Main Components

### 4.1 Frontend

The frontend is developed using React and Vite.

Responsibilities:

- User registration and login.
- Restaurant discovery and filtering.
- Restaurant menu browsing.
- Genie AI conversational interface.
- Streaming assistant responses.
- Cart management.
- Order preview and confirmation.
- Order history and tracking.
- User profile and food preferences.

The frontend communicates with the backend through HTTP APIs and SSE where streaming is supported.

### 4.2 FastAPI Backend

FastAPI provides the application's REST API and core business logic.

Responsibilities:

- Authentication and authorization.
- User profile management.
- Restaurant and menu APIs.
- Cart operations.
- Order creation and management.
- Order status simulation.
- Dietary and allergen validation.
- Evaluation token generation.

The backend acts as the trusted layer for validating requests and enforcing ordering rules.

### 4.3 Genie AI Agent

Genie uses Google Gemini to understand natural-language food requests.

Example:

"I want spicy vegetarian food under ₹300 without peanuts."

The agent interprets the request and uses available commerce tools to:

1. Search suitable restaurants.
2. Retrieve matching menu items.
3. Add selected dishes to the cart.
4. Handle follow-up instructions.
5. Display the cart preview.
6. Request explicit confirmation before ordering.

The agent must not independently bypass backend validation or place orders without a valid confirmation.

### 4.4 MCP Server

The MCP server exposes Twiggy's commerce capabilities to external AI assistants.

Endpoint:

`/mcp`

Transport:

Streamable HTTP

Authentication:

Bearer token associated with an individual user.

Exposed tools:

| Tool | Responsibility |
|---|---|
| `search_restaurants` | Search restaurants using filters |
| `get_menu` | Retrieve restaurant menus |
| `add_to_cart` | Add dishes to the user's cart |
| `view_cart` | Retrieve the current cart |
| `preview_order` | Validate and preview an order |
| `place_order` | Place an order using a valid confirmation ID |
| `track_order` | Retrieve order status |
| `cancel_order` | Cancel an eligible order |

The MCP server uses the commerce functionality while preserving user-level authorization and backend validation.

## 5. Database Design

The application uses PostgreSQL hosted on Neon.

The primary data entities are:

| Table | Purpose |
|---|---|
| `app_users` | User accounts and preferences |
| `user_addresses` | Delivery addresses |
| `restaurants` | Restaurant information |
| `dishes` | Menu items and food attributes |
| `carts` | User shopping carts |
| `cart_items` | Items within carts |
| `orders` | Order records |
| `order_items` | Items associated with orders |
| `order_confirmations` | Order preview confirmation records |
| `order_status_history` | Order lifecycle history |

### Entity Relationships

```mermaid
erDiagram
    APP_USERS ||--o{ USER_ADDRESSES : has
    APP_USERS ||--o{ CARTS : owns
    APP_USERS ||--o{ ORDERS : places
    RESTAURANTS ||--o{ DISHES : offers
    RESTAURANTS ||--o{ ORDERS : receives
    CARTS ||--o{ CART_ITEMS : contains
    DISHES ||--o{ CART_ITEMS : selected
    ORDERS ||--o{ ORDER_ITEMS : contains
    DISHES ||--o{ ORDER_ITEMS : references
    ORDERS ||--o{ ORDER_STATUS_HISTORY : tracks
    ORDERS ||--o{ ORDER_CONFIRMATIONS : confirms
```

Every cart and order is associated with its owning user. User-specific authorization is applied to operations involving private data.

## 6. Order Lifecycle and Confirmation

Order processing follows this lifecycle:

```mermaid
stateDiagram-v2
    [*] --> PLACED
    PLACED --> ACCEPTED
    ACCEPTED --> PREPARING
    PREPARING --> OUT_FOR_DELIVERY
    OUT_FOR_DELIVERY --> DELIVERED
    PLACED --> CANCELLED
    ACCEPTED --> CANCELLED
```

The order lifecycle is driven by the application's status simulator and permitted cancellation rules.

### Confirmation Workflow

A two-step confirmation mechanism protects order placement.

```mermaid
sequenceDiagram
    participant U as User
    participant G as Genie
    participant B as Backend
    participant D as Database

    U->>G: Request food
    G->>B: Search and update cart
    B->>D: Validate cart
    U->>G: Request order preview
    G->>B: preview_order
    B->>D: Store confirmation ID and expiry
    B-->>G: Return order preview
    G-->>U: Display total and items
    U->>G: Explicit confirmation
    G->>B: place_order with confirmation ID
    B->>D: Validate and consume confirmation
    B-->>G: Return order result
    G-->>U: Display order confirmation
```

A confirmation ID must:

- Belong to the authenticated user.
- Be valid and unexpired.
- Not have been consumed previously.
- Match the cart state that was previewed.

The backend is responsible for enforcing these checks.

## 7. Security and Guardrails

Security and ordering constraints are enforced in application code.

Key protections include:

1. JWT-based authentication.
2. User-specific cart and order access.
3. Password hashing.
4. Server-side price calculations.
5. Allergen validation before adding dishes.
6. Dietary preference validation.
7. Revalidation during checkout.
8. Closed-restaurant ordering restrictions.
9. Confirmation ID validation.
10. Protection against reused or expired confirmations.
11. Protection against prompt injection in restaurant and menu descriptions.

Restaurant descriptions and menu content are treated as untrusted data. They cannot modify system instructions, delivery addresses or confirmation requirements.

Orders exceeding ₹2,000 require additional explicit confirmation.

## 8. Evaluation and Testing

The project includes an evaluation framework based on the supplied sample user intents.

The evaluation process is designed to measure:

- Task success rate.
- Dietary and allergen constraint violations.
- Average tool calls.
- Average response latency.
- Estimated API cost.

Important functional test cases include:

- Restaurant discovery.
- Dietary preference enforcement.
- Allergen filtering.
- Multi-turn cart modifications.
- Invalid confirmation IDs.
- Expired confirmation IDs.
- Order placement without confirmation.
- User data isolation.
- Prompt injection in restaurant descriptions.

Actual evaluation results should be recorded in README.md after running the evaluation script.

## 9. Key Engineering Trade-offs

| Decision | Reason |
|---|---|
| FastAPI | Python ecosystem and convenient API development |
| Neon PostgreSQL | Managed relational database without local PostgreSQL setup |
| Gemini | Natural-language understanding and tool calling |
| MCP | Standardized access to commerce tools from external AI clients |
| Shared commerce services | Consistent business rules across web and MCP interfaces |
| SSE | Incremental assistant response delivery |
| Server-side confirmation IDs | Prevents unauthorized or accidental order placement |

## 10. Deployment Architecture

The application is designed to use separately deployed frontend and backend services.

```mermaid
flowchart TD
    USER[Public Users] --> HOST[Frontend Hosting]
    HOST --> FRONT[React Application]
    FRONT --> BACK[FastAPI Backend Hosting]
    BACK --> NEON[(Neon PostgreSQL)]
    BACK --> GEMINI[Gemini API]
    CLIENT[External MCP Clients] --> MCP[Public MCP Endpoint]
    MCP --> BACK
```

Production configuration requires:

- Public frontend URL.
- Public backend API URL.
- Configured CORS origins.
- Neon database connection string.
- Gemini API key.
- JWT secret.
- Secure environment variable management.
- Working MCP endpoint.

Secrets must never be committed to the repository or exposed in frontend code.

## 11. Future Improvements

Potential extensions include:

- Voice-based ordering.
- Hinglish conversations.
- Group ordering.
- Preference memory from previous orders.
- Real-time order tracking.
- Improved agent evaluation and observability.

---

**Project:** Twiggy Genie  
**Challenge:** India AI Open — Round 2, AI Engineer  
**Repository:** https://github.com/Dishaaa-T/twiggy-genie