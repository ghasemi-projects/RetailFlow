# RetailFlow

**An Object-Oriented Inventory and Order Management System built with Python and SQLite.**

## Overview

RetailFlow is a command-line application for managing products, customers, suppliers, inventory operations, and customer orders.

The project demonstrates practical Python development skills, including object-oriented programming, layered architecture, database management, transaction handling, input validation, and automated testing.

## Features

### Product Management
- Create, view, update, and delete products.
- Manage product prices, stock quantities, and discounts.
- Calculate discounted prices.

### Customer Management
- Create, view, update, and delete customer records.
- Validate customer information.
- Prevent duplicate email addresses.

### Supplier Management
- Manage supplier information.
- Perform CRUD operations with database validation.

### Inventory Management
- Record stock-in and stock-out operations.
- Maintain an inventory transaction history.
- Prevent insufficient-stock operations.
- Use database transactions to ensure data consistency.

### Order Management
- Create orders containing multiple products.
- Calculate order totals using `Decimal`.
- Automatically deduct stock when an order is created.
- Cancel eligible orders and restore inventory.
- Manage order status transitions.
- Preserve historical product prices and discounts in order items.

### Reports
- Calculate total inventory valuation.
- Identify low-stock products.
- Display top-selling products.
- Generate sales reports for a selected date range.

## Technologies

- Python 3.12+
- Object-Oriented Programming (OOP)
- SQLite
- SQL
- Pytest
- Ruff
- Git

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

The project follows a layered architecture:

- **Models:** Represent business entities and enforce data validation.
- **Repositories:** Handle database operations and data persistence.
- **Services:** Implement business rules and coordinate operations.
- **Database:** Manage SQLite connections and database schema.
- **Exceptions:** Define custom exceptions for business errors.
- **CLI:** Provide an interactive command-line interface.

Database transactions are used for critical operations such as inventory changes, order creation, and order cancellation to maintain data consistency.

## Installation

Clone the repository:

```bash
git clone <repository-url>
cd RetailFlow
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install the project and development dependencies:

```bash
python -m pip install -e ".[dev]"
```

## Usage

Run the application:

```bash
python -m retailflow.cli.main
```

The application provides an interactive menu for managing products, customers, suppliers, inventory, orders, and reports.

## Testing

Run all tests:

```bash
python -m pytest
```

Run code quality checks:

```bash
python -m ruff check .
```

## Project Status

The core inventory and order management functionality is implemented.

- Interactive command-line interface
- SQLite database integration
- Unit and integration tests
- Automated code quality checks

## License

No license has been selected yet.