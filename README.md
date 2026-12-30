# StylrAI — AI-Powered Fashion Store

StylrAI is a Django-based fashion e-commerce demo featuring an AI-powered personal fashion stylist. Users can explore a fashion catalogue, discover products, manage a shopping cart, and receive conversational fashion advice through an AI chatbot.

## Features

### Fashion Store
- Browse a catalogue of 44,441 fashion products.
- Search and filter products.
- Sort and paginate product listings.
- View individual product details.
- Explore related products.
- View product images and demo prices.

### Shopping Cart and Checkout
- Session-based shopping cart.
- Add, update, and remove products.
- Demo Cash on Delivery checkout.
- Delivery address collection.
- No persistent customer order history.

### AI Fashion Stylist
- Conversational fashion assistance.
- Outfit and occasion styling advice.
- Colour combination suggestions.
- Product discovery using natural-language queries.
- Catalogue filtering by gender, colour, product type, and budget.
- Context-aware follow-up conversations.
- Actual catalogue products displayed separately from AI-generated advice.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, Django |
| Frontend | HTML, CSS, JavaScript |
| Database | PostgreSQL |
| AI integration | Groq API |
| AI model | openai/gpt-oss-20b |
| Database driver | Psycopg |
| Environment configuration | python-dotenv |
| Product data processing | Python, CSV |

## Project Structure

```text
StylrAI/
├── ai_engine/
│   ├── prompts/
│   ├── services/
│   └── utils/
├── apps/
│   └── catalog/
├── config/
├── documentation/
│   └── DATASET_DOCUMENTATION.md
├── scripts/
│   └── prepare_dataset.py
├── static/
├── templates/
├── media/
├── .env
├── .gitignore
├── manage.py
└── requirements.txt
```

## AI Stylist Architecture

The AI Stylist uses a backend-controlled catalogue retrieval approach.

1. The user sends a fashion-related message.
2. Django receives the message and conversation history.
3. The catalogue service extracts relevant search criteria.
4. PostgreSQL retrieves matching products.
5. The catalogue summary is supplied to the Groq-powered language model.
6. The AI generates fashion advice.
7. Django returns the response and actual matching product data.
8. The frontend displays the response and product cards.

Product names, prices, images, and links are retrieved from the database rather than invented by the language model.

## Dataset

**Source:** [Myntra Fashion Product Images Small](https://www.kaggle.com/datasets/paramaggarwal/fashion-product-images-small)

- Original metadata records: 44,446
- Successfully processed products: 44,441
- Rejected records: 5
- Duplicate product IDs: 0 in the audited source dataset.

Product prices are synthetic demo values between ₹299 and ₹2,999. Sizes and availability are also demonstration settings, not actual inventory information.

See `documentation/DATASET_DOCUMENTATION.md` for processing details.

## Local Setup

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd StylrAI
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b
```

Configure your PostgreSQL database connection in Django settings using your local database credentials.

Never commit your `.env` file or API key.

### 5. Prepare the database

Create a PostgreSQL database and run:

```bash
python manage.py migrate
```

Prepare and import the product dataset using the project's dataset preparation and database import workflow.

### 6. Start the development server

```bash
python manage.py runserver
```

Open:

```text
http://127.0.0.1:8000/
```

AI Stylist:

```text
http://127.0.0.1:8000/stylist/
```

## Important Notes

- This is a learning and demonstration project.
- Product prices are randomly generated demonstration values.
- Catalogue availability does not represent live stock inventory.
- Checkout is a demonstration flow, not a production payment system.
- Customer order history is not stored.
- The AI Stylist requires a valid Groq API key.

## Future Scope

- Improve conversational product discovery.
- Improve styling responses and follow-up handling.
- Enhance storefront usability and accessibility.
- Prepare the application for production deployment.

## Author

**Sameer Meer**

Computer Science and Engineering Graduate

Hyderabad, Telangana, India