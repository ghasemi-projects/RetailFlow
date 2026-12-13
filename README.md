# RetailFlow

**An Object-Oriented Inventory and Order Management System built with Python and SQLite.**

## Overview

RetailFlow is a command-line application designed to manage products, customers, suppliers, inventory operations, and customer orders.

The project demonstrates practical Python development concepts, including object-oriented programming, layered architecture, database management, transaction handling, input validation, exception handling, and automated testing.

## Features

### Product Management
- Create, view, update, and delete products.
- Manage product prices, stock quantities, and discounts.
- Calculate discounted prices.
- Validate product information.

### Customer Management
- Create, view, update, and delete customer records.
- Validate customer information.
- Prevent duplicate email addresses.

### Supplier Management
- Create, view, update, and delete supplier records.
- Validate supplier information.
- Enforce database constraints.

### Inventory Management
- Record stock-in and stock-out operations.
- Maintain a complete inventory transaction history.
- Prevent operations that would result in insufficient stock.
- Use database transactions to ensure data consistency.
- Automatically restore inventory when eligible orders are cancelled.

### Order Management
- Create orders containing multiple products.
- Calculate order totals using Python's `Decimal` type.
- Automatically deduct stock when an order is created.
- Cancel eligible orders and restore inventory.
- Manage order status transitions.
- Preserve historical product prices and discounts in order items.
- Prevent invalid order status transitions.

### Reports
- Calculate total inventory valuation.
- Identify low-stock products.
- Display top-selling products.
- Generate sales reports for a selected date range.

## Technologies

- **Python 3.12+**
- **Object-Oriented Programming (OOP)**
- **SQLite**
- **SQL**
- **Pytest**
- **Ruff**
- **Git and GitHub**

## Project Structure

```text
RetailFlow/
├── src/
│   └── retailflow/
│       ├── cli/
│       ├── database/
│       ├── exceptions/
│       ├── models/
│       ├── repositories/
│       └── services/
├── tests/
│   ├── unit/
│   └── integration/
├── docs/
├── scripts/
├── README.md
└── pyproject.toml
```

## Architecture

The project follows a layered architecture to separate responsibilities and improve maintainability.

- **Models:** Represent business entities and enforce data validation.
- **Repositories:** Handle database operations and data persistence.
- **Services:** Implement business rules and coordinate application operations.
- **Database:** Manage SQLite connections, schema creation, and database configuration.
- **Exceptions:** Define custom exceptions for business-related errors.
- **CLI:** Provide an interactive command-line interface.

Database transactions are used for critical operations, including inventory updates, order creation, and order cancellation, to maintain data consistency and prevent partial database updates.

## Installation

### Prerequisites

- Python 3.12 or higher
- Git

### 1. Clone the repository

```bash
git clone https://github.com/ghasemi-projects/RetailFlow.git
cd RetailFlow
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the virtual environment

On Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

On macOS and Linux:

```bash
source .venv/bin/activate
```

### 4. Install the project and development dependencies

```bash
python -m pip install -e ".[dev]"
```

## Usage

Start the application:

```bash
python -m retailflow.cli.main
```

The interactive command-line interface provides menu-based access to product, customer, supplier, inventory, order, and reporting operations.

## Testing

The project includes unit tests and integration tests using Pytest.

Run the complete test suite:

```bash
python -m pytest
```

Run code quality checks using Ruff:

```bash
python -m ruff check .
```

## Project Status

**Core functionality implemented.** The project is undergoing continuous improvements and further development.

### Implemented
- Interactive command-line interface
- SQLite database integration
- Product, customer, and supplier management
- Inventory tracking and transaction history
- Order creation, cancellation, and status management
- Sales and inventory reporting
- Unit and integration tests
- Automated code quality checks

## License

No license has been selected yet.