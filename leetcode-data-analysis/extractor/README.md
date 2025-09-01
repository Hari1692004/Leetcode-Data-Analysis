# LeetCode Submission Extractor

A Python tool for extracting your LeetCode submission history and problem metadata, designed to work with BigQuery for advanced analysis.

## Features
- Extracts complete submission history from LeetCode
- Fetches detailed problem metadata
- Stores data in SQLite database
- Exports data in BigQuery-compatible format
- Handles rate limiting and pagination
- Tracks submission attempts and success rates

## Prerequisites
- Python 3.8 or higher
- LeetCode account
- Active LeetCode session

## Installation
1. Create and activate a virtual environment:
```bash
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
.venv\Scripts\activate     # Windows
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Configuration
1. Copy the example configuration:
```bash
cp config.example.env .env
```

2. Get your LeetCode session cookie and CSRF token:
   - Log into LeetCode in your browser
   - Open Developer Tools (F12)
   - Go to Application > Cookies > leetcode.com
   - Copy the values for `LEETCODE_SESSION` and `csrftoken`

3. Update `.env` with your credentials:
```env
LEETCODE_SESSION=your_session_cookie
CSRF_TOKEN=your_csrf_token
```

## Usage

### Basic Usage
```bash
python cli.py extract
```

### Optional Arguments
- `--page-size`: Number of submissions per request (default: 50)
- `--max-pages`: Maximum number of pages to fetch (default: 100)
- `--delay`: Delay between requests in seconds (default: 1.0)

### Example
```bash
python cli.py extract --page-size 20 --delay 2.0
```

## Data Schema

### Problems Table
- `title`: Problem title (PRIMARY KEY)
- `title_slug`: URL-friendly title
- `frontend_id`: Problem number
- `difficulty`: Easy/Medium/Hard
- `ac_rate`: Acceptance rate
- `topic_tags`: Problem categories
- Additional metadata

### Submissions Table
- `submission_id`: Unique submission ID (PRIMARY KEY)
- `problem_title`: Referenced problem title
- `status`: Submission status (Accepted/Wrong Answer/etc.)
- `language`: Programming language used
- `runtime`: Execution time
- `memory`: Memory usage
- `timestamp`: Submission time
- Additional tracking fields

## BigQuery Migration
For instructions on migrating the extracted data to BigQuery, see the [BigQuery Migration Guide](../BIGQUERY_MIGRATION.md).

## Contributing
Contributions are welcome! Please feel free to submit a Pull Request.