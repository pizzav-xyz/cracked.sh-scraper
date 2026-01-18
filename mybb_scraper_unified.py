#!/usr/bin/env python3
"""
Unified MyBB Forum Scraper for cracked.sh
Combines all functionality into one clean solution with utilities
"""

import requests
from bs4 import BeautifulSoup
import re
from urllib.parse import urljoin
import time
import logging


# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class MyBBScraperUtils:
    """Utility class for MyBB forum scraping operations"""
    
    @staticmethod
    def normalize_size_string(size_str):
        """Normalize size string to integer"""
        if not size_str:
            return 0

        # Look for patterns like "502.7k", "14.6k", "11.2M", "910K", etc.
        # These are numbers followed IMMEDIATELY by multipliers (no space allowed)
        multiplier_pattern = r'(\d+(?:\.\d+)?)([kmgtbpKMGTBP])(?!\w)'
        matches = re.findall(multiplier_pattern, str(size_str))

        if matches:
            # Get the match with the largest number
            best_match = max(matches, key=lambda x: float(x[0]))
            num_part = float(best_match[0])
            mult_part = best_match[1].lower()

            multipliers = {
                'k': 1000,
                'm': 1000000,
                'g': 1000000000,
                't': 1000000000000,
                'b': 1000000000000,  # Note: 'b' usually means billion, not byte
                'p': 1000000000000000,
            }

            return int(num_part * multipliers.get(mult_part, 1))

        # If no multiplier patterns found, just extract the largest standalone number
        # Use a pattern that captures numbers but excludes those followed by letters that could be multipliers
        numbers = re.findall(r'\b\d+(?:\.\d+)?\b', str(size_str))
        if not numbers:
            try:
                return int(float(size_str))
            except ValueError:
                return 0

        # Find the largest number that makes sense as a quantity
        # Skip numbers with multiple decimal points (like IP addresses: 1.256.800)
        valid_numbers = []
        for num_str in numbers:
            if num_str.count('.') <= 1:
                try:
                    num_val = float(num_str)
                    valid_numbers.append(num_val)
                except ValueError:
                    continue

        if not valid_numbers:
            return 0

        # Get the largest valid number
        return int(max(valid_numbers))

    @staticmethod
    def extract_numbers_from_title(title):
        """Extract the largest number from the title"""
        numbers = re.findall(r'\d+(?:\.\d+)?', title)
        if numbers:
            return max(float(n) for n in numbers)
        return 0

    @staticmethod
    def is_from_today(date_str):
        """Check if thread is from today (strict)"""
        if not date_str:
            return False  # If no date info, don't assume it's from today

        date_str = date_str.lower().strip()

        # Check for "today" explicitly
        if "today" in date_str:
            return True

        # Check for relative time expressions with "ago"
        if "ago" in date_str:
            # Patterns that indicate today: "X seconds/minutes/hours ago", "an hour ago", etc.
            # Use regex to match time expressions
            # Match patterns like: "2 hours ago", "an hour ago", "15 minutes ago", etc.
            
            # First, check for numeric time expressions (e.g., "2 hours ago", "1 minute ago")
            time_match = re.search(r'(\d+)\s*(second|minute|hour|day|week|month|year)s?\s+ago', date_str)
            if time_match:
                time_num = int(time_match.group(1))
                time_unit = time_match.group(2)
                
                # Only seconds, minutes, and hours ago are considered today
                if time_unit in ["second", "minute", "hour"]:
                    return True
                elif time_unit == "day":
                    # Only if it's 0 days ago or less than 1 day (meaning today)
                    return time_num < 1
                else:
                    # Days, weeks, months, years ago are not today
                    return False
            
            # Check for non-numeric expressions like "an hour ago", "a day ago", etc.
            # "an hour ago", "a minute ago", "a few seconds ago" - these are today
            if any(pattern in date_str for pattern in [
                "an hour ago", "a minute ago", "a second ago", "a few seconds ago",
                "less than a minute ago", "under a minute ago"
            ]):
                return True
                
            # "a day ago", "a week ago", etc. are not today
            if any(pattern in date_str for pattern in [
                "a day ago", "an day ago", "a week ago", "an week ago", 
                "a month ago", "an month ago", "a year ago", "an year ago"
            ]):
                return False

        # If we have a date string but it doesn't match our "today" criteria, assume not today
        return False


