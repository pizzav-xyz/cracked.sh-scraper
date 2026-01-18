# Scrapy-based MyBB Forum Scraper for cracked.sh

This is a reimplementation of the original unified MyBB scraper using the Scrapy framework. It maintains all the functionality of the original script while leveraging Scrapy's powerful crawling and scraping capabilities.

## Features

- Uses Scrapy framework for efficient web crawling
- Maintains all original functionality:
  - Scrapes MyBB forum threads from cracked.sh
  - Finds combolists with the highest numbers in their titles
  - Filters for threads created today
  - Normalizes size strings (handles formats like "502.7k", "11.2M", etc.)
  - Paginates through multiple forum pages
  - Saves top N results to file
- More robust error handling and logging
- Better performance with concurrent requests and automatic throttling

## Usage

```bash
python3 mybb_scraper_scrapy.py [--max-pages MAX_PAGES] [--top-n TOP_N] [--print-results]
```

### Options:
- `--max-pages`: Maximum number of pages to scrape (default: 30)
- `--top-n`: Number of top combolists to return (default: 10)
- `--print-results`: Print results to console after scraping

### Example:
```bash
# Scrape up to 20 pages and return top 5 combolists
python3 mybb_scraper_scrapy.py --max-pages 20 --top-n 5 --print-results
```

## Files

- `mybb_scraper_scrapy.py`: Main entry point for the scraper
- `scrapy_mybb_scraper/`: Scrapy project directory
  - `items.py`: Defines the data structure for scraped items
  - `pipelines.py`: Processes and saves scraped data
  - `settings.py`: Scrapy project settings
  - `spiders/mybb_spider.py`: The main spider implementation
  - `__init__.py`: Package initialization

## Output

The scraper generates two output files:
- `top_combolists_today.txt`: Human-readable results
- `top_combolists_today.json`: Structured JSON data

## Requirements

- Python 3.6+
- Scrapy 2.x

## Architecture

The scraper uses Scrapy's architecture:
1. The spider (`mybb_spider.py`) handles crawling and data extraction
2. The pipeline (`pipelines.py`) processes and sorts the scraped items
3. The main script orchestrates the crawling process