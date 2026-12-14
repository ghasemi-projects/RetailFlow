# RetailFlow

[![Python](https://img.shields.io/badge/Python-3.12%2B-blue?logo=python)](https://www.python.org/)
[![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite)](https://www.sqlite.org/)
[![CI](https://github.com/ghasemi-projects/RetailFlow/actions/workflows/ci.yml/badge.svg)](https://github.com/ghasemi-projects/RetailFlow/actions/workflows/ci.yml)

An object-oriented inventory and order management system built with Python and SQLite, featuring layered architecture, atomic transactions, and automated testing.

## Features

- Product, customer, and supplier management
- Inventory tracking and stock validation
- Multi-product orders and automatic stock updates
- Order cancellation and status management
- Inventory valuation and sales reporting
- Atomic transactions and exception handling

## Tech Stack

`Python` `OOP` `SQLite` `SQL` `Pytest` `Ruff` `Git` `GitHub Actions`

## Architecture

```text
CLI → Services → Repositories → SQLite
```

Layered architecture with separation of business logic, data persistence, and user interaction.

## Getting Started

```bash
git clone https://github.com/ghasemi-projects/RetailFlow.git
cd RetailFlow
python -m venv .venv
```

**Windows**

```powershell
.\.venv\Scripts\Activate.ps1
```

**Linux / macOS**

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -e ".[dev]"
```

## Usage

```bash
python -m retailflow.cli.main
```

## Testing

- **306 passing tests** in the latest local run
- Unit and integration testing
- Automated CI with GitHub Actions

```bash
python -m pytest
python -m ruff check .
```
