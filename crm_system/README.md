# Customer Lifecycle CRM

## Overview

This is a comprehensive Customer Lifecycle CRM system designed to manage leads, convert them to customers, and track all interactions and activities throughout the customer journey. The system includes robust activity timeline tracking, rule engine automation, and AI-powered insights to streamline sales and customer service processes.

## Key Features

- **Lead Management**: Capture and manage potential customers with detailed information
- **Activity Timeline**: Track all interactions (calls, emails, meetings, etc.)
- **Rule Engine**: Automated workflows and business rules
- **AI Integration**: Smart suggestions and predictive analytics
- **Customer Conversion**: Streamlined lead-to-customer process
- **Payment Tracking**: Comprehensive payment and subscription management
- **Feature Subscriptions**: Track customer subscriptions and access
- **Issue Tracking**: Customer support and problem resolution
- **Feedback Collection**: Customer satisfaction and experience tracking

## Technology Stack

### Backend
- **Framework**: FastAPI (Python)
- **Database**: PostgreSQL with SQLAlchemy ORM
- **API Design**: RESTful with OpenAPI documentation
- **Authentication**: JWT + RBAC
- **Environment**: Docker + Local development

### Frontend
- **Framework**: Next.js with TypeScript
- **Styling**: Tailwind CSS + shadcn/ui
- **State Management**: Zustand
- **HTTP Client**: Axios

## Installation

### Prerequisites
- Python 3.8+
- Node.js 18+
- PostgreSQL 12+

### Setup Steps

```bash
# Clone repository
git clone https://github.com/your-org/customer-lifecycle-crm.git
cd customer-lifecycle-crm

# Install Python dependencies
pip install -r requirements.txt

# Install Node.js dependencies
cd frontend
npm install

# Set up environment
# Copy .env.example to .env
# Edit .env with your configuration

cd ..

# Initialize database
python scripts/init_db.py

# Start the application
python run_server.py
```

## Database Schema

### Tables

1. **leads**
   - id (PK)
   - name
   - email
   - phone
   - source
   - status (new, contacted, interested, converted)
   - created_at
   - org_id (for multi-tenancy)

2. **activities**
   - id (PK)
   - lead_id (FK)
   - customer_id (FK) (nullable - for customer activities)
   - activity_type
   - title
   - description
   - user_id (who performed the activity)
   - activity_data (JSON)
   - start_time
   - end_time
   - duration
   - created_at

3. **customers**
   - id (PK)
   - lead_id (FK) (nullable - legacy reference)
   - name
   - email
   - phone
   - company_name
   - created_at

4. **payments**
   - id (PK)
   - customer_id (FK)
   - amount
   - payment_type
   - status
   - payment_date
   - invoice_number
   - due_date

5. **customer_features**
   - id (PK)
   - customer_id (FK)
   - feature_name
   - status
   - start_date
   - end_date
   - price

6. **issues**
   - id (PK)
   - customer_id (FK)
   - title
   - description
   - status (open, in_progress, resolved)
   - priority
   - created_at
   - resolved_at

7. **feedback**
   - id (PK)
   - customer_id (FK)
   - rating
   - comments
   - created_at

### Relationships

- Leads can have multiple activities
- Activities can be for leads or customers
- Customers are created from qualified leads
- Customers can have multiple payments, features, issues, and feedback

## API Endpoints

### Leads API
```bash
GET /api/leads                    # List leads with filters
POST /api/leads                   # Create new lead
GET /api/leads/{id}              # Get lead by ID
PUT /api/leads/{id}              # Update lead
DELETE /api/leads/{id}           # Delete lead
POST /api/leads/{id}/convert     # Convert lead to customer
GET /api/leads/{id}/activities    # Get lead activities
POST /api/leads/{id}/activities   # Add activity to lead
```

### Activities API
```bash
GET /api/activities           # List all activities with filters
POST /api/activities          # Create new activity
GET /api/activities/{id}      # Get activity by ID
PUT /api/activities/{id}      # Update activity
DELETE /api/activities/{id}   # Delete activity
```

### Customers API
```bash
GET /api/customers                    # List customers
GET /api/customers/{id}              # Get customer by ID
GET /api/customers/{id}/activities    # Get customer activities
GET /api/customers/{id}/payments      # Get customer payments
GET /api/customers/{id}/features      # Get customer features
GET /api/customers/{id}/issues        # Get customer issues
GET /api/customrs/{id}/feedback       # Get customer feedback
```

### Payments API
```bash
POST /api/customers/{id}/payments     # Add payment
GET /api/customers/{id}/payments      # Get payment history
```

### Features API
```bash
POST /api/customers/{id}/features     # Assign feature
GET /api/customers/{id}/features      # Get customer features
```

### Issues API
```bash
POST /api/customers/{id}/issues      # Create issue
GET /api/customers/{id}/issues       # Get customer issues
PUT /api/issues/{id}                 # Update issue
```

### Feedback API
```bash
POST /api/customers/{id}/feedback     # Add feedback
GET /api/customers/{id}/feedback      # Get customer feedback
```

## Rule Engine

The rule engine allows for automated workflows based on activities and conditions:

### Example Rules
```json
{
  "id": "high_priority_lead",
  "name": "High Priority Lead Alert",
  "conditions": [
    {"field": "lead_score", "operator": ">", "value": 80},
    {"field": "status", "operator": "equals", "value": "new"}
  ],
  "actions": [
    {"type": "send_notification", "channels": ["email", "slack"]},
    {"type": "assign_to", "user_id": 123}
  ],
  "priority": 10
}
```

## AI Integration (powered by OpenRouter)

### Smart Activity Categorization
- Automatic categorization of activities (call, email, meeting, note, status_change)
- Summarizes activity descriptions using LLM
- Returns category + summary + suggested next action

### Next-Action Suggestion
- Suggest next best action for a lead based on status, score, and recent activity
- Context-aware reasoning from lead timeline

## Environment Setup

### .env Example
```env
# Database Configuration
DATABASE_URL=postgresql://user:password@localhost/crm_db

# Server Configuration
HOST=0.0.0.0
PORT=8000
DEBUG=true

# API Configuration
API_PREFIX=/api
CORS_ORIGINS=http://localhost:3000,http://localhost:3001

# Email Configuration (for notifications)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your@email.com
SMTP_PASS=your_password

# Security
SECRET_KEY=your_secret_key_here

# AI Configuration (OpenRouter — supports OpenAI, Anthropic, Google, and open models)
OPENROUTER_API_KEY=sk-or-v1-your-key-here
```

## Development

### Running the Application
```bash
# Start backend
python run_server.py

# Start frontend (in another terminal)
cd frontend
npm run dev
```

### Running Tests
```bash
# Run Python tests
pytest tests/

# Run frontend tests
npm test
```

## Deployment

### Docker Setup
```dockerfile
# Dockerfile for backend
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

# Dockerfile for frontend
FROM node:18-alpine
WORKDIR /app
COPY frontend/package*.json ./
RUN npm install --production
COPY frontend/ .
EXPOSE 3000
CMD ["npm", "start"]
```

### docker-compose.yml
```yaml
version: '3.8'
services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    env_file:
      - .env
    depends_on:
      - db
    restart: unless-stopped

  frontend:
    build: ./frontend
    ports:
     
