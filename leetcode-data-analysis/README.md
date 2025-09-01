# LeetCode Data Analysis Project

This project aims to analyze LeetCode submission data using BigQuery and Looker. It consists of multiple components:

## Components

### 1. Data Extraction (`/extractor`)
A Python-based tool for extracting LeetCode submission data. This component handles:
- Fetching submission history from LeetCode
- Extracting problem metadata
- Storing data in a format ready for BigQuery import

For details about the extractor, see the [extractor documentation](./extractor/README.md).

### 2. Data Analysis (Coming Soon)
- BigQuery SQL queries for data analysis
- Looker dashboards and visualizations
- Performance metrics and insights

## Project Structure
```
├── extractor/           # LeetCode data extraction tool
├── sql/                 # BigQuery SQL queries (coming soon)
└── looker/              # Looker LookML files (coming soon)
```

## Getting Started
1. First, set up the data extractor by following instructions in [extractor documentation](./extractor/README.md)
2. Once data is extracted, use the provided BigQuery migration guide to import your data
3. Analyze your LeetCode performance using the provided SQL queries and Looker dashboards

## Contributing
Contributions are welcome! Please feel free to submit a Pull Request.