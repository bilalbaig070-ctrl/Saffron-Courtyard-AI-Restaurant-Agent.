# Saffron Courtyard — AI Restaurant Agent

A Streamlit restaurant assistant with a local knowledge base, food-order intake, 90-minute table reservations, complaint recording, order cancellation, and CSV-backed records. The optional Pydantic AI FAQ layer uses `OPENAI_API_KEY`; core workflows run without an API key.

## Features
- Menu, price, hours, delivery and policy questions grounded in `knowledge_base.json`.
- Validated orders with item quantities, minimum subtotal, delivery fee and confirmation.
- Explicit **Demo/testing mode** that simulates an order at 18:00 using fictional data only; it is not a real restaurant order. Normal mode enforces current restaurant hours.
- Table reservations for 90 minutes with table-capacity selection and overlap prevention.
- Complaints require a valid Order ID; cancellation is limited to the configured time window.
- CSV storage in `data/`; CSV files retain the required columns and use fictional demo details only.

## Architecture
```mermaid
flowchart TD
  A[Customer] --> B[Streamlit UI: app.py]
  B --> C[restaurant_agent.py: validation and business rules]
  C --> D[knowledge_base.json]
  C --> E[data CSV files]
  E --> F[orders.csv]
  E --> G[reservations.csv]
  E --> H[complaints.csv]
  B -. optional FAQ .-> I[Pydantic AI + OPENAI_API_KEY]
```

## Run locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Run tests
```bash
python -m unittest discover -s tests -v
```

## Google Colab
Open the included `Saffron_Courtyard_AI_Restaurant_Agent.ipynb` in Google Colab and run its cells in order. The notebook builds the app and starts Streamlit.

## Demo and screenshots
See `demo/Restaurant_Agent_Demo.mp4` and `screenshots/`. Use fictional customer details only. The successful reservation screenshot has guest details redacted.

## Privacy and safety
- Do not commit `.env`, API keys, Streamlit secrets, or real customer information.
- The included sample order uses fictional customer details (`Demo Customer`, `demo@example.com`). The application appends new order, reservation and complaint records to the matching CSV files.
- Demo/testing mode is for classroom simulation only and does not send an order to a restaurant.

## Demo Video

Watch the project demonstration:

[Watch Demo Video](https://drive.google.com/file/d/1gZzw6YlprNxMYCgwxXP3QGWUcuQI9nJg/view?usp=drivesdk)