class MyBBForumScraper:
    """Main scraper class for MyBB forums"""
    
    def __init__(self, base_url="https://cracked.sh/Forum-Combolists--297"):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.utils = MyBBScraperUtils()

    def scrape_top_combolists(self, max_pages=30, top_n=10):
        """
        Scrape top N combolists from today with highest numbers in titles
        """
        logger.info(f"Starting to scrape top {top_n} combolists from {self.base_url}")
        
        current_url = f"{self.base_url}?sortby=started&order=desc"
        all_threads = []
        page_num = 1

        while current_url and page_num <= max_pages:
            logger.info(f"Scraping page {page_num}...")
            
            try:
                response = self.session.get(current_url, timeout=10)
                response.raise_for_status()
            except requests.RequestException as e:
                logger.error(f"Error fetching page {page_num}: {e}")
                break

            soup = BeautifulSoup(response.content, 'html.parser')

            # Find thread rows in MyBB structure
            page_threads = []
            thread_rows = soup.find_all('tr', class_='inline_row')

            for row in thread_rows:
                # Find thread title links using the actual HTML structure observed
                # Each thread row has a d-flex container with the link inside
                flex_containers = row.find_all('div', class_='d-flex align-items-center')

                for container in flex_containers:
                    # Look for links within the subject_old spans
                    subject_links = container.find_all('a', href=lambda x: x and ('showthread.php' in x or x.startswith('Thread-')) and not any(param in x for param in ['action=lastpost', 'page=', 'highlight=']))

                    for link in subject_links:
                        title = link.get_text().strip()
                        href = link.get('href', '')

                        # Skip if this looks like a pagination number
                        if len(title) <= 2 and title.isdigit():
                            continue

                        # Extract number from title - enhanced to handle formats like [1.256.800], 328.646, 502.7k, etc.
                        # Use the normalize_size_string function which handles multipliers and complex formats
                        final_number = self.utils.normalize_size_string(title)

                        if final_number > 0:
                            # Find thread creation date (not last post date) in the same row
                            date_text = ""

                            # Look in the parent row for date information in author smalltext divs
                            author_divs = row.find_all('div', class_='author smalltext')
                            for div in author_divs:
                                date_spans = div.find_all('span', class_='thread-date')
                                for span in date_spans:
                                    span_text = span.get_text().strip()
                                    if 'ago' in span_text.lower():
                                        date_text = span_text
                                        break
                                if date_text:
                                    break

                            # Check if thread is from today
                            is_today = self.utils.is_from_today(date_text)

                            if is_today:
                                page_threads.append({
                                    'title': title,
                                    'url': urljoin('https://cracked.sh/', href),
                                    'number': final_number,
                                    'normalized_size': final_number,
                                    'date_text': date_text
                                })

            all_threads.extend(page_threads)

            # Check if this page has any recent threads by examining the date information in the row structure
            has_recent_threads = False
            for row in thread_rows:
                # Look for thread creation time in author divs (not last post time)
                author_divs = row.find_all('div', class_='author smalltext')
                for div in author_divs:
                    date_spans = div.find_all('span', class_='thread-date')
                    for span in date_spans:
                        date_text_span = span.get_text().strip()
                        if self.utils.is_from_today(date_text_span):
                            has_recent_threads = True
                            break
                    if has_recent_threads:
                        break
                if has_recent_threads:
                    break

            # If no recent threads found on this page, stop pagination
            if not has_recent_threads and page_threads:
                logger.info(f"No recent threads found on page {page_num}, stopping pagination.")
                break

            # Look for next page link
            next_link = None
            for link in soup.find_all('a', string=re.compile(r'(?i)next|»')):
                href = link.get('href', '')
                if 'page=' in href:
                    next_link = link
                    break

            if next_link:
                current_url = urljoin(self.base_url, next_link.get('href'))
                page_num += 1
                time.sleep(1)  # Be respectful to the server
            else:
                # Try to find next page with different selectors
                pagination_links = soup.select('.pagination_next')
                if pagination_links:
                    next_link = pagination_links[0]
                    current_url = urljoin(self.base_url, next_link.get('href'))
                    page_num += 1
                    time.sleep(1)
                else:
                    logger.info("No more pages found")
                    break

        # Sort all threads by number (highest first) and take top N
        top_threads = sorted(all_threads, key=lambda x: x['number'], reverse=True)[:top_n]

        logger.info(f"Found {len(all_threads)} threads from today with numbers across {page_num-1} pages")
        logger.info(f"Returning top {len(top_threads)} combolists")
        
        return top_threads

    def save_results(self, top_threads, filename='top_combolists_today.txt'):
        """Save the results to a file"""
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("# Top 10 Combolists from Today\n\n")
            for i, t in enumerate(top_threads, 1):
                f.write(f"{i}. {t['title']}\n")
                f.write(f"   Link: {t['url']}\n\n")
        
        logger.info(f"Top combolist links saved to '{filename}'")

    def print_results(self, top_threads):
        """Print the results to console"""
        print(f"\nTop {len(top_threads)} combolists by number in title (from all pages):")
        for i, t in enumerate(top_threads, 1):
            print(f"{i}. [{t['title'][:50]}...]({t['url']}) - Number: {int(t['number'])}")

        # Detailed information
        print(f"\nDetailed information for top combolists:")
        for i, t in enumerate(top_threads, 1):
            print(f"{i}. Title: {t['title']}")
            print(f"   URL: {t['url']}")
            print(f"   Number in title: {int(t['number'])}")
            print(f"   Normalized size: {t['normalized_size']}")
            print()


def main():
    """Main function to run the scraper"""
    scraper = MyBBForumScraper()
    
    print("Starting MyBB Forum Scraper for cracked.sh...")
    print("Finding top 10 combolists from today with highest numbers in titles...")
    
    # Scrape the top combolists
    top_threads = scraper.scrape_top_combolists(max_pages=30, top_n=10)
    
    # Print results
    scraper.print_results(top_threads)
    
    # Save results
    scraper.save_results(top_threads)
    
    print(f"\nScraping completed! Found {len(top_threads)} top combolists from today.")


if __name__ == "__main__":
    main()